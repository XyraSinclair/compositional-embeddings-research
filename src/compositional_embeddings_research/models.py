from __future__ import annotations

import itertools
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Mapping

from .template import render_template


@dataclass(frozen=True)
class HandleTemplate:
    alias: str
    text_template: str

    @classmethod
    def from_dict(cls, payload: Mapping[str, Any]) -> "HandleTemplate":
        alias = str(payload["alias"]).strip()
        if not alias:
            raise ValueError("Handle alias must be non-empty")
        text_template = str(payload["text_template"]).strip()
        if not text_template:
            raise ValueError(f"Handle {alias!r} is missing text_template")
        return cls(alias=alias, text_template=text_template)


@dataclass(frozen=True)
class CaseTemplate:
    case_id_template: str
    description_template: str
    sql_template: str
    tags: List[str] = field(default_factory=list)
    handles: List[HandleTemplate] = field(default_factory=list)

    @classmethod
    def from_dict(cls, payload: Mapping[str, Any]) -> "CaseTemplate":
        handles = [HandleTemplate.from_dict(item) for item in payload.get("handles", [])]
        if not handles:
            raise ValueError("Case template requires at least one handle")
        case_id_template = str(payload["case_id_template"]).strip()
        description_template = str(payload["description_template"]).strip()
        sql_template = str(payload["sql_template"]).strip()
        if not case_id_template or not description_template or not sql_template:
            raise ValueError("Case template requires case_id_template, description_template, and sql_template")
        return cls(
            case_id_template=case_id_template,
            description_template=description_template,
            sql_template=sql_template,
            tags=[str(tag) for tag in payload.get("tags", [])],
            handles=handles,
        )


@dataclass(frozen=True)
class ExpandedHandle:
    alias: str
    text: str


@dataclass(frozen=True)
class ExpandedCase:
    case_id: str
    description: str
    sql: str
    tags: List[str]
    handles: List[ExpandedHandle]
    context: Dict[str, Any]


@dataclass(frozen=True)
class SuiteSpec:
    suite_id: str
    title: str
    description: str
    question: str
    tags: List[str]
    variables: Dict[str, List[Any]]
    templates: List[CaseTemplate]

    @classmethod
    def from_dict(cls, payload: Mapping[str, Any], *, base_dir: Path | None = None) -> "SuiteSpec":
        suite_id = str(payload["suite_id"]).strip()
        title = str(payload["title"]).strip()
        description = str(payload["description"]).strip()
        question = str(payload["question"]).strip()
        if not suite_id or not title or not description or not question:
            raise ValueError("Suite requires suite_id, title, description, and question")

        variables: Dict[str, List[Any]] = {}
        for name, values in dict(payload.get("variables", {})).items():
            resolved_values = resolve_variable_values(values, base_dir=base_dir)
            if not resolved_values:
                raise ValueError(f"Variable {name!r} must resolve to a non-empty list")
            variables[str(name)] = resolved_values

        templates = [CaseTemplate.from_dict(item) for item in payload.get("templates", [])]
        if not templates:
            raise ValueError("Suite requires at least one case template")

        return cls(
            suite_id=suite_id,
            title=title,
            description=description,
            question=question,
            tags=[str(tag) for tag in payload.get("tags", [])],
            variables=variables,
            templates=templates,
        )

    def expand_cases(self) -> List[ExpandedCase]:
        expanded: List[ExpandedCase] = []
        for context in expand_variable_contexts(self.variables):
            for template in self.templates:
                handles = [
                    ExpandedHandle(
                        alias=handle.alias,
                        text=render_template(handle.text_template, context),
                    )
                    for handle in template.handles
                ]
                expanded.append(
                    ExpandedCase(
                        case_id=render_template(template.case_id_template, context),
                        description=render_template(template.description_template, context),
                        sql=render_template(template.sql_template, context),
                        tags=list(dict.fromkeys(self.tags + template.tags)),
                        handles=handles,
                        context=dict(context),
                    )
                )
        return expanded


def expand_variable_contexts(variables: Mapping[str, List[Any]]) -> List[Dict[str, Any]]:
    if not variables:
        return [{}]

    keys = list(variables.keys())
    value_lists = [variables[key] for key in keys]
    rows: List[Dict[str, Any]] = []
    for combination in itertools.product(*value_lists):
        context = {keys[idx]: combination[idx] for idx in range(len(keys))}
        rows.append(context)
    return rows


def load_suite(path: Path) -> SuiteSpec:
    payload = json.loads(path.read_text(encoding="utf-8"))
    return SuiteSpec.from_dict(payload, base_dir=path.parent)


def resolve_variable_values(payload: Any, *, base_dir: Path | None) -> List[Any]:
    if isinstance(payload, list):
        return payload

    if isinstance(payload, Mapping) and "from_json" in payload:
        if base_dir is None:
            raise ValueError("Cannot resolve from_json without a base directory")
        source_path = base_dir / str(payload["from_json"])
        loaded = json.loads(source_path.read_text(encoding="utf-8"))
        if "key" in payload:
            key = str(payload["key"])
            if not isinstance(loaded, Mapping) or key not in loaded:
                raise ValueError(f"JSON source {source_path} does not contain key {key!r}")
            loaded = loaded[key]
        if not isinstance(loaded, list):
            raise ValueError(f"JSON source {source_path} must resolve to a list")
        if "ids" in payload:
            wanted_ids = {str(item) for item in payload["ids"]}
            loaded = [
                item
                for item in loaded
                if isinstance(item, Mapping) and str(item.get("id")) in wanted_ids
            ]
        offset = int(payload.get("offset", 0))
        if offset < 0:
            raise ValueError("JSON source offset must be non-negative")
        loaded = loaded[offset:]
        if "limit" in payload:
            limit = int(payload["limit"])
            if limit < 0:
                raise ValueError("JSON source limit must be non-negative")
            loaded = loaded[:limit]
        return loaded

    raise ValueError(f"Unsupported variable source: {payload!r}")
