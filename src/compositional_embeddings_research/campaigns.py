from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, List, Mapping, Optional


@dataclass(frozen=True)
class CampaignTarget:
    target_id: str
    suite_path: Path
    notes: str = ""
    tags: List[str] = field(default_factory=list)
    max_cases: Optional[int] = None
    case_offset: int = 0
    case_pattern: Optional[str] = None

    @classmethod
    def from_dict(cls, payload: Mapping[str, Any], *, base_dir: Path) -> "CampaignTarget":
        target_id = str(payload["target_id"]).strip()
        suite_value = str(payload["suite"]).strip()
        if not target_id or not suite_value:
            raise ValueError("Campaign target requires target_id and suite")
        max_cases = payload.get("max_cases")
        case_offset = int(payload.get("case_offset", 0))
        if case_offset < 0:
            raise ValueError(f"Campaign target {target_id!r} has negative case_offset")
        if max_cases is not None:
            max_cases = int(max_cases)
            if max_cases < 0:
                raise ValueError(f"Campaign target {target_id!r} has negative max_cases")
        return cls(
            target_id=target_id,
            suite_path=(base_dir / suite_value).resolve(),
            notes=str(payload.get("notes", "")).strip(),
            tags=[str(tag) for tag in payload.get("tags", [])],
            max_cases=max_cases,
            case_offset=case_offset,
            case_pattern=str(payload["case_pattern"]).strip() if "case_pattern" in payload else None,
        )


@dataclass(frozen=True)
class CampaignSpec:
    campaign_id: str
    title: str
    description: str
    question: str
    tags: List[str]
    targets: List[CampaignTarget]

    @classmethod
    def from_dict(cls, payload: Mapping[str, Any], *, base_dir: Path) -> "CampaignSpec":
        campaign_id = str(payload["campaign_id"]).strip()
        title = str(payload["title"]).strip()
        description = str(payload["description"]).strip()
        question = str(payload["question"]).strip()
        if not campaign_id or not title or not description or not question:
            raise ValueError("Campaign requires campaign_id, title, description, and question")
        targets = [CampaignTarget.from_dict(item, base_dir=base_dir) for item in payload.get("targets", [])]
        if not targets:
            raise ValueError("Campaign requires at least one target")
        return cls(
            campaign_id=campaign_id,
            title=title,
            description=description,
            question=question,
            tags=[str(tag) for tag in payload.get("tags", [])],
            targets=targets,
        )


def load_campaign(path: Path) -> CampaignSpec:
    payload = json.loads(path.read_text(encoding="utf-8"))
    return CampaignSpec.from_dict(payload, base_dir=path.parent)
