#!/usr/bin/env python3
# -*- coding: utf-8 -*-
'''
Author: 32906
Date: 2025/9/21 11:35
LastEditTime: 2025/9/21 11:35
LastEditors: 32906
Description:cookie获取高分辨率视频
'''
import requests
import re
import json
from utils import combine_video_audio

# 替换为你的实际cookie
cookie = ("buvid3=2B7E91EF-F2B0-0DC9-547D-D119EE3B974695201infoc; b_nut=1762935195; "
          "_uuid=76D6895B-51033-34C7-BDDE-B10421C33C51B01004infoc; buvid_fp=f0cd270a0de7268f95a0c659296152c5; "
          "buvid4=79B45D91-A7F3-E7CE-125B-87CDF22555FF97956-025111216-CkUi/9ljR2k8Op4Wc3y/RQ%3D%3D; "
          "theme-tip-show=SHOWED; theme-avatar-tip-show=SHOWED; theme-switch-show=SHOWED; "
          "DedeUserID=3546568663763846; DedeUserID__ckMd5=15fae3d7a0c313ee; rpdid=|(J~|)|JlY|J0J'u~YkmJll|); PVID=1; "
          "timeMachine=0; CURRENT_QUALITY=80; bp_t_offset_3546568663763846=1135119749928189952; home_feed_column=5; "
          "bili_ticket=eyJhbGciOiJIUzI1NiIsImtpZCI6InMwMyIsInR5cCI6IkpXVCJ9"
          ".eyJleHAiOjE3NjM0NzY4MTcsImlhdCI6MTc2MzIxNzU1NywicGx0IjotMX0.FLJvRMB9x1ygKHqN2lA8TdiKpPURG0ycIr34mZa7L2s; "
          "bili_ticket_expires=1763476757; browser_resolution=1707-898; "
          "SESSDATA=d3ab7057%2C1778776051%2C862a1%2Ab1CjCICiOhyw50xUntMkPNp-gj_NiJWfC7hamVHtakgc54oVBGXLfU"
          "-lvnCiVKwvO5aocSVlRUYWZTb0VPX3p5QUZ0YmZYMnRNblhraUsyalFUNHF1RUhyLUJRWFJORFg0eHZJU05MQmJQRTJybmNrcXRyejRvZW5uSnkteDhnb3oxQjBybGJoS0JBIIEC; bili_jct=dee4f4d86be4dcb1dfc4d0c69ebefbb5; b_lsid=A813101D7_19A8C90C83B; sid=5kv9iij6; CURRENT_FNVAL=4048")

def get_video_audio(url, cookie):
    headers = {
        "Referer": url,
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Cookie": cookie
    }

    response = requests.get(url=url, headers=headers)
    html = response.text
    title = re.findall('title="(.*?)"', html)[0]

    # 提取视频信息
    info = re.findall('window.__playinfo__=(.*?)</script>', html)[0]
    json_data = json.loads(info)

    # 选择最高分辨率的视频流
    video_streams = json_data['data']['dash']['video']
    print(video_streams)
    # 按带宽（质量）排序，选择最高的
    video_streams.sort(key=lambda x: x.get('bandwidth', 0), reverse=True)

    # 选择第一个（最高质量）的视频流
    video_url = video_streams[0]['baseUrl']
    print(f"选择视频流: {video_streams[0]['id']}p, 带宽: {video_streams[0]['bandwidth']}")

    # 音频选择最高质量的
    audio_streams = json_data['data']['dash']['audio']
    audio_streams.sort(key=lambda x: x.get('bandwidth', 0), reverse=True)
    audio_url = audio_streams[0]['baseUrl']

    # 下载视频和音频
    video_content = requests.get(url=video_url, headers=headers).content
    audio_content = requests.get(url=audio_url, headers=headers).content

    # 清理文件名中的非法字符
    safe_title = re.sub(r'[<>:"/\\|?*]', '', title)

    with open(f'video_{safe_title}.mp4', mode='wb') as v:
        v.write(video_content)
    with open(f'audio_{safe_title}.mp3', mode='wb') as a:
        a.write(audio_content)

    return [f'video_{safe_title}.mp4', f'audio_{safe_title}.mp3']


if __name__ == '__main__':
    cookie = input("cookie?for 1080p video")
    url = input("请输入B站视频链接：\n")
    url = url.split('?')[0]
    title = get_video_audio(url, cookie)
    combine_video_audio(title)