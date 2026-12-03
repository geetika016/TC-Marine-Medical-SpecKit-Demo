"""Marine Medical Fitness Guidance Search – Flask app factory and CLI (T012, T044).

Reference assistance only. Never a decision about an individual.
"""
from __future__ import annotations

import os
import secrets
from dataclasses import dataclass
from pathlib import Path

import click
from flask import Flask, g

from .config import default_config


@dataclass
class Services:
    store: object
    registry: object
    retriever: object
    agent: object


def build_services(app: Flask) -> Services:
    from .agent import Agent
    from .registry import SourceRegistry
    from .retrieval import BM25Retriever
    from .store import RecordStore

    store = RecordStore(app.config["DATABASE"])
    registry = SourceRegistry(store, app.config["SOURCES_PATH"], app.config["PASSAGES_DIR"],
                              app.config["MIRROR_DIR"], app.config["DISCREPANCIES_PATH"])
    retriever = BM25Retriever(registry)
    agent = Agent(registry, retriever, store)
    return Services(store, registry, retriever, agent)


def init_db(app: Flask, reset: bool = False) -> int:
    svc: Services = app.extensions["marine"]
    svc.store.init_schema(reset=reset)
    seeded = svc.registry.seed()
    svc.store.purge()
    return seeded


def create_app(overrides: dict | None = None) -> Flask:
    app = Flask(__name__, instance_relative_config=True)
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    app.config.update(default_config(Path(app.instance_path)))
    # Demo role switch is OFF unless explicitly enabled (SECURITY-REVIEW.md SEC-01).
    app.config["DEMO_ROLES"] = os.environ.get("MARINE_DEMO_ROLES", "").lower() in {"1", "true", "yes"}
    app.config.update(overrides or {})
    if app.config["DEMO_ROLES"]:
        # Header-supplied roles are only acceptable on a local machine (SEC-06: DNS rebinding).
        if not app.config.get("TRUSTED_HOSTS"):
            app.config["TRUSTED_HOSTS"] = ["127.0.0.1", "localhost"]
    app.json.ensure_ascii = False
    app.json.sort_keys = False

    app.extensions["marine"] = build_services(app)
    init_db(app)

    from .api import bp
    app.register_blueprint(bp)

    @app.before_request
    def _nonce() -> None:
        g.csp_nonce = secrets.token_urlsafe(16)

    @app.context_processor
    def _inject_nonce() -> dict:
        return {"csp_nonce": g.get("csp_nonce", "")}

    @app.after_request
    def _security_headers(resp):
        # SEC-03: defence in depth around the client-side escaping in index.html.
        nonce = g.get("csp_nonce", "")
        resp.headers["Content-Security-Policy"] = (
            f"default-src 'self'; script-src 'self' 'nonce-{nonce}'; style-src 'self' 'nonce-{nonce}'; "
            "img-src 'self' data:; connect-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'")
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["Referrer-Policy"] = "no-referrer"
        return resp

    @app.cli.command("init-db")
    @click.option("--reset", is_flag=True, help="Drop all tables (answers, feedback, versions) and reseed.")
    def init_db_cmd(reset: bool) -> None:
        n = init_db(app, reset=reset)
        click.echo(f"Database ready at {app.config['DATABASE']} ({n} source units seeded).")

    @app.cli.command("refresh")
    def refresh_cmd() -> None:
        for r in app.extensions["marine"].registry.refresh():
            click.echo(f"{r['unit_id']:20s} {r['result']:16s} {r['reason'] or ''}")

    @app.cli.command("purge")
    @click.option("--days", default=None, type=int, help="Override retention (default 90 days).")
    def purge_cmd(days: int | None) -> None:
        store = app.extensions["marine"].store
        n = store.purge(days) if days is not None else store.purge()
        click.echo(f"Purged {n} answer record(s).")

    @app.cli.command("trace")
    @click.argument("source_key")
    def trace_cmd(source_key: str) -> None:
        """KTLO Trace: requirements, evaluation cases, tests, answers and versions a source touches."""
        from .ktlo import render_trace, trace
        svc = app.extensions["marine"]
        click.echo(render_trace(trace(source_key, svc.registry, svc.store)))

    @app.cli.command("replay")
    @click.option("--source", "source_key", default=None, help="Only prompts that cited this source.")
    @click.option("--report", type=click.Path(), default=None, help="Write a Markdown table here.")
    def replay_cmd(source_key: str | None, report: str | None) -> None:
        """KTLO Prove: re-run saved (flagged) prompts and compare cited versions before/after."""
        from .ktlo import render_replay, replay
        svc = app.extensions["marine"]
        table = render_replay(replay(svc.agent, svc.store, source_key))
        click.echo(table)
        if report:
            Path(report).write_text(table + "\n", encoding="utf-8")

    return app
