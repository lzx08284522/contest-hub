"""競賽來源登錄表（管理官方與第三方來源、追蹤錯誤與探索紀錄）。"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


@dataclass
class DiscoveredSource:
    url: str
    domain: str
    title: str
    authority: str = "third_party"  # "official" | "third_party"
    robots_allowed: bool = True
    status: str = "discovered"  # "discovered" | "fetched" | "blocked" | "error"
    last_error: str | None = None
    discovered_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class SourceRegistry:
    """維護探索到的來源清單與錯誤紀錄。"""

    def __init__(self, path: Path | None = None) -> None:
        self.path = path
        self.sources: dict[str, DiscoveredSource] = {}
        if self.path and self.path.exists():
            self.load()

    def register(self, source: DiscoveredSource) -> None:
        self.sources[source.url] = source

    def record_error(self, url: str, domain: str, title: str, error: str, authority: str = "third_party") -> None:
        self.sources[url] = DiscoveredSource(
            url=url,
            domain=domain,
            title=title,
            authority=authority,
            robots_allowed="robots.txt" not in error.lower(),
            status="blocked" if "403" in error or "robots.txt" in error.lower() else "error",
            last_error=error,
        )

    def save(self) -> None:
        if not self.path:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = [s.to_dict() for s in self.sources.values()]
        self.path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    def load(self) -> None:
        if not self.path or not self.path.exists():
            return
        items = json.loads(self.path.read_text(encoding="utf-8"))
        for item in items:
            src = DiscoveredSource(**item)
            self.sources[src.url] = src
