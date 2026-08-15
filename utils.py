# 这是一个b站爬虫，分辨率较低，可分离音频
# 导入数据请求模块
import requests
# 导入正则表达式模块
import re
# 导入json模块
import json
import os
import shutil
import subprocess
# TODO 记得更改你要的url和你自己的cookie

# url = 'https://www.bilibili.com/video/BV1pqwFevEQ4/?spm_id_from=333.1007.tianma.2-1-4.click&vd_source=7a2f28e4c4e2323cd101244406ef339b'
url = ""
url = url.split('?')[0]

def get_cookie():
    url = "https://www.bilibili.com/video/BV1Av7DzVEdj/?spm_id_from=333.1387.upload.video_card.click&vd_source=7a2f28e4c4e2323cd101244406ef339b"
    response = requests.get(url)
    cookiejar = response.cookies
    print(response.status_code)
    cookie = requests.utils.dict_from_cookiejar(cookiejar)
    return cookie

def get_video_audio(url):

    cookie = "buvid3=D95A6ACF-1E9D-8044-9D74-D6C6B071943B13811infoc; b_nut=1721834613; buvid4=29D48388-3228-D7D3-68E8-64543FF837CD14515-024072415-3R3LOtzp%2Ba8VBs5Am4AU4A%3D%3D; _uuid=CD14AFCE-86106-87B9-7616-572A53AE81E596033infoc; header_theme_version=CLOSE; enable_web_push=DISABLE; DedeUserID=45804587; DedeUserID__ckMd5=5c1519127f8c79be; rpdid=|(JJmulRY~Yl0J'u~kk||)J)m; buvid_fp_plain=undefined; LIVE_BUVID=AUTO2617220863318844; hit-dyn-v2=1; CURRENT_FNVAL=4048; fingerprint=8e7d37b89a97966195605ca62251fcf8; CURRENT_QUALITY=80; buvid_fp=8e7d37b89a97966195605ca62251fcf8; home_feed_column=4; browser_resolution=1366-718; bili_ticket=eyJhbGciOiJIUzI1NiIsImtpZCI6InMwMyIsInR5cCI6IkpXVCJ9.eyJleHAiOjE3MzA4MTYwMDYsImlhdCI6MTczMDU1Njc0NiwicGx0IjotMX0.uYtOYurSz1YS11XQw65aVcJM1KuMxXIQTnWxPNsTlvo; bili_ticket_expires=1730815946; PVID=12; bp_t_offset_45804587=995577623985782784; SESSDATA=3ffa9ccd%2C1746264617%2C01d76%2Ab2CjBq1wdZjduvKlD2FSqoZ6FUDnfsnPNevu0gblC5GhsftDGCgnqkBdLDeFpwRRZV6ToSVmtqd0NuVy1Iam5pSkZuVXhBRGZvel9kQTNscTVFaERjVG5QMzRCN0ZyY0lWUU9rZGg2ZVk0T0FiWHdCMkRFdWRJdDdmZkRjRTZvX3I5RGlIRm1JQkF3IIEC; bili_jct=e1f01a3c0ce964ac48168faa8c12ef70; sid=859psnqi; b_lsid=EAAE1010A1_192F77C7A68"
    headers = {
            # Referer 防盗链 告诉服务器你请求链接是从哪里跳转过来的
            # "Referer": "https://www.bilibili.com/video/BV1454y187Er/",
            "Referer": url,
            # User-Agent 用户代理, 表示浏览器/设备基本身份信息
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
            "Cookie": cookie
    }
    # 发送请求
    response = requests.get(url=url, headers=headers)
    html = response.text
    print(html)
    # 解析数据: 提取视频标题
    title = re.findall('title="(.*?)"', html)[0]
    print(title)
    # 提取视频信息
    info = re.findall('window.__playinfo__=(.*?)</script>', html)[0]
    # info -> json字符串转成json字典
    json_data = json.loads(info)
    # 提取视频链接
    video_url = json_data['data']['dash']['video'][0]['baseUrl']
    print(video_url)
    # 提取音频链接
    audio_url = json_data['data']['dash']['audio'][0]['baseUrl']
    print(audio_url)
    # 获取视频内容
    video_content = requests.get(url=video_url, headers=headers).content
    # 获取音频内容
    audio_content = requests.get(url=audio_url, headers=headers).content
    # 保存数据
    with open('video' + title + '.mp4', mode='wb') as v:
        v.write(video_content)
    with open('video' + title + '.mp3', mode='wb') as a:
        a.write(audio_content)

    title_list = ['video' + title + '.mp4', 'video' + title + '.mp3']
    return title_list

def _ffmpeg_binary() -> str:
    """优先使用系统 ffmpeg，否则回退到 imageio_ffmpeg 自带的静态二进制。"""
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        return ffmpeg
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


def combine_video_audio(title_list):
    video_path = os.path.join(os.getcwd(), title_list[0])
    audio_path = os.path.join(os.getcwd(), title_list[1])

    folder_title = title_list[0].split(".")[0][5:]
    save_dir = rf"./output/{folder_title}"
    os.makedirs(save_dir, exist_ok=True)

    # 保存合并后的文件（ffmpeg 流复制，速度快且无需重编码，也无需 moviepy）
    final_output_path = os.path.join(save_dir, title_list[0][5:])
    cmd = [
        _ffmpeg_binary(),
        "-y",
        "-i", video_path,
        "-i", audio_path,
        "-c:v", "copy",
        "-c:a", "copy",
        "-shortest",
        final_output_path,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg 合并失败: {result.stderr[-500:]}")

    mp4_direction_path = os.path.join(save_dir, title_list[0])
    mp3_direction_path = os.path.join(save_dir, title_list[1])
    os.rename(video_path, mp4_direction_path)
    os.rename(audio_path, mp3_direction_path)

    print("视频和音频已成功合并并保存！")

if __name__ == '__main__':
    # url = input("请输入B站视频链接：\n")
    # title = get_video_audio(url)
    # combine_video_audio(title)
    # cookie = get_cookie()
    # print(cookie)
    list = ["video_【7月】『尼古喵喵』01【中文字幕】.mp4", "audio_【7月】『尼古喵喵』01【中文字幕】.mp3"]
    combine_video_audio(list)