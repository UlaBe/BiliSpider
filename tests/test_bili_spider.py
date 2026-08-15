"""bili_spider 封装层单元测试。"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from bili_spider import BiliSpiderClient, SpiderConfig
from bili_spider.types import VideoInfo


class DummySession:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def get(self, url, params=None, headers=None, timeout=None):
        self.calls.append({"url": url, "params": params})
        payload = self.responses.pop(0)
        response = MagicMock()
        response.raise_for_status.return_value = None
        response.json.return_value = payload
        return response


def test_client_list_folders(monkeypatch: pytest.MonkeyPatch) -> None:
    import aa

    session = DummySession(
        [
            {
                "code": 0,
                "data": {
                    "list": [
                        {"id": 111, "title": "默认收藏夹", "media_count": 5},
                    ]
                },
            }
        ]
    )

    monkeypatch.setattr(aa, "create_session", lambda cookie: session)
    client = BiliSpiderClient(cookie="DedeUserID=123; SESSDATA=test")
    folders = client.list_folders()

    assert len(folders) == 1
    assert folders[0].media_id == 111
    assert folders[0].title == "默认收藏夹"


def test_client_get_video_info_returns_typed_result(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import info_spider

    def fake_get_video_info(url, cookie=None):
        return {
            "视频标题": "测试视频",
            "封面链接": "https://example.com/cover.jpg",
            "视频时长": "3:21",
            "播放量": "1.2万",
            "点赞数": "100",
            "投币数": "10",
            "收藏数": "20",
            "分享数": "5",
            "弹幕数": "30",
            "账号名称": "UP主",
            "粉丝数": "9.9万",
            "爬取时间": "2026-06-06 00:00:00",
            "视频链接": url,
        }

    monkeypatch.setattr(info_spider, "get_video_info", fake_get_video_info)

    client = BiliSpiderClient(cookie="SESSDATA=test")
    info = client.get_video_info("https://www.bilibili.com/video/BV1TEST?foo=bar")

    assert info is not None
    assert isinstance(info, VideoInfo)
    assert info.title == "测试视频"
    assert info.url.endswith("BV1TEST/")


def test_client_normalize_url() -> None:
    client = BiliSpiderClient()
    assert (
        client.normalize_url("https://www.bilibili.com/video/BV1xxx?p=1")
        == "https://www.bilibili.com/video/BV1xxx/"
    )


def test_client_crawl_favorite_only_exports_when_requested(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    import aa

    monkeypatch.setattr(
        aa,
        "list_folders",
        lambda cookie, session=None: [{"id": 999, "title": "测试夹", "media_count": 1}],
    )
    monkeypatch.setattr(
        aa,
        "fetch_favorite_urls",
        lambda **kwargs: ["https://www.bilibili.com/video/BV1AAA"],
    )

    saved_txt: list[str] = []
    exported_csv: list[str] = []

    monkeypatch.setattr(
        aa,
        "save_urls",
        lambda urls, output_path: saved_txt.append(output_path),
    )
    monkeypatch.setattr(
        aa,
        "export_video_infos",
        lambda **kwargs: exported_csv.append(kwargs["csv_path"]) or (1, 0),
    )

    client = BiliSpiderClient(
        SpiderConfig(cookie="SESSDATA=test", output_dir=tmp_path)
    )
    result = client.crawl_favorite(999)

    assert len(result.urls) == 1
    assert result.txt_path is None
    assert result.csv_export is None
    assert saved_txt == []
    assert exported_csv == []

    txt_path = tmp_path / "urls.txt"
    csv_path = tmp_path / "videos.csv"
    result = client.crawl_favorite(
        999,
        txt_path=txt_path,
        csv_path=csv_path,
    )

    assert result.txt_path == str(txt_path)
    assert result.csv_export is not None
    assert result.csv_export.success_count == 1


def test_client_download_audio_only(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    from bili_spider.adapters import download as download_adapter

    def fake_download_audio_only(url, cookie, output_dir="output"):
        target = Path(output_dir)
        target.mkdir(parents=True, exist_ok=True)
        audio_file = target / "audio_test.m4a"
        audio_file.write_bytes(b"fake-audio")
        return str(audio_file), "测试视频"

    monkeypatch.setattr(
        download_adapter,
        "download_audio_only",
        fake_download_audio_only,
    )

    client = BiliSpiderClient(
        SpiderConfig(cookie="SESSDATA=test", output_dir=tmp_path)
    )
    result = client.download_audio("https://www.bilibili.com/video/BV1TEST")

    assert result.title == "测试视频"
    assert result.audio_path.endswith("audio_test.m4a")
    assert Path(result.audio_path).exists()
