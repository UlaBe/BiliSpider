from __future__ import annotations

from pathlib import Path

import pytest

import aa


class DummyResponse:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self) -> None:
        return None

    def json(self):
        return self.payload


class DummySession:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def get(self, url, params=None, headers=None, timeout=None):
        self.calls.append(
            {
                "url": url,
                "params": params,
                "headers": headers,
                "timeout": timeout,
            }
        )
        if not self.responses:
            raise AssertionError("没有更多 mock 响应可返回。")
        return DummyResponse(self.responses.pop(0))


def test_extract_mid_from_cookie() -> None:
    cookie = "foo=1; DedeUserID=3546568663763846; bar=2"
    assert aa.extract_mid_from_cookie(cookie) == 3546568663763846


def test_build_video_url() -> None:
    assert aa.build_video_url(" BV1CHd6BdEea ") == "https://www.bilibili.com/video/BV1CHd6BdEea"


def test_load_cookie_from_reference(tmp_path: Path) -> None:
    reference = tmp_path / "reference.md"
    reference.write_text(
        "我的cookie\n```\nSESSDATA=abc; DedeUserID=123\n```\n",
        encoding="utf-8",
    )
    assert aa.load_cookie_from_reference(reference) == "SESSDATA=abc; DedeUserID=123"


def test_fetch_favorite_urls_single_page_filters_non_video() -> None:
    session = DummySession(
        [
            {
                "code": 0,
                "data": {
                    "has_more": False,
                    "medias": [
                        {"type": 2, "bvid": "BV1AAA"},
                        {"type": 12, "bvid": "AU1SHOULD_SKIP"},
                        {"type": 2, "bv_id": "BV1BBB"},
                        {"type": 2, "title": "missing-bvid"},
                    ],
                },
            }
        ]
    )

    urls = aa.fetch_favorite_urls(
        media_id=123,
        cookie="DedeUserID=3546568663763846; SESSDATA=test",
        session=session,
    )

    assert urls == [
        "https://www.bilibili.com/video/BV1AAA",
        "https://www.bilibili.com/video/BV1BBB",
    ]
    assert session.calls[0]["params"]["pn"] == 1
    assert session.calls[0]["params"]["ps"] == 20


def test_fetch_favorite_urls_multi_page() -> None:
    session = DummySession(
        [
            {
                "code": 0,
                "data": {
                    "has_more": True,
                    "medias": [
                        {"type": 2, "bvid": "BV1PAGE1"},
                    ],
                },
            },
            {
                "code": 0,
                "data": {
                    "has_more": False,
                    "medias": [
                        {"type": 2, "bvid": "BV1PAGE2"},
                    ],
                },
            },
        ]
    )

    urls = aa.fetch_favorite_urls(
        media_id=456,
        cookie="DedeUserID=3546568663763846; SESSDATA=test",
        session=session,
    )

    assert urls == [
        "https://www.bilibili.com/video/BV1PAGE1",
        "https://www.bilibili.com/video/BV1PAGE2",
    ]
    assert [call["params"]["pn"] for call in session.calls] == [1, 2]


def test_fetch_favorite_urls_raises_on_api_error() -> None:
    session = DummySession(
        [
            {
                "code": -101,
                "message": "账号未登录",
                "data": {},
            }
        ]
    )

    with pytest.raises(aa.BilibiliAPIError, match="账号未登录"):
        aa.fetch_favorite_urls(
            media_id=456,
            cookie="DedeUserID=3546568663763846; SESSDATA=test",
            session=session,
        )


def test_list_folders_returns_folder_list() -> None:
    session = DummySession(
        [
            {
                "code": 0,
                "data": {
                    "list": [
                        {"id": 111, "title": "默认收藏夹", "media_count": 5},
                        {"id": 222, "title": "教程", "media_count": 10},
                    ]
                },
            }
        ]
    )

    folders = aa.list_folders(
        cookie="DedeUserID=3546568663763846; SESSDATA=test",
        session=session,
    )

    assert folders[0]["id"] == 111
    assert session.calls[0]["params"]["up_mid"] == 3546568663763846


def test_normalize_media_id_accepts_text() -> None:
    assert aa.normalize_media_id("media_id=123456") == 123456


def test_save_urls_creates_parent_directory(tmp_path: Path) -> None:
    output_path = tmp_path / "nested" / "urls.txt"

    aa.save_urls(["https://www.bilibili.com/video/BV1AAA"], str(output_path))

    assert output_path.exists()
    assert output_path.read_text(encoding="utf-8").strip().endswith("BV1AAA")


def test_export_video_infos_saves_only_successful_rows(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured_rows = []

    def fake_get_video_info(url: str, cookie: str | None = None):
        if url.endswith("BAD"):
            return None
        return {
            "视频标题": f"title-{url[-3:]}",
            "封面链接": "cover",
            "视频时长": "1:00",
            "播放量": "1",
            "点赞数": "2",
            "投币数": "3",
            "收藏数": "4",
            "分享数": "5",
            "弹幕数": "6",
            "账号名称": "tester",
            "粉丝数": "7",
            "爬取时间": "2026-06-06 00:00:00",
            "视频链接": url,
        }

    def fake_save_video_info(video_info, filename="unused.csv"):
        captured_rows.append((video_info["视频链接"], filename))

    monkeypatch.setattr(aa, "get_video_info", fake_get_video_info)
    monkeypatch.setattr(aa, "save_video_info", fake_save_video_info)

    success_count, failure_count = aa.export_video_infos(
        urls=[
            "https://www.bilibili.com/video/BV1GOOD",
            "https://www.bilibili.com/video/BAD",
        ],
        cookie="SESSDATA=test",
        csv_path=str(tmp_path / "result.csv"),
    )

    assert success_count == 1
    assert failure_count == 1
    assert captured_rows == [
        (
            "https://www.bilibili.com/video/BV1GOOD",
            str(tmp_path / "result.csv"),
        )
    ]
