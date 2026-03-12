from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from .models import ExpandedCase, SuiteSpec, load_suite
from .scry_client import ScryClient
from .storage import ResearchStore, write_json
from .template import substitute_handle_aliases


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def make_run_id(suite_id: str) -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return f"{stamp}__{suite_id}"


def slugify(text: str) -> str:
    normalized = re.sub(r"[^a-z0-9_]+", "_", text.lower()).strip("_")
    return normalized or "handle"


def build_public_handle_name(run_id: str, case_id: str, alias: str) -> str:
    digest = hashlib.sha1(f"{run_id}::{case_id}::{alias}".encode("utf-8")).hexdigest()[:8]
    suffix = slugify(alias)[:40]
    return f"p_{digest}_{suffix}"


class SuiteRunner:
    def __init__(self, *, client: ScryClient, store: ResearchStore, artifacts_root: Path):
        self.client = client
        self.store = store
        self.artifacts_root = artifacts_root

    def run_suite(
        self,
        spec_path: Path,
        *,
        max_cases: Optional[int] = None,
        case_offset: int = 0,
        case_pattern: Optional[str] = None,
    ) -> Dict[str, Any]:
        suite = load_suite(spec_path)
        cases = suite.expand_cases()
        if case_pattern:
            pattern = re.compile(case_pattern)
            cases = [case for case in cases if pattern.search(case.case_id)]
        if case_offset:
            cases = cases[case_offset:]
        if max_cases is not None:
            cases = cases[:max_cases]

        run_id = make_run_id(suite.suite_id)
        run_dir = self.artifacts_root / run_id
        run_dir.mkdir(parents=True, exist_ok=True)
        write_json(run_dir / "suite.json", json.loads(spec_path.read_text(encoding="utf-8")))

        started_at = utc_now_iso()
        self.store.start_suite_run(
            run_id=run_id,
            suite_id=suite.suite_id,
            title=suite.title,
            spec_path=str(spec_path),
            started_at=started_at,
            status="running",
            api_base=self.client.api_base,
            api_key_source=self.client.api_key_source,
            case_count=len(cases),
        )

        case_summaries: List[Dict[str, Any]] = []
        run_status = "ok"
        for case in cases:
            summary = self._run_case(run_id=run_id, run_dir=run_dir, case=case)
            case_summaries.append(summary)
            if summary["status"] != "ok":
                run_status = "partial_failure"

        completed_at = utc_now_iso()
        manifest = {
            "run_id": run_id,
            "suite_id": suite.suite_id,
            "title": suite.title,
            "description": suite.description,
            "question": suite.question,
            "spec_path": str(spec_path),
            "started_at": started_at,
            "completed_at": completed_at,
            "status": run_status,
            "api_base": self.client.api_base,
            "api_key_source": self.client.api_key_source,
            "case_count": len(cases),
            "cases": case_summaries,
        }
        write_json(run_dir / "manifest.json", manifest)
        self.store.finish_suite_run(run_id=run_id, completed_at=completed_at, status=run_status)
        return manifest

    def _run_case(self, *, run_id: str, run_dir: Path, case: ExpandedCase) -> Dict[str, Any]:
        case_dir = run_dir / "cases" / case.case_id
        case_dir.mkdir(parents=True, exist_ok=True)
        started_at = utc_now_iso()
        alias_to_handle: Dict[str, str] = {}
        handle_log: List[Dict[str, Any]] = []
        try:
            for handle in case.handles:
                actual_name = build_public_handle_name(run_id, case.case_id, handle.alias)
                alias_to_handle[handle.alias] = actual_name
                response = self.client.embed(name=actual_name, text=handle.text)
                handle_log.append(
                    {
                        "alias": handle.alias,
                        "actual_name": actual_name,
                        "text": handle.text,
                        "embed_response": response,
                    }
                )

            final_sql = substitute_handle_aliases(case.sql, alias_to_handle)
            result = self.client.query(final_sql)
            sql_path = case_dir / "query.sql"
            sql_path.write_text(final_sql + "\n", encoding="utf-8")
            handles_path = case_dir / "handles.json"
            result_path = case_dir / "result.json"
            write_json(handles_path, handle_log)
            write_json(result_path, result)
            completed_at = utc_now_iso()
            row_count = result.get("row_count")
            self.store.record_case_run(
                run_id=run_id,
                case_id=case.case_id,
                description=case.description,
                status="ok",
                started_at=started_at,
                completed_at=completed_at,
                row_count=int(row_count) if isinstance(row_count, int) else None,
                sql_path=str(sql_path),
                result_path=str(result_path),
                handles_path=str(handles_path),
                error_text=None,
            )
            return {
                "case_id": case.case_id,
                "description": case.description,
                "status": "ok",
                "row_count": row_count,
                "case_dir": str(case_dir),
            }
        except Exception as exc:
            sql_path = case_dir / "query.sql"
            handles_path = case_dir / "handles.json"
            result_path = case_dir / "result.json"
            if handle_log:
                write_json(handles_path, handle_log)
            if not sql_path.exists():
                sql_path.write_text(case.sql + "\n", encoding="utf-8")
            error_payload = {
                "error": str(exc),
                "case_id": case.case_id,
                "description": case.description,
                "context": case.context,
            }
            write_json(result_path, error_payload)
            completed_at = utc_now_iso()
            self.store.record_case_run(
                run_id=run_id,
                case_id=case.case_id,
                description=case.description,
                status="failed",
                started_at=started_at,
                completed_at=completed_at,
                row_count=None,
                sql_path=str(sql_path),
                result_path=str(result_path),
                handles_path=str(handles_path),
                error_text=str(exc),
            )
            return {
                "case_id": case.case_id,
                "description": case.description,
                "status": "failed",
                "error": str(exc),
                "case_dir": str(case_dir),
            }
