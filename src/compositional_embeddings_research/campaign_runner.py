from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from .campaigns import load_campaign
from .runner import SuiteRunner
from .storage import ResearchStore, write_json


def make_campaign_run_id(campaign_id: str) -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return f"{stamp}__{campaign_id}"


class CampaignRunner:
    def __init__(self, *, suite_runner: SuiteRunner, store: ResearchStore, artifacts_root: Path):
        self.suite_runner = suite_runner
        self.store = store
        self.artifacts_root = artifacts_root

    def run_campaign(
        self,
        campaign_path: Path,
        *,
        max_suites: Optional[int] = None,
        default_max_cases: Optional[int] = None,
    ) -> Dict[str, Any]:
        campaign = load_campaign(campaign_path)
        targets = campaign.targets[:max_suites] if max_suites is not None else campaign.targets

        campaign_run_id = make_campaign_run_id(campaign.campaign_id)
        run_dir = self.artifacts_root / "campaigns" / campaign_run_id
        run_dir.mkdir(parents=True, exist_ok=True)
        write_json(run_dir / "campaign.json", json.loads(campaign_path.read_text(encoding="utf-8")))

        started_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
        self.store.start_campaign_run(
            campaign_run_id=campaign_run_id,
            campaign_id=campaign.campaign_id,
            title=campaign.title,
            campaign_path=str(campaign_path),
            started_at=started_at,
            status="running",
            target_count=len(targets),
        )

        target_results: List[Dict[str, Any]] = []
        overall_status = "ok"
        for target in targets:
            requested_max_cases = target.max_cases if target.max_cases is not None else default_max_cases
            try:
                manifest = self.suite_runner.run_suite(
                    target.suite_path,
                    max_cases=requested_max_cases,
                    case_offset=target.case_offset,
                    case_pattern=target.case_pattern,
                )
                status = str(manifest["status"])
                if status != "ok":
                    overall_status = "partial_failure"
                self.store.record_campaign_suite_run(
                    campaign_run_id=campaign_run_id,
                    target_id=target.target_id,
                    suite_path=str(target.suite_path),
                    suite_run_id=str(manifest["run_id"]),
                    status=status,
                    notes=target.notes,
                    error_text=None,
                )
                target_results.append(
                    {
                        "target_id": target.target_id,
                        "suite_path": str(target.suite_path),
                        "suite_run_id": manifest["run_id"],
                        "status": status,
                        "notes": target.notes,
                        "max_cases": requested_max_cases,
                        "case_offset": target.case_offset,
                        "case_pattern": target.case_pattern,
                    }
                )
            except Exception as exc:
                overall_status = "partial_failure"
                self.store.record_campaign_suite_run(
                    campaign_run_id=campaign_run_id,
                    target_id=target.target_id,
                    suite_path=str(target.suite_path),
                    suite_run_id=None,
                    status="failed_to_start",
                    notes=target.notes,
                    error_text=str(exc),
                )
                target_results.append(
                    {
                        "target_id": target.target_id,
                        "suite_path": str(target.suite_path),
                        "suite_run_id": None,
                        "status": "failed_to_start",
                        "notes": target.notes,
                        "max_cases": requested_max_cases,
                        "case_offset": target.case_offset,
                        "case_pattern": target.case_pattern,
                        "error": str(exc),
                    }
                )

        completed_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
        manifest = {
            "campaign_run_id": campaign_run_id,
            "campaign_id": campaign.campaign_id,
            "title": campaign.title,
            "description": campaign.description,
            "question": campaign.question,
            "campaign_path": str(campaign_path),
            "started_at": started_at,
            "completed_at": completed_at,
            "status": overall_status,
            "target_count": len(targets),
            "targets": target_results,
        }
        write_json(run_dir / "manifest.json", manifest)
        self.store.finish_campaign_run(
            campaign_run_id=campaign_run_id,
            completed_at=completed_at,
            status=overall_status,
        )
        return manifest
