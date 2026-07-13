#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""抓取哔哩哔哩单个收藏夹中的全部视频 URL。"""

from __future__ import annotations

import argparse
import os
import re
import sys
import time
from pathlib import Path
from typing import Any

import requests

from info_spider import get_video_info, save_video_info

FOLDER_LIST_API = "https://api.bilibili.com/x/v3/fav/folder/created/list-all"
RESOURCE_LIST_API = "https://api.bilibili.com/x/v3/fav/resource/list"
DEFAULT_PAGE_SIZE = 20
DEFAULT_TIMEOUT = 15


class BilibiliAPIError(RuntimeError):
    """哔哩哔哩接口调用失败。"""


def build_headers(
    cookie: str,
    referer: str = "https://www.bilibili.com/",
) -> dict[str, str]:
    """构造基础请求头。"""
    return {
        "Referer": referer,
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        ),
        "Cookie": cookie,
    }


def create_session(cookie: str) -> requests.Session:
    """创建带默认请求头的会话。"""
    session = requests.Session()
    session.headers.update(build_headers(cookie))
    return session


def parse_cookie_value(cookie: str, key: str) -> str | None:
    """从整段 Cookie 字符串中提取指定字段。"""
    match = re.search(rf"{re.escape(key)}=([^;]+)", cookie)
    return match.group(1) if match else None


def extract_mid_from_cookie(cookie: str) -> int:
    """从 Cookie 中提取当前登录用户的 mid。"""
    mid = parse_cookie_value(cookie, "DedeUserID")
    if not mid:
        raise ValueError("Cookie 中缺少 DedeUserID，无法列出当前账号收藏夹。")
    return int(mid)


def load_cookie_from_reference(reference_path: Path | None = None) -> str | None:
    """从 reference.md 中读取示例 Cookie。"""
    if reference_path is None:
        reference_path = Path(__file__).with_name("reference.md")
    if not reference_path.exists():
        return None

    content = reference_path.read_text(encoding="utf-8")
    match = re.search(r"我的cookie\s*```(.*?)```", content, flags=re.DOTALL)
    if not match:
        return None

    cookie = match.group(1).strip()
    return cookie or None


def resolve_cookie(explicit_cookie: str | None = None) -> str:
    """按优先级解析 Cookie。"""
    cookie = (
        explicit_cookie
        or os.getenv("BILIBILI_COOKIE")
        or load_cookie_from_reference()
    )
    if not cookie:
        raise ValueError(
            "未找到可用 Cookie。请使用 --cookie 传入，或设置环境变量 BILIBILI_COOKIE，"
            "或在 reference.md 中提供 Cookie。"
        )
    return cookie.strip()


def api_get_json(
    session: requests.Session,
    url: str,
    params: dict[str, Any],
    referer: str = "https://www.bilibili.com/",
) -> dict[str, Any]:
    """请求哔哩哔哩接口并校验返回。"""
    response = session.get(
        url,
        params=params,
        headers={"Referer": referer},
        timeout=DEFAULT_TIMEOUT,
    )
    response.raise_for_status()
    payload = response.json()

    if payload.get("code") != 0:
        message = payload.get("message") or payload.get("msg") or "未知错误"
        raise BilibiliAPIError(
            f"接口调用失败: code={payload.get('code')}, message={message}"
        )

    data = payload.get("data")
    if data is None:
        raise BilibiliAPIError("接口返回缺少 data 字段。")
    return data


def list_folders(
    cookie: str,
    session: requests.Session | None = None,
) -> list[dict[str, Any]]:
    """列出当前账号创建的收藏夹。"""
    own_session = session or create_session(cookie)
    params = {
        "up_mid": extract_mid_from_cookie(cookie),
        "type": 2,
        "web_location": "333.1387",
    }
    data = api_get_json(own_session, FOLDER_LIST_API, params)
    folders = data.get("list") or []
    if not isinstance(folders, list):
        raise BilibiliAPIError("收藏夹列表格式异常。")
    return folders


def build_video_url(bvid: str) -> str:
    """把 bvid 转成标准视频链接。"""
    clean_bvid = bvid.strip()
    if not clean_bvid:
        raise ValueError("bvid 不能为空。")
    return f"https://www.bilibili.com/video/{clean_bvid}"


def extract_video_urls(medias: list[dict[str, Any]]) -> list[str]:
    """从接口返回的媒体列表中过滤视频 URL。"""
    urls: list[str] = []
    for media in medias:
        bvid = str(media.get("bvid") or media.get("bv_id") or "").strip()
        media_type = media.get("type")
        if not bvid:
            continue
        if media_type not in (2, None):
            continue
        urls.append(build_video_url(bvid))
    return urls


