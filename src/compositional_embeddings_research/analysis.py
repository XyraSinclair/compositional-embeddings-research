from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from .storage import ResearchStore


def load_case_rows(result_path: str, *, top_k: int) -> List[Dict[str, Any]]:
    path = Path(result_path)
    if not path.exists():
        return []
    payload = json.loads(path.read_text(encoding="utf-8"))
    columns = [item.get("name") for item in payload.get("columns", []) if isinstance(item, dict)]
    rows: List[Dict[str, Any]] = []
    for row in payload.get("rows", [])[:top_k]:
        if not isinstance(row, list):
            continue
        row_map = {columns[idx]: row[idx] for idx in range(min(len(columns), len(row)))}
        rows.append(row_map)
    return rows


def compare_runs(
    store: ResearchStore,
    run_a: str,
    run_b: str,
    *,
    top_k: int,
    case_pattern: Optional[str] = None,
) -> List[Dict[str, Any]]:
    loaded_a = store.load_suite_run(run_a)
    loaded_b = store.load_suite_run(run_b)
    if loaded_a is None or loaded_b is None:
        raise ValueError("Both run IDs must exist in the run index")

    pattern = re.compile(case_pattern) if case_pattern else None
    cases_a = {case["case_id"]: case for case in loaded_a["cases"]}
    cases_b = {case["case_id"]: case for case in loaded_b["cases"]}
    shared_case_ids = sorted(set(cases_a) & set(cases_b))
    comparisons: List[Dict[str, Any]] = []
    for case_id in shared_case_ids:
        if pattern and not pattern.search(case_id):
            continue
        case_a = cases_a[case_id]
        case_b = cases_b[case_id]
        rows_a = load_case_rows(case_a["result_path"], top_k=top_k)
        rows_b = load_case_rows(case_b["result_path"], top_k=top_k)
        uris_a = [row.get("uri") for row in rows_a if row.get("uri")]
        uris_b = [row.get("uri") for row in rows_b if row.get("uri")]
        uri_set_a = set(uris_a)
        uri_set_b = set(uris_b)
        shared = [uri for uri in uris_a if uri in uri_set_b]
        only_a = [uri for uri in uris_a if uri not in uri_set_b]
        only_b = [uri for uri in uris_b if uri not in uri_set_a]
        denom = max(len(uris_a), len(uris_b), 1)
        comparisons.append(
            {
                "case_id": case_id,
                "description_a": case_a["description"],
                "description_b": case_b["description"],
                "overlap_count": len(shared),
                "overlap_rate": len(shared) / denom,
                "shared_uris": shared,
                "only_a_uris": only_a,
                "only_b_uris": only_b,
            }
        )
    return comparisons


def summarize_comparisons_markdown(
    comparisons: List[Dict[str, Any]],
    *,
    run_a: str,
    run_b: str,
    top_k: int,
) -> str:
    lines = [
        f"# Run Comparison: {run_a} vs {run_b}",
        "",
        f"Top-k compared: {top_k}",
        "",
        "| Case ID | Overlap | Overlap rate |",
        "|---|---:|---:|",
    ]
    for item in comparisons:
        lines.append(
            "| {case_id} | {overlap_count} | {overlap_rate:.2f} |".format(
                case_id=item["case_id"],
                overlap_count=item["overlap_count"],
                overlap_rate=item["overlap_rate"],
            )
        )
    lines.append("")
    return "\n".join(lines)
