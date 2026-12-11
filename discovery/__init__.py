"""Stage F: AI 主動搜尋全台競賽模組。"""

from discovery.discover import DiscoveryPipeline, run_discovery
from discovery.query_builder import build_queries
from discovery.search_provider import SearchResult, get_search_provider
from discovery.source_registry import SourceRegistry
from discovery.source_validator import SourceValidator

__all__ = [
    "DiscoveryPipeline",
    "SearchResult",
    "SourceRegistry",
    "SourceValidator",
    "build_queries",
    "get_search_provider",
    "run_discovery",
]
