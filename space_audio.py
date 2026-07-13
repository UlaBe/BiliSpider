#!/usr/bin/env python3
# -*- coding: utf-8 -*-
'''
Author: 32906
Date: 2025/9/29 23:34
LastEditTime: 2025/9/29 23:34
LastEditors: 32906
Description: 
'''
from pydub import AudioSegment
from pydub.silence import split_on_silence
import os


def split_audio_by_silence(input_path, output_dir,
                           min_silence_len=200, silence_thresh=-40,
                           keep_silence=100):
    """
    按静音切片
    min_silence_len: 最小静音时长(ms)
    silence_thresh: 静音阈值(dB)
    keep_silence: 每段前后保留的静音(ms)
    """
    os.makedirs(output_dir, exist_ok=True)

    audio = AudioSegment.from_file(input_path)
    chunks = split_on_silence(
        audio,
        min_silence_len=min_silence_len,
        silence_thresh=silence_thresh,
        keep_silence=keep_silence
    )

    for i, chunk in enumerate(chunks):
        # 过滤太短的片段（小于1秒）
        if len(chunk) < 500:
            continue

        chunk_name = f"chunk_{i:03d}.mp3"
        chunk_path = os.path.join(output_dir, chunk_name)
        chunk.export(chunk_path, format="mp3")
        print(f"导出: {chunk_name} ({len(chunk) / 1000:.1f}s)")

    return len(chunks)




def separate_vocals_spleeter(input_path, output_dir):
    """
    使用spleeter分离人声和伴奏
    """
    # 初始化分离器（2轨：人声/伴奏）
    separator = Separator('spleeter:2stems')

    # 分离音频
    separator.separate_to_file(input_path, output_dir)

    # 分离后的文件会在 output_dir/input_filename/ 中：
    # - vocals.wav (人声)
    # - accompaniment.wav (伴奏)

    print(f"分离完成！文件保存在: {output_dir}")


# 使用
separate_vocals_spleeter("song.mp3", "./output")
# 使用
split_audio_by_silence("audio_【绝区零】游戏审美有多重要？——丽娜XP大赏析.mp3", "silence_chunks")