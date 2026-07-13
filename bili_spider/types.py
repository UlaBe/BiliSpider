"""统一返回类型定义。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class FavoriteFolder:
    """收藏夹摘要。"""

    media_id: int
    title: str
    media_count: int

    @classmethod
    def from_api(cls, raw: dict[str, Any]) -> FavoriteFolder:
        return cls(
            media_id=int(raw.get("id", 0)),
            title=str(raw.get("title") or "未命名收藏夹"),
            media_count=int(raw.get("media_count") or 0),
        )


@dataclass
class VideoInfo:
    """视频元信息（字段与 info_spider 输出保持一致）。"""

    title: str
    cover_url: str
    duration: str
    view_count: str
    like_count: str
    coin_count: str
    favorite_count: str
    share_count: str
    danmaku_count: str
    author_name: str
    author_fans: str
    crawled_at: str
    url: str
    raw: dict[str, str] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: dict[str, str]) -> VideoInfo:
        return cls(
            title=data.get("视频标题", "未知标题"),
            cover_url=data.get("封面链接", ""),
            duration=data.get("视频时长", "未知"),
            view_count=data.get("播放量", "0"),
            like_count=data.get("点赞数", "0"),
            coin_count=data.get("投币数", "0"),
            favorite_count=data.get("收藏数", "0"),
            share_count=data.get("分享数", "0"),
            danmaku_count=data.get("弹幕数", "0"),
            author_name=data.get("账号名称", "未知"),
            author_fans=data.get("粉丝数", "0"),
            crawled_at=data.get("爬取时间", ""),
            url=data.get("视频链接", ""),
            raw=dict(data),
        )

    def to_dict(self) -> dict[str, str]:
        return dict(self.raw) if self.raw else {
            "视频标题": self.title,
            "封面链接": self.cover_url,
            "视频时长": self.duration,
            "播放量": self.view_count,
            "点赞数": self.like_count,
            "投币数": self.coin_count,
            "收藏数": self.favorite_count,
            "分享数": self.share_count,
            "弹幕数": self.danmaku_count,
            "账号名称": self.author_name,
            "粉丝数": self.author_fans,
            "爬取时间": self.crawled_at,
            "视频链接": self.url,
        }


@dataclass
class ExportResult:
    """批量导出结果。"""

    success_count: int
    failure_count: int
    output_path: str


@dataclass
class DownloadResult:
    """视频下载结果。"""

    video_path: str
    audio_path: str
    merged_path: str | None = None
    quality: str = "high"


@dataclass
class AudioDownloadResult:
    """仅音频下载结果。"""

    audio_path: str
    title: str


@dataclass
class CrawlResult:
    """收藏夹爬取流水线结果。"""

    media_id: int
    folder_title: str | None
    urls: list[str]
    txt_path: str | None = None
    csv_export: ExportResult | None = None
