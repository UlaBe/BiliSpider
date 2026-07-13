"""BiliSpider 统一封装层 — 在不修改原始脚本的前提下提供规范化 API。"""

from bili_spider.client import BiliSpiderClient
from bili_spider.config import SpiderConfig
from bili_spider.types import (
    AudioDownloadResult,
    CrawlResult,
    DownloadResult,
    ExportResult,
    FavoriteFolder,
    VideoInfo,
)

__all__ = [
    "BiliSpiderClient",
    "SpiderConfig",
    "AudioDownloadResult",
    "CrawlResult",
    "DownloadResult",
    "ExportResult",
    "FavoriteFolder",
    "VideoInfo",
]

__version__ = "1.0.0"
