from __future__ import annotations

from typing import Dict, List


def render_run_summary_markdown(rows: List[Dict[str, object]]) -> str:
    lines = [
        "# Experiment Run Summary",
        "",
        "| Run ID | Suite | Status | Cases | OK | Failed | Judged rows | Started |",
        "|---|---|---:|---:|---:|---:|---:|---|",
    ]
    for row in rows:
        lines.append(
            "| {run_id} | {suite_id} | {status} | {case_count} | {ok_cases} | {failed_cases} | {judged_rows} | {started_at} |".format(
                run_id=row["run_id"],
                suite_id=row["suite_id"],
                status=row["status"],
                case_count=row["case_count"],
                ok_cases=row.get("ok_cases") or 0,
                failed_cases=row.get("failed_cases") or 0,
                judged_rows=row.get("judged_rows") or 0,
                started_at=row["started_at"],
            )
        )
    lines.append("")
    return "\n".join(lines)
