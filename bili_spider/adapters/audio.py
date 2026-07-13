"""音频处理适配器（逻辑与 space_audio.py 保持一致，避免导入其顶层执行代码）。"""

from __future__ import annotations

import os
from pathlib import Path


def split_audio_by_silence(
    input_path: str,
    output_dir: str,
    *,
    min_silence_len: int = 200,
    silence_thresh: int = -40,
    keep_silence: int = 100,
) -> int:
    """按静音切片。"""
    from pydub import AudioSegment
    from pydub.silence import split_on_silence

    os.makedirs(output_dir, exist_ok=True)

    audio = AudioSegment.from_file(input_path)
    chunks = split_on_silence(
        audio,
        min_silence_len=min_silence_len,
        silence_thresh=silence_thresh,
        keep_silence=keep_silence,
    )

    exported = 0
    for index, chunk in enumerate(chunks):
        if len(chunk) < 500:
            continue

        chunk_name = f"chunk_{index:03d}.mp3"
        chunk_path = os.path.join(output_dir, chunk_name)
        chunk.export(chunk_path, format="mp3")
        print(f"导出: {chunk_name} ({len(chunk) / 1000:.1f}s)")
        exported += 1

    return exported


def separate_vocals_spleeter(input_path: str, output_dir: str) -> None:
    """使用 Spleeter 分离人声与伴奏。"""
    from spleeter.separator import Separator

    Path(output_dir).mkdir(parents=True, exist_ok=True)
    separator = Separator("spleeter:2stems")
    separator.separate_to_file(input_path, output_dir)
    print(f"分离完成！文件保存在: {output_dir}")
