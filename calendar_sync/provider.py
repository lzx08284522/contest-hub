"""行事曆同步 Provider 抽象介面。"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class CalendarSyncProvider(ABC):
    @abstractmethod
    def upsert_event(self, calendar_id: str, uid: str, ics_payload: str, dry_run: bool = False) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def delete_event(self, calendar_id: str, uid: str, dry_run: bool = False) -> dict[str, Any]:
        raise NotImplementedError
