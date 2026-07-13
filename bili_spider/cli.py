#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""BiliSpider 统一命令行入口。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from bili_spider.client import BiliSpiderClient
from bili_spider.config import SpiderConfig


def _build_client(args: argparse.Namespace) -> BiliSpiderClient:
    config = SpiderConfig(
        cookie=args.cookie,
        output_dir=Path(args.output_dir),
        sleep_seconds=args.sleep,
        page_size=args.page_size,
    )
    return BiliSpiderClient(config)


def _cmd_folders(args: argparse.Namespace) -> int:
    client = _build_client(args)
    folders = client.list_folders()
    if not folders:
        print("当前账号下未找到收藏夹。")
        return 0

    print("当前账号收藏夹：")
    for folder in folders:
        print(
            f"- {folder.title} | media_id={folder.media_id} | 数量={folder.media_count}"
        )
    return 0


def _cmd_fav_urls(args: argparse.Namespace) -> int:
    client = _build_client(args)
    urls = client.fetch_favorite_urls(args.media_id)
    if not urls:
        print("未获取到任何视频 URL。")
        return 1

    print(f"共获取到 {len(urls)} 个视频 URL：")
    for url in urls:
        print(url)

    if args.output:
        path = client.save_urls(urls, args.output)
        print(f"\n结果已保存到: {path}")
    return 0


def _cmd_fav_crawl(args: argparse.Namespace) -> int:
    client = _build_client(args)
    result = client.crawl_favorite(
        args.media_id,
        txt_path=args.output,
        csv_path=args.csv,
    )

    if result.folder_title:
        print(f"收藏夹：{result.folder_title}")
    print(f"共获取到 {len(result.urls)} 个视频 URL。")

    if result.txt_path:
        print(f"URL 列表已保存: {result.txt_path}")
    if result.csv_export:
        export = result.csv_export
        print(
            f"CSV 导出完成: 成功 {export.success_count} 条，"
            f"失败 {export.failure_count} 条 -> {export.output_path}"
        )
        if export.success_count == 0:
            return 1
    return 0 if result.urls else 1


def _cmd_video_info(args: argparse.Namespace) -> int:
    client = _build_client(args)
    info = client.get_video_info(args.url)
    if not info:
        print("未能获取到视频信息。", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(info.to_dict(), ensure_ascii=False, indent=2))
    else:
        for key, value in info.to_dict().items():
            print(f"{key}: {value}")

    if args.csv:
        path = client.save_video_info(info, args.csv)
        print(f"\n信息已保存到: {path}")

    if args.cover:
        cover_path = client.download_cover(info.cover_url, info.title)
        if cover_path:
            print(f"封面已下载: {cover_path}")
    return 0


def _cmd_download(args: argparse.Namespace) -> int:
    client = _build_client(args)
    result = client.download_video(
        args.url,
        quality=args.quality,
        merge=not args.no_merge,
    )
    print(f"视频文件: {result.video_path}")
    print(f"音频文件: {result.audio_path}")
    if result.merged_path:
        print(f"合并文件: {result.merged_path}")
    return 0


def _cmd_download_audio(args: argparse.Namespace) -> int:
    client = _build_client(args)
    result = client.download_audio(
        args.url,
        output_dir=args.output_dir_audio,
    )
    print(f"标题: {result.title}")
    print(f"音频文件: {result.audio_path}")
    return 0


def _cmd_audio_split(args: argparse.Namespace) -> int:
    client = _build_client(args)
    count = client.split_audio_by_silence(
        args.input,
        output_dir=args.output_dir_chunks,
        min_silence_len=args.min_silence_len,
        silence_thresh=args.silence_thresh,
        keep_silence=args.keep_silence,
    )
    print(f"共导出 {count} 个音频片段。")
    return 0


