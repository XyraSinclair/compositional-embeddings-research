from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Dict, Optional


DEFAULT_PUBLIC_API_KEY = "scry_public_readonly_v1_2026"
DEFAULT_API_BASE = "https://api.exopriors.com"


@dataclass(frozen=True)
class ResolvedApiKey:
    value: str
    source: str


def resolve_api_key(explicit: Optional[str] = None) -> ResolvedApiKey:
    if explicit:
        return ResolvedApiKey(value=explicit, source="explicit")

    env_key = os.environ.get("EXOPRIORS_API_KEY")
    if env_key:
        return ResolvedApiKey(value=env_key, source="env:EXOPRIORS_API_KEY")

    return ResolvedApiKey(value=DEFAULT_PUBLIC_API_KEY, source="public-default")


class ScryClient:
    def __init__(self, api_base: str = DEFAULT_API_BASE, api_key: Optional[str] = None, timeout_seconds: int = 120):
        resolved = resolve_api_key(api_key)
        self.api_base = api_base.rstrip("/")
        self.api_key = resolved.value
        self.api_key_source = resolved.source
        self.timeout_seconds = timeout_seconds
        self.user_agent = "compositional-embeddings-research/0.1"

    def embed(self, *, name: str, text: str, model: str = "voyage-4-lite") -> Dict[str, Any]:
        payload = {"name": name, "text": text, "model": model}
        return self._request_json(
            path="/v1/scry/embed",
            method="POST",
            body=json.dumps(payload).encode("utf-8"),
            content_type="application/json",
        )

    def query(self, sql: str) -> Dict[str, Any]:
        return self._request_json(
            path="/v1/scry/query",
            method="POST",
            body=sql.encode("utf-8"),
            content_type="text/plain",
        )

    def _request_json(self, *, path: str, method: str, body: bytes, content_type: str) -> Dict[str, Any]:
        request = urllib.request.Request(
            f"{self.api_base}{path}",
            data=body,
            method=method,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": content_type,
                "Accept": "application/json",
                "User-Agent": self.user_agent,
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout_seconds) as response:
                raw = response.read().decode("utf-8")
                return json.loads(raw)
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"{method} {path} failed with {exc.code}: {detail}") from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(f"{method} {path} failed: {exc.reason}") from exc
