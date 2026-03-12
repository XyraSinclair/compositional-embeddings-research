from __future__ import annotations

import re
from typing import Any, Mapping


TEMPLATE_PATTERN = re.compile(r"\{([A-Za-z0-9_.]+)\}")


def lookup_path(context: Mapping[str, Any], dotted_path: str) -> Any:
    current: Any = context
    for part in dotted_path.split("."):
        if not isinstance(current, Mapping) or part not in current:
            raise KeyError(f"Missing template value: {dotted_path}")
        current = current[part]
    return current


def render_template(template: str, context: Mapping[str, Any]) -> str:
    def replace(match: re.Match[str]) -> str:
        value = lookup_path(context, match.group(1))
        return str(value)

    return TEMPLATE_PATTERN.sub(replace, template)


def substitute_handle_aliases(sql: str, alias_to_handle: Mapping[str, str]) -> str:
    rendered = sql
    for alias in sorted(alias_to_handle, key=len, reverse=True):
        pattern = re.compile(rf"@{re.escape(alias)}\b")
        rendered = pattern.sub(f"@{alias_to_handle[alias]}", rendered)
    return rendered
