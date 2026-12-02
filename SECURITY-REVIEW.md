# Security review: Marine Medical Fitness Guidance Search

| | |
|---|---|
| **Date** | 2026-12-02 |
| **Scope** | `marine/` (Flask app, API, agent, retrieval, store, UI template), `tools/curate_corpus.py`, `.github/workflows/ci.yml`, `requirements*.txt` |
| **Method** | (1) AI security-review agent: whole-application source review, threat-driven (XSS, SQLi, path traversal, authorization, SSRF/XXE, CSRF, information disclosure, PII handling). (2) Dependency CVE scan with `pip-audit` against `requirements-dev.txt`. (3) Fixes verified with regression tests in [tests/unit/test_security.py](tests/unit/test_security.py) and a live-browser check of the UI under the new Content Security Policy (CSP). |
| **Profile** | Local demo profile (constitution, "Platform and Engineering Constraints"). Public sources only, no personal data. |
| **Result** | **1 HIGH** (by design for the demo; now gated and documented) and **5 hardening items**. **5 of 6 fixed**, 1 deferred to the Azure profile. **0 dependency CVEs.** 70 tests pass, and the evaluation gates pass. |

## Findings

| ID | Severity | Area | Finding | Status | Fix / evidence |
|----|----------|------|---------|--------|----------------|
| SEC-01 | 🟠 HIGH (10/10) | `marine/api.py` `current_role` | **Caller-supplied role header.** Any client could send `X-Demo-Role: reviewer` or `content_owner`, read review records or change which source versions are in force. Audit fields recorded only a role name, not a person. This is the anti-pattern called out in MAAT backlog item **MAAT-03** ("caller-supplied identity metadata is not accepted as proof of authorization"). | **Mitigated for demo**; production fix required | Header roles are honoured **only** when `MARINE_DEMO_ROLES=1`. **Off by default**: everyone is Staff and privileged routes return 403. The role selector is not rendered when the flag is off. Audit entries now read `demo-role:<role> (unauthenticated)`. `TRUSTED_HOSTS` is limited to localhost while demo roles are on. **Production:** take roles from the validated Entra ID token `roles` claim (Easy Auth / MSAL), strip `X-Demo-Role` at the edge, and record `oid`/`upn` in `approved_by`. Tests: `test_sec01_*` |
| SEC-02 | ⚪ LOW | `marine/api.py` `ask`, `agent.py` trace | Raw, unvalidated `filters` JSON was stored in the answer trace, which reviewers can see (FR-010 minimization). | **Fixed** | `validated_filters()` whitelists keys, checks `source_keys` against the registry, checks `doc_types` against the enum, and type-checks the boolean. Only validated values reach the trace. Test: `test_sec02_*` |
| SEC-03 | ⚪ LOW | HTTP responses | No security headers (CSP, framing, MIME sniffing). | **Fixed** | `after_request` sets a per-request **nonce-based CSP** (`default-src 'self'`, no `unsafe-inline`), `frame-ancestors 'none'`, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff` and `Referrer-Policy: no-referrer`. All inline `style=` attributes were moved to CSS classes. Test: `test_sec03_*`. UI verified in a browser with no CSP violations. |
| SEC-04 | ⚪ LOW | `templates/index.html` | Citation and source links were HTML-escaped but did not check the scheme. A tampered corpus file could have introduced a `javascript:` URL. | **Fixed** | `safeUrl()` allows only `https:` links; anything else becomes `#`. Test: `test_sec04_*` |
| SEC-05 | ⚪ LOW | `tools/curate_corpus.py` | `urllib` follows redirects without re-checking the URL allow-list (FR-008). | **Fixed** | `_AllowListRedirects` refuses any redirect that is not HTTPS or not to an approved host. Test: `test_sec05_*` |
| SEC-06 | ⚪ LOW | `marine/store.py` | `query_sha256` is unsalted, so common question wording could be recovered with a dictionary attack. | **Deferred** (Azure profile) | Switch to an HMAC keyed from Key Vault. A key is needed so flagged-query matching keeps working across restarts, and the demo profile has no secret store. Risk is low: queries are screened for personal information and stored hashes expire after 90 days. |

## Dependency scan

`pip-audit -r requirements-dev.txt`: **13 packages resolved, no known vulnerabilities.** Versions
installed: Flask 3.1.3, Werkzeug 3.1.8, Jinja2 3.1.6, pypdf 6.19.0.

## Verified: no exploitable issue found

| Area | Result |
|------|--------|
| SQL injection | All queries are parameterized. The only f-strings build `?` placeholder lists or use a hard-coded table tuple. |
| Path traversal (`<path:unit_id>`, `<path:version_id>`) | Route parameters are used only as bound SQL parameters. File paths come from `sources.json` rows, never from request input. |
| XSS | Every server string written into `innerHTML` goes through `esc()`. Bootstrap data uses Jinja `tojson`. The CSP is now an additional layer. |
| Untrusted source text / prompt injection | No LLM in the demo profile. Instruction-like passages are dropped and tested (`test_untrusted_content.py`). |
| CSRF / CORS | Privileged POSTs need a custom header that triggers a preflight. CORS is not enabled. JSON-only bodies. |
| Debug mode / error disclosure | Debug is off. Error handlers return only app-authored messages. |
| PII in storage and logs | Raw questions are not stored (hash only). Questions containing personal information are not stored at all. Feedback notes are screened. 90-day purge. No logging of request bodies. |
| SSRF / XXE in curation | Exact URL allow-list (plus redirect check, SEC-05). `xml.etree` does not resolve external entities. |
| CI workflow | Official actions only. No `pull_request_target`, no secrets, no untrusted input in `run:` steps. |
| Secrets in repo | None (scanned before the GitHub push). |

## Mapping to the spec and constitution

| Requirement | How this review evidences it |
|-------------|------------------------------|
| **Constitution V** (no personal information) / **NFR-002** (privacy and access) | PII-storage review passed. SEC-01 role gating. Reviewer-only access tested in both demo and production-like modes. |
| **Constitution VI** (closed corpus, untrusted content) / **FR-008** | Curation allow-list plus redirect check (SEC-05). Injection test. |
| **Constitution VII** (traceable and reviewable) / **FR-009** | Audit fields record the acting identity, honestly labelled as unauthenticated in demo mode (SEC-01). |
| **FR-010** (restrict admin and review access, minimize stored text) | SEC-01, SEC-02 |
| **MAAT-03** lesson (from SpecSuite) | The SpecSuite backlog warned about caller-supplied identity, and this review found the same pattern in new code. **The lesson transferred and was enforced.** |

## Re-run this assessment

```powershell
pip install pip-audit; pip-audit -r requirements-dev.txt
pytest tests/unit/test_security.py -v
```

Repeat the source review (for example with the Copilot security-review agent) on every pull request
that touches `marine/api.py`, `marine/__init__.py`, `marine/templates/` or `tools/`.
