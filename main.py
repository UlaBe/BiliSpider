#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
BiliSpider 统一入口脚本。

命令行用法::

    python main.py folders
    python main.py fav-urls 3993308146 --output output/urls.txt
    python main.py fav-crawl 3993308146 --csv output/videos.csv
    python main.py info "https://www.bilibili.com/video/BV1xxx" --json
    python main.py download "https://www.bilibili.com/video/BV1xxx" --quality high

编程接口用法::

    from bili_spider import BiliSpiderClient

    client = BiliSpiderClient(cookie="SESSDATA=...")
    folders = client.list_folders()
    info = client.get_video_info("https://www.bilibili.com/video/BV1xxx")
"""

from bili_spider.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
