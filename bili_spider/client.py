"""统一客户端 — 封装 aa / info_spider / hight_resolution_spider / utils / space_audio。"""

from __future__ import annotations

import os
from pathlib import Path

import aa
import info_spider
from bili_spider.adapters import audio as audio_adapter
from bili_spider.adapters import download as download_adapter
from bili_spider.config import SpiderConfig
from bili_spider.types import (
    AudioDownloadResult,
    CrawlResult,
    DownloadResult,
    ExportResult,
    FavoriteFolder,
    VideoInfo,
)


class BiliSpiderClient:
    """
    BiliSpider 统一入口。

    用法示例::

        from bili_spider import BiliSpiderClient, SpiderConfig

        client = BiliSpiderClient(cookie="SESSDATA=...")
        folders = client.list_folders()
        info = client.get_video_info("https://www.bilibili.com/video/BV1xxx")
        client.download_video("https://www.bilibili.com/video/BV1xxx", quality="high")
    """

    def __init__(
        self,
        config: SpiderConfig | None = None,
        *,
        cookie: str | None = None,
    ) -> None:
        self.config = config or SpiderConfig()
        if cookie is not None:
            self.config.cookie = cookie

    # ------------------------------------------------------------------
    # 内部工具
    # ------------------------------------------------------------------

    def resolve_cookie(self, cookie: str | None = None) -> str:
        """按优先级解析 Cookie：参数 > 实例配置 > 环境变量 > reference.md。"""
        explicit = cookie or self.config.cookie
        if explicit:
            return explicit.strip()

        env_cookie = os.getenv("BILIBILI_COOKIE")
        if env_cookie:
            return env_cookie.strip()

        ref_cookie = aa.load_cookie_from_reference(self.config.reference_path)
        if ref_cookie:
            return ref_cookie.strip()

        raise ValueError(
            "未找到可用 Cookie。请传入 cookie 参数，或设置环境变量 BILIBILI_COOKIE，"
            "或在 reference.md 中提供 Cookie。"
        )

    @staticmethod
    def normalize_url(url: str) -> str:
        """去除查询参数，得到标准视频页 URL。"""
        clean = url.strip().split("?")[0]
        # B 站视频页需带末尾斜杠，否则返回的页面不含 window.__playinfo__ 数据
        if not clean.endswith("/"):
            clean += "/"
        return clean

    @staticmethod
    def normalize_media_id(raw_value: str | int) -> int:
        """把 media_id 输入规范化为整数。"""
        if isinstance(raw_value, int):
            return raw_value
        return aa.normalize_media_id(str(raw_value))

    def _ensure_output_dir(self, path: str | Path) -> Path:
        target = Path(path)
        if not target.is_absolute():
            target = self.config.output_dir / target
        target.parent.mkdir(parents=True, exist_ok=True)
        return target

    # ------------------------------------------------------------------
    # 收藏夹
    # ------------------------------------------------------------------

    def list_folders(self, *, cookie: str | None = None) -> list[FavoriteFolder]:
        """列出当前账号创建的全部收藏夹。"""
        resolved_cookie = self.resolve_cookie(cookie)
        raw_folders = aa.list_folders(resolved_cookie)
        return [FavoriteFolder.from_api(item) for item in raw_folders]

    def fetch_favorite_urls(
        self,
        media_id: str | int,
        *,
        cookie: str | None = None,
        page_size: int | None = None,
        sleep_seconds: float | None = None,
    ) -> list[str]:
        """分页获取单个收藏夹内的全部视频 URL。"""
        resolved_cookie = self.resolve_cookie(cookie)
        return aa.fetch_favorite_urls(
            media_id=self.normalize_media_id(media_id),
            cookie=resolved_cookie,
            page_size=page_size or self.config.page_size,
            sleep_seconds=(
                self.config.sleep_seconds
                if sleep_seconds is None
                else sleep_seconds
            ),
        )

    def save_urls(self, urls: list[str], output_path: str | Path) -> Path:
        """将 URL 列表写入文本文件。"""
        path = self._ensure_output_dir(output_path)
        aa.save_urls(urls, str(path))
        return path

    def export_video_infos(
        self,
        urls: list[str],
        csv_path: str | Path,
        *,
        cookie: str | None = None,
        sleep_seconds: float | None = None,
    ) -> ExportResult:
        """批量抓取视频信息并追加写入 CSV。"""
        resolved_cookie = self.resolve_cookie(cookie)
        path = self._ensure_output_dir(csv_path)
        success_count, failure_count = aa.export_video_infos(
            urls=urls,
            cookie=resolved_cookie,
            csv_path=str(path),
            sleep_seconds=(
                self.config.sleep_seconds
                if sleep_seconds is None
                else sleep_seconds
            ),
        )
        return ExportResult(
            success_count=success_count,
            failure_count=failure_count,
            output_path=str(path),
        )

    def crawl_favorite(
        self,
        media_id: str | int,
        *,
        cookie: str | None = None,
        txt_path: str | Path | None = None,
        csv_path: str | Path | None = None,
        sleep_seconds: float | None = None,
    ) -> CrawlResult:
        """
        收藏夹一站式爬取：获取 URL，可选导出 txt / CSV。

        若未指定输出路径，默认写入 output/ 目录。
        """
        normalized_id = self.normalize_media_id(media_id)
        folders = self.list_folders(cookie=cookie)
        matched = next(
            (folder for folder in folders if folder.media_id == normalized_id),
            None,
        )

        urls = self.fetch_favorite_urls(
            normalized_id,
            cookie=cookie,
            sleep_seconds=sleep_seconds,
        )

        saved_txt: str | None = None
        if txt_path is not None and urls:
            saved_txt = str(self.save_urls(urls, txt_path))

        csv_export: ExportResult | None = None
        if csv_path is not None and urls:
            csv_export = self.export_video_infos(
                urls=urls,
                csv_path=csv_path,
                cookie=cookie,
                sleep_seconds=sleep_seconds,
            )

        return CrawlResult(
            media_id=normalized_id,
            folder_title=matched.title if matched else None,
            urls=urls,
            txt_path=saved_txt,
            csv_export=csv_export,
        )

    # ------------------------------------------------------------------
    # 视频信息
    # ------------------------------------------------------------------

    def get_video_info(
        self,
        url: str,
        *,
        cookie: str | None = None,
    ) -> VideoInfo | None:
        """获取单个视频的元信息。"""
        resolved_cookie = self.resolve_cookie(cookie)
        clean_url = self.normalize_url(url)
        raw = info_spider.get_video_info(clean_url, cookie=resolved_cookie)
        if not raw:
            return None
        return VideoInfo.from_dict(raw)

    def save_video_info(
        self,
        video_info: VideoInfo | dict[str, str],
        filename: str | Path,
    ) -> Path:
        """将视频信息追加写入 CSV。"""
        path = self._ensure_output_dir(filename)
        payload = (
            video_info.to_dict()
            if isinstance(video_info, VideoInfo)
            else video_info
        )
        info_spider.save_video_info(payload, filename=str(path))
        return path

    def download_cover(
        self,
        cover_url: str,
        title: str,
        save_dir: str | Path | None = None,
    ) -> str | None:
        """下载高清封面图片。"""
        target_dir = save_dir or self.config.output_dir / "covers"
        return info_spider.download_cover(
            cover_url,
            title,
            save_dir=str(target_dir),
        )

    # ------------------------------------------------------------------
    # 视频下载
    # ------------------------------------------------------------------

    def download_video(
        self,
        url: str,
        *,
        quality: str = "high",
        cookie: str | None = None,
        merge: bool = True,
    ) -> DownloadResult:
        """
        下载视频与音频流，可选合并。

        quality:
            - ``high``    — 使用 hight_resolution_spider（最高分辨率）
            - ``standard``— 使用 utils（默认清晰度）
        """
        clean_url = self.normalize_url(url)
        resolved_cookie = self.resolve_cookie(cookie)

        if quality == "high":
            import hight_resolution_spider

            files = hight_resolution_spider.get_video_audio(
                clean_url,
                resolved_cookie,
            )
            result_quality = "high"
        elif quality == "standard":
            import utils

            files = utils.get_video_audio(clean_url)
            result_quality = "standard"
        else:
            raise ValueError("quality 仅支持 'high' 或 'standard'。")

        merged_path: str | None = None
        if merge:
            self.combine_video_audio(files)
            merged_path = self._guess_merged_path(files[0])

        return DownloadResult(
            video_path=files[0],
            audio_path=files[1],
            merged_path=merged_path,
            quality=result_quality,
        )

    def download_audio(
        self,
        url: str,
        *,
        cookie: str | None = None,
        output_dir: str | Path | None = None,
    ) -> AudioDownloadResult:
        """仅下载音频流，不下载视频。"""
        clean_url = self.normalize_url(url)
        resolved_cookie = self.resolve_cookie(cookie)
        target_dir = output_dir or self.config.output_dir / "audio"
        audio_path, title = download_adapter.download_audio_only(
            clean_url,
            resolved_cookie,
            output_dir=target_dir,
        )
        return AudioDownloadResult(audio_path=audio_path, title=title)

    def combine_video_audio(self, files: list[str]) -> None:
        """合并已下载的视频与音频文件。"""
        import utils

        utils.combine_video_audio(files)

    @staticmethod
    def _guess_merged_path(video_file: str) -> str | None:
        """根据 utils.combine_video_audio 的输出规则推断合并文件路径。"""
        filename = Path(video_file).name
        suffix = filename[5:] if filename.startswith("video") else filename[6:]
        candidate = Path("output") / Path(suffix).stem / suffix
        return str(candidate) if candidate.exists() else None

    # ------------------------------------------------------------------
    # 音频处理
    # ------------------------------------------------------------------

    def split_audio_by_silence(
        self,
        input_path: str | Path,
        output_dir: str | Path | None = None,
        *,
        min_silence_len: int = 200,
        silence_thresh: int = -40,
        keep_silence: int = 100,
    ) -> int:
        """按静音切分音频文件。"""
        target_dir = output_dir or self.config.output_dir / "silence_chunks"
        return audio_adapter.split_audio_by_silence(
            str(input_path),
            str(target_dir),
            min_silence_len=min_silence_len,
            silence_thresh=silence_thresh,
            keep_silence=keep_silence,
        )

    def separate_vocals(
        self,
        input_path: str | Path,
        output_dir: str | Path | None = None,
    ) -> str:
        """使用 Spleeter 分离人声与伴奏。"""
        target_dir = output_dir or self.config.output_dir / "vocals"
        Path(target_dir).mkdir(parents=True, exist_ok=True)
        audio_adapter.separate_vocals_spleeter(str(input_path), str(target_dir))
        return str(target_dir)
