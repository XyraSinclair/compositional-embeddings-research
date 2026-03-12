from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Sequence

from .judging import build_judgment_template, ingest_judgment_file
from .models import load_suite
from .report import render_run_summary_markdown
from .runner import SuiteRunner
from .scry_client import DEFAULT_API_BASE, ScryClient
from .storage import ResearchStore


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="cer", description="Compositional embeddings research CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    validate = subparsers.add_parser("validate", help="Validate and expand a suite spec")
    validate.add_argument("suite", type=Path)

    expand = subparsers.add_parser("expand", help="Print expanded case IDs without running them")
    expand.add_argument("suite", type=Path)

    run = subparsers.add_parser("run", help="Run an experiment suite against Scry")
    run.add_argument("suite", type=Path)
    run.add_argument("--api-base", default=DEFAULT_API_BASE)
    run.add_argument("--api-key")
    run.add_argument("--timeout-seconds", type=int, default=120)
    run.add_argument("--db", type=Path, default=Path("state/research.sqlite"))
    run.add_argument("--artifacts-root", type=Path, default=Path("artifacts/runs"))
    run.add_argument("--max-cases", type=int)

    summary = subparsers.add_parser("summary", help="Show recent suite runs")
    summary.add_argument("--db", type=Path, default=Path("state/research.sqlite"))
    summary.add_argument("--limit", type=int, default=20)

    render = subparsers.add_parser("render-report", help="Render a markdown summary from the run index")
    render.add_argument("--db", type=Path, default=Path("state/research.sqlite"))
    render.add_argument("--limit", type=int, default=50)
    render.add_argument("--out", type=Path, required=True)

    init_judgments = subparsers.add_parser("init-judgments", help="Create a judgment template from a run")
    init_judgments.add_argument("run_id")
    init_judgments.add_argument("--db", type=Path, default=Path("state/research.sqlite"))
    init_judgments.add_argument("--top-k", type=int, default=10)
    init_judgments.add_argument("--out", type=Path, required=True)

    ingest = subparsers.add_parser("ingest-judgments", help="Ingest a completed judgment file into SQLite")
    ingest.add_argument("file", type=Path)
    ingest.add_argument("--db", type=Path, default=Path("state/research.sqlite"))

    return parser


def cmd_validate(suite_path: Path) -> int:
    suite = load_suite(suite_path)
    cases = suite.expand_cases()
    print(f"suite_id={suite.suite_id}")
    print(f"title={suite.title}")
    print(f"cases={len(cases)}")
    return 0


def cmd_expand(suite_path: Path) -> int:
    suite = load_suite(suite_path)
    for case in suite.expand_cases():
        print(f"{case.case_id}\t{case.description}")
    return 0


def cmd_run(
    suite_path: Path,
    *,
    api_base: str,
    api_key: str | None,
    timeout_seconds: int,
    db_path: Path,
    artifacts_root: Path,
    max_cases: int | None,
) -> int:
    store = ResearchStore(db_path)
    client = ScryClient(api_base=api_base, api_key=api_key, timeout_seconds=timeout_seconds)
    runner = SuiteRunner(client=client, store=store, artifacts_root=artifacts_root)
    manifest = runner.run_suite(suite_path, max_cases=max_cases)
    print(f"run_id={manifest['run_id']}")
    print(f"status={manifest['status']}")
    print(f"cases={manifest['case_count']}")
    return 0


def cmd_summary(db_path: Path, limit: int) -> int:
    store = ResearchStore(db_path)
    rows = store.list_recent_runs(limit=limit)
    if not rows:
        print("no runs recorded")
        return 0
    for row in rows:
        print(
            "{run_id}\t{suite_id}\t{status}\t{ok_cases}/{case_count}\t{failed_cases}\tjudged={judged_rows}\t{started_at}".format(
                run_id=row["run_id"],
                suite_id=row["suite_id"],
                status=row["status"],
                ok_cases=row.get("ok_cases") or 0,
                case_count=row["case_count"],
                failed_cases=row.get("failed_cases") or 0,
                judged_rows=row.get("judged_rows") or 0,
                started_at=row["started_at"],
            )
        )
    return 0


def cmd_render_report(db_path: Path, limit: int, out_path: Path) -> int:
    store = ResearchStore(db_path)
    markdown = render_run_summary_markdown(store.list_recent_runs(limit=limit))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(markdown, encoding="utf-8")
    print(str(out_path))
    return 0


def cmd_init_judgments(db_path: Path, run_id: str, top_k: int, out_path: Path) -> int:
    store = ResearchStore(db_path)
    payload = build_judgment_template(store, run_id, top_k=top_k)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(str(out_path))
    return 0


def cmd_ingest_judgments(db_path: Path, file_path: Path) -> int:
    store = ResearchStore(db_path)
    summary = ingest_judgment_file(store, file_path)
    print(
        "import_id={import_id} run_id={run_id} cases={ingested_cases} rows={ingested_rows}".format(
            **summary
        )
    )
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "validate":
        return cmd_validate(args.suite)
    if args.command == "expand":
        return cmd_expand(args.suite)
    if args.command == "run":
        return cmd_run(
            args.suite,
            api_base=args.api_base,
            api_key=args.api_key,
            timeout_seconds=args.timeout_seconds,
            db_path=args.db,
            artifacts_root=args.artifacts_root,
            max_cases=args.max_cases,
        )
    if args.command == "summary":
        return cmd_summary(args.db, args.limit)
    if args.command == "render-report":
        return cmd_render_report(args.db, args.limit, args.out)
    if args.command == "init-judgments":
        return cmd_init_judgments(args.db, args.run_id, args.top_k, args.out)
    if args.command == "ingest-judgments":
        return cmd_ingest_judgments(args.db, args.file)
    parser.error(f"Unhandled command: {args.command}")
    return 2
