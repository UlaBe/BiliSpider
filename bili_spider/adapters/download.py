"""视频/音频下载适配器（仅封装层使用，不修改原始脚本）。"""

from __future__ import annotations

import json
import re
from pathlib import Path

import requests

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)


def _build_headers(url: str, cookie: str) -> dict[str, str]:
    return {
        "Referer": url,
        "User-Agent": USER_AGENT,
        "Cookie": cookie,
    }


def _extract_page_title(html: str) -> str:
    titles = re.findall('title="(.*?)"', html)
    if not titles:
        raise ValueError("无法从页面解析视频标题。")
    return titles[0]


def _extract_playinfo(html: str) -> dict:
    matches = re.findall(r"window\.__playinfo__=(.*?)</script>", html)
    if not matches:
        raise ValueError("无法从页面解析播放信息，请检查 Cookie 或视频权限。")
    return json.loads(matches[0])


def _pick_best_audio_stream(playinfo: dict) -> str:
    audio_streams = playinfo["data"]["dash"]["audio"]
    audio_streams.sort(key=lambda item: item.get("bandwidth", 0), reverse=True)
    return audio_streams[0]["baseUrl"]


def _safe_filename(title: str) -> str:
    return re.sub(r'[<>:"/\\|?*]', "", title)


def download_audio_only(
    url: str,
    cookie: str,
    output_dir: str | Path = "output",
) -> tuple[str, str]:
    """
    仅下载音频流，跳过视频流。

    返回 (音频文件路径, 视频标题)。
    """
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    headers = _build_headers(url, cookie)
    response = requests.get(url=url, headers=headers, timeout=30)
    response.raise_for_status()

    html = response.text
    title = _extract_page_title(html)
    playinfo = _extract_playinfo(html)
    audio_url = _pick_best_audio_stream(playinfo)

    audio_content = requests.get(url=audio_url, headers=headers, timeout=60).content
    safe_title = _safe_filename(title)
    audio_file = output_path / f"audio_{safe_title}.m4a"
    audio_file.write_bytes(audio_content)

    return str(audio_file), title
