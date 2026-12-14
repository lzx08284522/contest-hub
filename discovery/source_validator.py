"""來源驗證模組（robots.txt 檢查、官方網域判斷、禮貌請求間隔 >= 2 秒）。"""

from __future__ import annotations

import time
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import requests

USER_AGENT = "ContestHubBot/1.0 (+https://github.com/lzx08284522/contest-hub)"

OFFICIAL_SUFFIXES = (
    ".gov.tw",
    ".edu.tw",
    ".nat.gov.tw",
)


def classify_authority(url: str) -> str:
    """區分官方/教育/公協會網域與第三方網站。"""
    host = (urlparse(url).hostname or "").lower()
    if any(host.endswith(suffix) for suffix in OFFICIAL_SUFFIXES):
        return "official"
    return "third_party"


class SourceValidator:
    """檢查 URL 合法性、robots.txt 並維持對同一網域至少 2 秒間隔。"""

    def __init__(self, min_delay_seconds: float = 2.0, timeout: int = 10) -> None:
        self.min_delay_seconds = max(2.0, min_delay_seconds)
        self.timeout = timeout
        self._robots_cache: dict[str, RobotFileParser | None] = {}
        self._last_fetch: dict[str, float] = {}

    @staticmethod
    def is_valid_http_url(url: str) -> bool:
        parsed = urlparse(url)
        return parsed.scheme in {"http", "https"} and bool(parsed.netloc)

    def can_fetch(self, url: str) -> tuple[bool, str | None]:
        if not self.is_valid_http_url(url):
            return False, "無效的 HTTP/HTTPS 網址"

        parsed = urlparse(url)
        origin = f"{parsed.scheme}://{parsed.netloc}"
        if origin not in self._robots_cache:
            rp = RobotFileParser()
            robots_url = f"{origin}/robots.txt"
            try:
                resp = requests.get(robots_url, headers={"User-Agent": USER_AGENT}, timeout=self.timeout)
                if resp.status_code == 200:
                    rp.parse(resp.text.splitlines())
                    self._robots_cache[origin] = rp
                elif resp.status_code == 404:
                    self._robots_cache[origin] = None
                else:
                    return False, "robots.txt 無法確認"
            except requests.RequestException:
                return False, "robots.txt 讀取失敗"

        rp = self._robots_cache[origin]
        if rp is not None and not rp.can_fetch(USER_AGENT, url):
            return False, "robots.txt 禁止爬取"
        return True, None

    def polite_wait(self, url: str) -> None:
        host = (urlparse(url).hostname or "").lower()
        now = time.monotonic()
        last = self._last_fetch.get(host)
        if last is not None:
            elapsed = now - last
            if elapsed < self.min_delay_seconds:
                time.sleep(self.min_delay_seconds - elapsed)
        self._last_fetch[host] = time.monotonic()
