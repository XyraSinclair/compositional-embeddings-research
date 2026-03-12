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


def render_judged_metrics_markdown(rows: List[Dict[str, object]]) -> str:
    lines = [
        "# Judged Case Metrics",
        "",
        "| Run ID | Case ID | Judged rows | Relevant rate | Undesired rate |",
        "|---|---|---:|---:|---:|",
    ]
    for row in rows:
        lines.append(
            "| {run_id} | {case_id} | {judged_rows} | {relevant_rate} | {undesired_rate} |".format(
                run_id=row["run_id"],
                case_id=row["case_id"],
                judged_rows=row["judged_rows"],
                relevant_rate=row.get("relevant_rate"),
                undesired_rate=row.get("undesired_rate"),
            )
        )
    lines.append("")
    return "\n".join(lines)


def render_campaign_summary_markdown(rows: List[Dict[str, object]]) -> str:
    lines = [
        "# Campaign Summary",
        "",
        "| Campaign run ID | Campaign | Status | Targets | OK | Non-OK | Started |",
        "|---|---|---:|---:|---:|---:|---|",
    ]
    for row in rows:
        lines.append(
            "| {campaign_run_id} | {campaign_id} | {status} | {target_count} | {ok_targets} | {non_ok_targets} | {started_at} |".format(
                campaign_run_id=row["campaign_run_id"],
                campaign_id=row["campaign_id"],
                status=row["status"],
                target_count=row["target_count"],
                ok_targets=row.get("ok_targets") or 0,
                non_ok_targets=row.get("non_ok_targets") or 0,
                started_at=row["started_at"],
            )
        )
    lines.append("")
    return "\n".join(lines)


def render_full_report_markdown(
    run_rows: List[Dict[str, object]],
    campaign_rows: List[Dict[str, object]],
    judged_rows: List[Dict[str, object]],
) -> str:
    sections = [render_run_summary_markdown(run_rows)]
    if campaign_rows:
        sections.append(render_campaign_summary_markdown(campaign_rows))
    if judged_rows:
        sections.append(render_judged_metrics_markdown(judged_rows))
    return "\n".join(section for section in sections if section).strip() + "\n"
