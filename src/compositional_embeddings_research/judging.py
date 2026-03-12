from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from .storage import ResearchStore


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def build_judgment_template(store: ResearchStore, run_id: str, *, top_k: int = 10) -> Dict[str, Any]:
    loaded = store.load_suite_run(run_id)
    if loaded is None:
        raise ValueError(f"Unknown run_id: {run_id}")

    cases: List[Dict[str, Any]] = []
    for case in loaded["cases"]:
        result_path = Path(case["result_path"])
        if not result_path.exists():
            continue
        payload = json.loads(result_path.read_text(encoding="utf-8"))
        extracted_rows = extract_rows_for_judgment(payload, top_k=top_k)
        cases.append(
            {
                "case_id": case["case_id"],
                "description": case["description"],
                "status": case["status"],
                "result_path": case["result_path"],
                "judgments": extracted_rows,
            }
        )

    return {
        "run_id": run_id,
        "created_at": utc_now_iso(),
        "instructions": {
            "relevant": "true if the row is a genuine hit for the case goal",
            "undesired_topic": "true if the row is dominated by the wrong topic or confounder",
            "note": "short freeform note explaining edge cases",
        },
        "cases": cases,
    }


def extract_rows_for_judgment(payload: Dict[str, Any], *, top_k: int) -> List[Dict[str, Any]]:
    columns = [item.get("name") for item in payload.get("columns", []) if isinstance(item, dict)]
    rows = payload.get("rows", [])
    extracted: List[Dict[str, Any]] = []
    for idx, row in enumerate(rows[:top_k], start=1):
        if not isinstance(row, list):
            continue
        row_map = {columns[col_idx]: row[col_idx] for col_idx in range(min(len(columns), len(row)))}
        extracted.append(
            {
                "rank": idx,
                "uri": row_map.get("uri"),
                "title": row_map.get("title"),
                "source": row_map.get("source"),
                "original_author": row_map.get("original_author"),
                "original_timestamp": row_map.get("original_timestamp"),
                "distance": row_map.get("distance"),
                "labels": {
                    "relevant": None,
                    "undesired_topic": None,
                    "note": "",
                },
                "row_payload": row_map,
            }
        )
    return extracted


def ingest_judgment_file(store: ResearchStore, file_path: Path) -> Dict[str, Any]:
    payload = json.loads(file_path.read_text(encoding="utf-8"))
    run_id = str(payload["run_id"])
    import_id = hashlib.sha1(file_path.read_bytes()).hexdigest()[:16]
    imported_at = utc_now_iso()
    store.record_judgment_import(
        import_id=import_id,
        run_id=run_id,
        file_path=str(file_path),
        imported_at=imported_at,
    )
    ingested_cases = 0
    ingested_rows = 0
    for case in payload.get("cases", []):
        rows = list(case.get("judgments", []))
        store.record_case_judgments(
            import_id=import_id,
            run_id=run_id,
            case_id=str(case["case_id"]),
            rows=rows,
        )
        ingested_cases += 1
        ingested_rows += len(rows)
    return {
        "import_id": import_id,
        "run_id": run_id,
        "ingested_cases": ingested_cases,
        "ingested_rows": ingested_rows,
    }
