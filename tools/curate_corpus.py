"""Offline corpus curation (T003, research R2).

Fetches ONLY the allow-listed approved_url values in data/corpus/sources.json and extracts
verbatim passages:
  - Justice Laws XML  -> one passage per subsection (or section when it has no subsections)
  - TC HTML page      -> one passage per h2/h3 section inside <main>
  - PDF               -> one passage per page

Usage:
    python tools/curate_corpus.py [--cache DIR] [--out data/corpus/passages] [--mirror data/mirror]

--cache lets you reuse previously downloaded files named <source_key>.<lang>.<ext>.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import io
import json
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / "data" / "corpus" / "sources.json"
LIMS = "{http://justice.gc.ca/lims}"
LOW_TEXT_CHARS = 200
SKIP_XML_TAGS = {"HistoricalNote", "MarginalNote", "Label", "FootnoteRef", "Footnote"}


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


class _AllowListRedirects(urllib.request.HTTPRedirectHandler):
    """Re-check every redirect target: HTTPS only, and only to hosts of approved URLs (SEC-05)."""

    def __init__(self, hosts: set[str]):
        super().__init__()
        self.hosts = hosts

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target = urllib.parse.urlparse(newurl)
        if target.scheme != "https" or target.hostname not in self.hosts:
            raise PermissionError(f"Redirect to non-approved location refused: {newurl}")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url: str, allowed: set[str], cache: Path | None, cache_name: str) -> bytes:
    if url not in allowed:
        raise PermissionError(f"URL not on the approved allow-list: {url}")
    if cache and (cache / cache_name).exists():
        return (cache / cache_name).read_bytes()
    hosts = {urllib.parse.urlparse(u).hostname for u in allowed}
    opener = urllib.request.build_opener(_AllowListRedirects(hosts))
    req = urllib.request.Request(url, headers={"User-Agent": "marine-guidance-curator/0.1"})
    with opener.open(req, timeout=90) as resp:
        return resp.read()


# ---------- Justice Laws XML ----------

def _xml_text(el: ET.Element) -> str:
    parts: list[str] = []

    def walk(node: ET.Element) -> None:
        tag = node.tag.split("}")[-1]
        if tag in SKIP_XML_TAGS:
            if node.tail:
                parts.append(node.tail)
            return
        if tag in {"Paragraph", "Subparagraph", "Clause", "Subclause", "Definition"}:
            label = node.find("Label")
            if label is not None and label.text:
                parts.append(f" {label.text} ")
        if node.text:
            parts.append(node.text)
        for child in node:
            walk(child)
        if node.tail:
            parts.append(node.tail)

    for child in el:
        walk(child)
    return _norm("".join(parts))


def _section_key(section_spec: str) -> tuple[str, str | None]:
    m = re.fullmatch(r"([\d.]+)(?:\((\w+)\))?", section_spec)
    if not m:
        raise ValueError(section_spec)
    return m.group(1), (f"({m.group(2)})" if m.group(2) else None)


def curate_xml(data: bytes, src: dict, lang: str) -> tuple[list[dict], dict]:
    root = ET.fromstring(data)
    current_to = root.attrib.get(f"{LIMS}current-date")
    ident = root.find("Identification")
    consolidation = None
    if ident is not None:
        d = ident.find("ConsolidationDate/Date")
        if d is not None:
            consolidation = "-".join(d.findtext(x).zfill(2) for x in ("YYYY", "MM", "DD"))
    sec_word = "s." if lang == "en" else "art."
    wanted = {}
    for spec in src["sections"]:
        num, sub = _section_key(spec)
        wanted.setdefault(num, set()).add(sub)

    passages: list[dict] = []
    last_heading: str | None = None
    for section in root.iter():
        tag = section.tag.split("}")[-1] if isinstance(section.tag, str) else ""
        if tag == "Heading":
            last_heading = _norm(section.findtext("TitleText") or "") or last_heading
            continue
        if tag != "Section":
            continue
        num = (section.findtext("Label") or "").strip()
        if num not in wanted:
            continue
        heading = _norm("".join(section.find("MarginalNote").itertext())) if section.find("MarginalNote") is not None else last_heading
        not_in_force = section.attrib.get("in-force") == "no"
        url = src["section_url"][lang].format(n=num)
        subsections = section.findall("Subsection")
        targets = wanted[num]
        if subsections:
            for sub in subsections:
                label = (sub.findtext("Label") or "").strip()
                if None not in targets and label not in targets:
                    continue
                sub_heading = _norm("".join(sub.find("MarginalNote").itertext())) if sub.find("MarginalNote") is not None else heading
                text = f"{label} {_xml_text(sub)}".strip()
                flags = ["not_in_force"] if (not_in_force or sub.attrib.get("in-force") == "no") else []
                passages.append({
                    "locator": f"{sec_word} {num}{label}", "ref": f"{num}{label}",
                    "heading": sub_heading, "text": text, "page": None, "anchor_url": url, "flags": flags,
                })
        else:
            passages.append({
                "locator": f"{sec_word} {num}", "ref": num, "heading": heading,
                "text": _xml_text(section), "page": None, "anchor_url": url,
                "flags": ["not_in_force"] if not_in_force else [],
            })
    edition = (f"Current to {current_to}" if lang == "en" else f"À jour au {current_to}") if current_to else None
    meta = {"edition": edition, "effective_from": consolidation, "title": src["title"][lang]}
    return passages, meta


# ---------- TC HTML ----------

class _MainSections(HTMLParser):
    BLOCK = {"p", "li", "div", "tr", "br", "h2", "h3", "h4", "dt", "dd", "section", "table"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.in_main = 0
        self.skip = 0
        self.sections: list[dict] = []
        self.cur: dict | None = None
        self.in_heading: str | None = None
        self.heading_buf: list[str] = []
        self.h1: list[str] = []
        self.in_h1 = False
        self.in_time = False
        self.date_modified: str | None = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "main":
            self.in_main += 1
        if tag in {"script", "style", "nav", "aside"}:
            self.skip += 1
        if tag == "time" and a.get("property") == "dateModified":
            self.in_time = True
        if not self.in_main or self.skip:
            return
        if tag == "h1":
            self.in_h1 = True
        if tag in {"h2", "h3"} and a.get("id", "").startswith("toc"):
            self.in_heading = a["id"]
            self.heading_buf = []
            return
        if tag in self.BLOCK and self.cur is not None:
            self.cur["buf"].append("\n")
        if tag == "li" and self.cur is not None:
            self.cur["buf"].append("- ")

    def handle_endtag(self, tag):
        if tag == "main":
            self.in_main -= 1
        if tag in {"script", "style", "nav", "aside"}:
            self.skip -= 1
        if tag == "time":
            self.in_time = False
        if tag == "h1":
            self.in_h1 = False
        if tag in {"h2", "h3"} and self.in_heading:
            self.cur = {"id": self.in_heading, "heading": _norm("".join(self.heading_buf)), "buf": []}
            self.sections.append(self.cur)
            self.in_heading = None
        if tag == "h2" and not self.in_heading and self.cur is not None:
            # A non-toc h2 (e.g. "Related links") ends the content sections.
            pass

    def handle_data(self, data):
        if self.in_time and self.date_modified is None and data.strip():
            self.date_modified = data.strip()
        if not self.in_main or self.skip:
            return
        if self.in_h1:
            self.h1.append(data)
        if self.in_heading:
            self.heading_buf.append(data)
        elif self.cur is not None:
            self.cur["buf"].append(data)


def curate_html(data: bytes, src: dict, lang: str) -> tuple[list[dict], dict]:
    p = _MainSections()
    p.feed(data.decode("utf-8", errors="replace"))
    url = src["approved_url"][lang]
    passages = []
    stop_words = {"Related links", "Liens connexes", "Date modified:", "Date de modification :"}
    for s in p.sections:
        lines = [_norm(x) for x in "".join(s["buf"]).split("\n")]
        kept = []
        for line in lines:
            if line in stop_words or line.startswith("Date modified") or line.startswith("Date de modification"):
                break
            if line and line != "-":
                kept.append(line)
        text = "\n".join(kept)
        if not text:
            continue
        passages.append({
            "locator": f"§ {s['heading']}", "ref": s["id"], "heading": s["heading"], "text": text,
            "page": None, "anchor_url": f"{url}#{s['id']}", "flags": [],
        })
    modified = p.date_modified
    edition = (f"Page modified {modified}" if lang == "en" else f"Page modifiée le {modified}") if modified else None
    title = _norm("".join(p.h1)) or src["title"][lang]
    return passages, {"edition": edition, "effective_from": modified, "title": title}


# ---------- PDF ----------

def curate_pdf(data: bytes, src: dict, lang: str) -> tuple[list[dict], dict]:
    import pypdf  # curation-only dependency

    reader = pypdf.PdfReader(io.BytesIO(data))
    url = src["approved_url"][lang]
    passages = []
    first_text = ""
    for i, page in enumerate(reader.pages, start=1):
        raw = page.extract_text() or ""
        text = _norm(raw)
        if i == 1:
            first_text = text
        flags = ["scanned_or_low_text"] if len(text) < LOW_TEXT_CHARS else []
        passages.append({
            "locator": f"p. {i}", "ref": f"p{i}", "heading": None, "text": text or "[no extractable text on this page]",
            "page": i, "anchor_url": f"{url}#page={i}", "flags": flags,
        })
    title = src["title"][lang]
    if src["doc_type"] == "bulletin":
        m = re.search(r"(?:Subject|Sujet)\s*:\s*(.+?)(?:\s(?:This bulletin|Le présent bulletin|Ce bulletin)\b)", first_text)
        if m:
            prefix = "Ship Safety Bulletin 05/2022 – " if lang == "en" else "Bulletin de la sécurité des navires 05/2022 – "
            title = prefix + m.group(1).strip().rstrip(".")
    return passages, {"edition": src.get("edition", {}).get(lang), "effective_from": None, "title": title}


HANDLERS = {"legislation": (curate_xml, "xml"), "web_page": (curate_html, "html"),
            "physician_guide": (curate_pdf, "pdf"), "bulletin": (curate_pdf, "pdf")}


def canonical_hash(passages: list[dict]) -> str:
    body = json.dumps([[p["locator"], p["text"]] for p in passages], ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cache", type=Path)
    ap.add_argument("--out", type=Path, default=ROOT / "data" / "corpus" / "passages")
    ap.add_argument("--mirror", type=Path, default=ROOT / "data" / "mirror")
    args = ap.parse_args(argv)

    registry = json.loads(SOURCES.read_text(encoding="utf-8"))
    allowed = {u for s in registry["sources"] for u in s["approved_url"].values()}
    args.out.mkdir(parents=True, exist_ok=True)
    args.mirror.mkdir(parents=True, exist_ok=True)
    today = dt.date.today().isoformat()
    failures = 0
    for src in registry["sources"]:
        handler, ext = HANDLERS[src["doc_type"]]
        for lang in ("en", "fr"):
            url = src["approved_url"][lang]
            name = f"{src['source_key']}.{lang}"
            try:
                data = fetch(url, allowed, args.cache, f"{name}.{ext}")
                passages, meta = handler(data, src, lang)
            except Exception as exc:  # report and continue with other units
                failures += 1
                print(f"FAILED {name}: {exc}", file=sys.stderr)
                continue
            other = "fr" if lang == "en" else "en"
            for p in passages:
                if other not in src["approved_url"]:
                    p["flags"].append("single_language")
            unit = {
                "unit_id": f"{src['source_key']}:{lang}", "source_key": src["source_key"], "language": lang,
                "title": meta["title"], "edition": meta["edition"], "effective_from": meta["effective_from"],
                "legal_status": "in_force", "approved_url": url, "retrieved_on": today,
                "content_sha256": canonical_hash(passages), "passages": passages,
            }
            payload = json.dumps(unit, ensure_ascii=False, indent=1)
            (args.out / f"{name}.json").write_text(payload, encoding="utf-8")
            (args.mirror / f"{name}.json").write_text(payload, encoding="utf-8")
            empty = sum(1 for p in passages if not p["text"].strip())
            print(f"{name:22s} {len(passages):4d} passages  empty={empty}  edition={meta['edition']}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