def fetch_favorite_urls(
    media_id: int,
    cookie: str,
    session: requests.Session | None = None,
    page_size: int = DEFAULT_PAGE_SIZE,
    sleep_seconds: float = 0.0,
) -> list[str]:
    """分页获取单个收藏夹内的全部视频 URL。"""
    if page_size < 1 or page_size > DEFAULT_PAGE_SIZE:
        raise ValueError("page_size 必须在 1 到 20 之间。")

    own_session = session or create_session(cookie)
    page = 1
    all_urls: list[str] = []

    while True:
        params = {
            "media_id": media_id,
            "pn": page,
            "ps": page_size,
            "platform": "web",
        }
        referer = f"https://space.bilibili.com/{extract_mid_from_cookie(cookie)}/favlist"
        data = api_get_json(own_session, RESOURCE_LIST_API, params, referer=referer)
        medias = data.get("medias") or []

        if not isinstance(medias, list):
            raise BilibiliAPIError("收藏夹内容格式异常。")
        if not medias:
            break

        all_urls.extend(extract_video_urls(medias))

        has_more = data.get("has_more")
        if has_more is False or has_more == 0:
            break
        if has_more is None and len(medias) < page_size:
            break

        page += 1
        if sleep_seconds > 0:
            time.sleep(sleep_seconds)

    return all_urls


def save_urls(urls: list[str], output_path: str) -> None:
    """把结果写入文本文件。"""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(urls) + ("\n" if urls else ""), encoding="utf-8")


def export_video_infos(
    urls: list[str],
    cookie: str,
    csv_path: str,
    sleep_seconds: float = 0.0,
) -> tuple[int, int]:
    """批量抓取视频信息并导出到 CSV。"""
    success_count = 0
    failure_count = 0

    for url in urls:
        try:
            video_info = get_video_info(url, cookie=cookie)
        except Exception as exc:
            print(f"抓取视频信息失败: {url} -> {exc}", file=sys.stderr)
            failure_count += 1
            continue

        if not video_info:
            print(f"抓取视频信息失败: {url} -> 未返回有效信息", file=sys.stderr)
            failure_count += 1
            continue

        save_video_info(video_info, filename=csv_path)
        success_count += 1

        if sleep_seconds > 0:
            time.sleep(sleep_seconds)

    return success_count, failure_count


def normalize_media_id(raw_value: str) -> int:
    """把输入转换为 media_id。"""
    match = re.search(r"(\d+)", raw_value)
    if not match:
        raise ValueError("media_id 必须是数字，或包含数字的字符串。")
    return int(match.group(1))


def print_folders(folders: list[dict[str, Any]]) -> None:
    """打印收藏夹摘要。"""
    if not folders:
        print("当前账号下未找到收藏夹。")
        return

    print("当前账号收藏夹：")
    for folder in folders:
        folder_id = folder.get("id", "未知")
        title = folder.get("title", "未命名收藏夹")
        media_count = folder.get("media_count", 0)
        print(f"- {title} | media_id={folder_id} | 数量={media_count}")


def build_parser() -> argparse.ArgumentParser:
    """构造命令行参数解析器。"""
    parser = argparse.ArgumentParser(
        description="抓取哔哩哔哩单个收藏夹中的全部视频 URL"
    )
    parser.add_argument(
        "media_id",
        nargs="?",
        help="目标收藏夹 media_id；不传时默认仅列出当前账号收藏夹。",
    )
    parser.add_argument("--cookie", help="直接传入完整 Cookie。")
    parser.add_argument(
        "--list-folders",
        action="store_true",
        help="先列出当前账号收藏夹。",
    )
    parser.add_argument("--output", help="把结果写入指定文本文件。")
    parser.add_argument("--csv", help="把收藏夹内视频详情批量导出到 CSV 文件。")
    parser.add_argument(
        "--page-size",
        type=int,
        default=DEFAULT_PAGE_SIZE,
        help="每页拉取数量，取值范围 1-20，默认 20。",
    )
    parser.add_argument(
        "--sleep",
        type=float,
        default=0.0,
        help="分页抓取间隔秒数，默认 0。",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """命令行入口。"""
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        cookie = resolve_cookie(args.cookie)
        folders = []
        if args.list_folders or not args.media_id:
            folders = list_folders(cookie)
            print_folders(folders)
            if not args.media_id:
                return 0

        media_id = normalize_media_id(args.media_id)
        urls = fetch_favorite_urls(
            media_id=media_id,
            cookie=cookie,
            page_size=args.page_size,
            sleep_seconds=args.sleep,
        )
    except Exception as exc:
        print(f"执行失败: {exc}", file=sys.stderr)
        return 1

    if not urls:
        print("未获取到任何视频 URL。")
        return 1

    if args.list_folders and not folders:
        folders = list_folders(cookie)
    if folders:
        matched_folder = next(
            (item for item in folders if item.get("id") == media_id),
            None,
        )
        if matched_folder:
            print(f"\n收藏夹：{matched_folder.get('title', '未命名收藏夹')}")

    print(f"\n共获取到 {len(urls)} 个视频 URL：")
    for url in urls:
        print(url)

    if args.output:
        save_urls(urls, args.output)
        print(f"\n结果已保存到: {args.output}")

    if args.csv:
        success_count, failure_count = export_video_infos(
            urls=urls,
            cookie=cookie,
            csv_path=args.csv,
            sleep_seconds=args.sleep,
        )
        print(
            "\nCSV 导出完成: "
            f"成功 {success_count} 条，失败 {failure_count} 条 -> {args.csv}"
        )
        if success_count == 0:
            return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