def _cmd_audio_separate(args: argparse.Namespace) -> int:
    client = _build_client(args)
    output_dir = client.separate_vocals(args.input, args.output_dir_vocals)
    print(f"人声分离完成，输出目录: {output_dir}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="bili-spider",
        description="BiliSpider 统一命令行工具",
    )
    parser.add_argument("--cookie", help="哔哩哔哩 Cookie（也可通过 BILIBILI_COOKIE 环境变量传入）")
    parser.add_argument(
        "--output-dir",
        default="output",
        help="默认输出目录，默认 output",
    )
    parser.add_argument(
        "--sleep",
        type=float,
        default=0.0,
        help="请求间隔秒数，默认 0",
    )
    parser.add_argument(
        "--page-size",
        type=int,
        default=20,
        help="收藏夹分页大小（1-20），默认 20",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    # favorites list
    folders_parser = subparsers.add_parser("folders", help="列出当前账号收藏夹")
    folders_parser.set_defaults(handler=_cmd_folders)

    # favorites urls
    fav_urls_parser = subparsers.add_parser("fav-urls", help="获取收藏夹内视频 URL")
    fav_urls_parser.add_argument("media_id", help="收藏夹 media_id")
    fav_urls_parser.add_argument("--output", help="将 URL 写入指定文本文件")
    fav_urls_parser.set_defaults(handler=_cmd_fav_urls)

    # favorites crawl (urls + optional csv)
    fav_crawl_parser = subparsers.add_parser(
        "fav-crawl",
        help="爬取收藏夹并导出 URL / CSV",
    )
    fav_crawl_parser.add_argument("media_id", help="收藏夹 media_id")
    fav_crawl_parser.add_argument("--output", help="URL 列表输出路径")
    fav_crawl_parser.add_argument("--csv", help="视频详情 CSV 输出路径")
    fav_crawl_parser.set_defaults(handler=_cmd_fav_crawl)

    # video info
    info_parser = subparsers.add_parser("info", help="获取单个视频信息")
    info_parser.add_argument("url", help="B站视频链接")
    info_parser.add_argument("--json", action="store_true", help="以 JSON 格式输出")
    info_parser.add_argument("--csv", help="保存到 CSV 文件")
    info_parser.add_argument("--cover", action="store_true", help="同时下载封面")
    info_parser.set_defaults(handler=_cmd_video_info)

    # download
    download_parser = subparsers.add_parser("download", help="下载视频")
    download_parser.add_argument("url", help="B站视频链接")
    download_parser.add_argument(
        "--quality",
        choices=["high", "standard"],
        default="high",
        help="下载清晰度：high=最高分辨率，standard=默认",
    )
    download_parser.add_argument(
        "--no-merge",
        action="store_true",
        help="仅下载音视频流，不合并",
    )
    download_parser.set_defaults(handler=_cmd_download)

    # download audio only
    audio_download_parser = subparsers.add_parser(
        "download-audio",
        help="仅下载音频（不下载视频）",
    )
    audio_download_parser.add_argument("url", help="B站视频链接")
    audio_download_parser.add_argument(
        "--output-dir-audio",
        help="音频输出目录，默认 <output-dir>/audio",
    )
    audio_download_parser.set_defaults(handler=_cmd_download_audio)

    # audio split
    split_parser = subparsers.add_parser("audio-split", help="按静音切分音频")
    split_parser.add_argument("input", help="输入音频文件路径")
    split_parser.add_argument(
        "--output-dir-chunks",
        help="切片输出目录，默认 <output-dir>/silence_chunks",
    )
    split_parser.add_argument("--min-silence-len", type=int, default=200)
    split_parser.add_argument("--silence-thresh", type=int, default=-40)
    split_parser.add_argument("--keep-silence", type=int, default=100)
    split_parser.set_defaults(handler=_cmd_audio_split)

    # audio separate
    separate_parser = subparsers.add_parser("audio-separate", help="人声伴奏分离")
    separate_parser.add_argument("input", help="输入音频文件路径")
    separate_parser.add_argument(
        "--output-dir-vocals",
        help="分离结果输出目录，默认 <output-dir>/vocals",
    )
    separate_parser.set_defaults(handler=_cmd_audio_separate)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.handler(args)
    except Exception as exc:
        print(f"执行失败: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
