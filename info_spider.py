import json
import os
import re
import traceback
from datetime import datetime
from pathlib import Path

import requests

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)

DEFAULT_COOKIE = (
    "buvid3=D95A6ACF-1E9D-8044-9D74-D6C6B071943B13811infoc; "
    "b_nut=1721834613; "
    "buvid4=29D48388-3228-D7D3-68E8-64543FF837CD14515-024072415-"
    "3R3LOtzp%2Ba8VBs5Am4AU4A%3D%3D; "
    "_uuid=CD14AFCE-86106-87B9-7616-572A53AE81E596033infoc; "
    "header_theme_version=CLOSE; enable_web_push=DISABLE; "
    "DedeUserID=45804587; DedeUserID__ckMd5=5c1519127f8c79be; "
    "rpdid=|(JJmulRY~Yl0J'u~kk||)J)m; buvid_fp_plain=undefined; "
    "LIVE_BUVID=AUTO2617220863318844; hit-dyn-v2=1; CURRENT_FNVAL=4048; "
    "fingerprint=8e7d37b89a97966195605ca62251fcf8; CURRENT_QUALITY=80; "
    "buvid_fp=8e7d37b89a97966195605ca62251fcf8; home_feed_column=4; "
    "browser_resolution=1366-718; "
    "bili_ticket=eyJhbGciOiJIUzI1NiIsImtpZCI6InMwMyIsInR5cCI6IkpXVCJ9."
    "eyJleHAiOjE3MzA4MTYwMDYsImlhdCI6MTczMDU1Njc0NiwicGx0IjotMX0."
    "uYtOYurSz1YS11XQw65aVcJM1KuMxXIQTnWxPNsTlvo; "
    "bili_ticket_expires=1730815946; "
    "PVID=12; bp_t_offset_45804587=995577623985782784; "
    "SESSDATA=3ffa9ccd%2C1746264617%2C01d76%2Ab2CjBq1wdZjduvKlD2FSqoZ6FUDn"
    "fsnPNevu0gblC5GhsftDGCgnqkBdLDeFpwRRZV6ToSVmtqd0NuVy1Iam5pSkZuVXhBRGZ"
    "vel9kQTNscTVFaERjVG5QMzRCN0ZyY0lWUU9rZGg2ZVk0T0FiWHdCMkRFdWRJdDdmZkRjR"
    "TZvX3I5RGlIRm1JQkF3IIEC; "
    "bili_jct=e1f01a3c0ce964ac48168faa8c12ef70; sid=859psnqi; "
    "b_lsid=EAAE1010A1_192F77C7A68"
)
CSV_HEADERS = [
    "视频标题",
    "封面链接",
    "视频时长",
    "播放量",
    "点赞数",
    "投币数",
    "收藏数",
    "分享数",
    "弹幕数",
    "账号名称",
    "粉丝数",
    "爬取时间",
    "视频链接",
]
INITIAL_STATE_PATTERN = r"window\.__INITIAL_STATE__=(.*?);\(function\(\)"
RELATION_STAT_API = "https://api.bilibili.com/x/relation/stat"
FOLLOWER_COUNT_CACHE = {}


def fetch_author_follower_count(mid, cookie=None):
    """
    通过用户 mid 查询真实粉丝数
    """
    if not mid:
        return 0

    mid = int(mid)
    if mid in FOLLOWER_COUNT_CACHE:
        return FOLLOWER_COUNT_CACHE[mid]

    headers = {
        "Referer": f"https://space.bilibili.com/{mid}",
        "User-Agent": USER_AGENT,
    }
    if cookie:
        headers["Cookie"] = cookie

    try:
        response = requests.get(
            RELATION_STAT_API,
            params={"vmid": mid},
            headers=headers,
            timeout=15,
        )
        response.raise_for_status()
        payload = response.json()
    except (requests.RequestException, ValueError):
        return 0

    if payload.get("code") != 0:
        return 0

    follower_count = int(payload.get("data", {}).get("follower", 0) or 0)
    FOLLOWER_COUNT_CACHE[mid] = follower_count
    return follower_count


def resolve_author_info(owner_data, cookie=None):
    """
    解析作者名称和真实粉丝数
    """
    if not isinstance(owner_data, dict):
        return "未知", 0

    author_name = owner_data.get("name", "未知")
    author_mid = owner_data.get("mid")
    author_fans = owner_data.get("fans")

    if author_fans not in (None, "", 0, "0"):
        return author_name, author_fans

    return author_name, fetch_author_follower_count(author_mid, cookie=cookie)


def get_video_info(url, cookie=None):
    """
    获取B站视频信息
    """
    cookie = cookie or DEFAULT_COOKIE

    headers = {
        "Referer": url,
        "User-Agent": USER_AGENT,
        "Cookie": cookie,
    }

    # 发送请求
    response = requests.get(url=url, headers=headers, timeout=15)
    html = response.text

    # 解析数据: 提取视频标题
    title = None
    title_tags = re.findall(r"<title[^>]*>(.*?)</title>", html)
    if title_tags:
        title = title_tags[0].replace("_哔哩哔哩_bilibili", "").strip()
    if not title:
        title_matches = re.findall('"title":"(.*?)"', html)
        title = title_matches[0].replace("\\", "") if title_matches else "未知标题"
    print(f"视频标题: {title}")

    # 提取高清封面图片 - 多种方式尝试
    cover_url = get_hd_cover(html, url)

    # 提取初始状态数据（包含播放量、点赞等信息）
    initial_state = re.findall(INITIAL_STATE_PATTERN, html)
    video_info = {}

    if initial_state:
        try:
            initial_data = json.loads(initial_state[0])

            # 提取视频统计信息
            if "videoData" in initial_data:
                video_data = initial_data["videoData"]
                # 播放量
                view_count = video_data.get('stat', {}).get('view', 0)
                # 点赞数
                like_count = video_data.get('stat', {}).get('like', 0)
                # 投币数
                coin_count = video_data.get('stat', {}).get('coin', 0)
                # 收藏数
                favorite_count = video_data.get('stat', {}).get('favorite', 0)
                # 分享数
                share_count = video_data.get('stat', {}).get('share', 0)
                # 弹幕数
                danmaku_count = video_data.get('stat', {}).get('danmaku', 0)

                # 作者信息
                author_name, author_fans = resolve_author_info(
                    video_data.get("owner"),
                    cookie=cookie,
                )

                # 视频时长
                duration = video_data.get('duration', 0)  # 单位：秒
                if duration:
                    minutes = duration // 60
                    seconds = duration % 60
                    duration_str = f"{minutes}:{seconds:02d}"
                else:
                    duration_str = "未知"

                video_info = {
                    "视频标题": title,
                    "封面链接": cover_url,
                    "视频时长": duration_str,
                    "播放量": format_number(view_count),
                    "点赞数": format_number(like_count),
                    "投币数": format_number(coin_count),
                    "收藏数": format_number(favorite_count),
                    "分享数": format_number(share_count),
                    "弹幕数": format_number(danmaku_count),
                    "账号名称": author_name,
                    "粉丝数": format_number(author_fans),
                    "爬取时间": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "视频链接": url,
                }
            else:
                print("未找到videoData信息")
                return None

        except json.JSONDecodeError as e:
            print(f"JSON解析错误: {e}")
            return None
    else:
        print("未找到初始状态数据")
        return None

    return video_info


def get_hd_cover(html, url):
    """
    获取高清封面图片
    """
    hd_cover_url = None

    # 方法1: 从videoData中获取原始封面
    initial_state = re.findall(INITIAL_STATE_PATTERN, html)
    if initial_state:
        try:
            initial_data = json.loads(initial_state[0])
            if "videoData" in initial_data:
                # 获取原始封面链接
                original_cover = initial_data["videoData"].get("pic", "")
                if original_cover:
                    # 转换为高清版本
                    hd_cover_url = convert_to_hd_cover(original_cover)
                    print(f"找到原始封面: {original_cover}")
                    print(f"转换后高清封面: {hd_cover_url}")
        except (json.JSONDecodeError, KeyError, TypeError):
            pass

    # 方法2: 从页面meta信息中获取
    if not hd_cover_url:
        meta_cover = re.findall('"og:image" content="(.*?)"', html)
        if meta_cover:
            original_cover = meta_cover[0]
            hd_cover_url = convert_to_hd_cover(original_cover)

    # 方法3: 从其他位置获取
    if not hd_cover_url:
        # 尝试从其他位置获取封面
        patterns = [
            r'"thumbnail":"(.*?)"',
            r'"cover":"(.*?)"',
            r'image":"(.*?)"',
        ]
        for pattern in patterns:
            covers = re.findall(pattern, html)
            if covers:
                original_cover = covers[0].replace('\\u002F', '/')
                hd_cover_url = convert_to_hd_cover(original_cover)
                if hd_cover_url:
                    break

    if not hd_cover_url:
        hd_cover_url = "未找到高清封面"

    return hd_cover_url


def convert_to_hd_cover(cover_url):
    """
    将封面链接转换为高清版本
    B站封面图片有多种分辨率，通过修改URL参数获取高清版本
    """
    if not cover_url or cover_url == "未找到封面":
        return None

    # 确保是完整URL
    if cover_url.startswith("//"):
        cover_url = "https:" + cover_url
    elif cover_url.startswith("/"):
        cover_url = "https:" + cover_url

    # 移除可能的质量参数，获取原始图片
    cover_url = re.sub(r'@.*?\.jpg', '.jpg', cover_url)
    cover_url = re.sub(r'~.*?\.jpg', '.jpg', cover_url)

    # 尝试不同的高清版本
    hd_versions = [
        cover_url,  # 原始版本
        cover_url.replace('/covers/', '/'),  # 移除covers路径
        cover_url.replace('//i0.hdslb.com/', '//i2.hdslb.com/'),  # 更换CDN
        cover_url.replace('//i1.hdslb.com/', '//i2.hdslb.com/'),
        cover_url.replace('//i2.hdslb.com/', '//i0.hdslb.com/'),
    ]

    # 添加@高清参数
    base_url = cover_url.split('?')[0]
    if base_url.endswith(".jpg"):
        hd_versions.extend(
            [
                base_url.replace(".jpg", "@1200w_800h.jpg"),  # 指定宽高
                base_url.replace(".jpg", "@1920w_1080h.jpg"),
                base_url.replace(".jpg", "@1000w.jpg"),  # 指定宽度
                base_url.replace(".jpg", "@2000w.jpg"),
            ]
        )

    # 测试哪个链接可用
    for test_url in hd_versions:
        if test_url.startswith("http") and test_cover_url(test_url):
            print(f"使用高清封面: {test_url}")
            return test_url

    # 如果都不可用，返回原始链接
    return cover_url


def test_cover_url(url):
    """
    测试封面链接是否可用
    """
    try:
        headers = {
            "User-Agent": USER_AGENT,
            "Referer": "https://www.bilibili.com/",
        }
        response = requests.head(url, headers=headers, timeout=5)
        return response.status_code == 200
    except requests.RequestException:
        return False


def format_number(num):
    """
    格式化数字，超过10000的显示为万单位
    """
    if isinstance(num, str):
        return num
    try:
        num = int(num)
        if num >= 100000000:
            return f"{num / 100000000:.1f}亿"
        elif num >= 10000:
            return f"{num / 10000:.1f}万"
        return str(num)
    except (ValueError, TypeError):
        return "0"


def download_cover(cover_url, title, save_dir="covers"):
    """
    下载封面图片
    """
    if cover_url == "未找到封面" or not cover_url.startswith("http"):
        print("无法下载封面：链接无效")
        return None

    try:
        # 创建保存目录
        if not os.path.exists(save_dir):
            os.makedirs(save_dir)

        # 清理文件名中的非法字符
        clean_title = re.sub(r'[<>:"/\\|?*]', '', title)[:100]  # 限制文件名长度
        filename = f"{clean_title}.jpg"
        filepath = os.path.join(save_dir, filename)

        headers = {
            "User-Agent": USER_AGENT,
            "Referer": "https://www.bilibili.com/",
        }

        print("正在下载高清封面...")
        response = requests.get(cover_url, headers=headers, timeout=10)
        if response.status_code == 200:
            with open(filepath, "wb") as f:
                f.write(response.content)
            # 获取文件大小
            file_size = os.path.getsize(filepath) / 1024  # KB
            print(f"封面已下载: {filepath} ({file_size:.1f}KB)")
            return filepath
        else:
            print(f"下载封面失败，状态码: {response.status_code}")
            return None
    except Exception as e:
        print(f"下载封面时出错: {e}")
        return None


def save_video_info(video_info, filename="bilibili_video_info.csv"):
    """
    保存视频信息到CSV文件
    """
    import csv

    path = Path(filename)
    path.parent.mkdir(parents=True, exist_ok=True)
    file_exists = path.is_file()

    with path.open("a", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)

        if not file_exists:
            # 写入表头
            writer.writerow(CSV_HEADERS)

        # 写入数据
        writer.writerow(
            [
                video_info["视频标题"],
                video_info["封面链接"],
                video_info["视频时长"],
                video_info["播放量"],
                video_info["点赞数"],
                video_info["投币数"],
                video_info["收藏数"],
                video_info["分享数"],
                video_info["弹幕数"],
                video_info["账号名称"],
                video_info["粉丝数"],
                video_info["爬取时间"],
                video_info["视频链接"],
            ]
        )

    print(f"信息已保存到 {filename}")


def display_video_info(video_info):
    """
    显示视频信息
    """
    print("\n" + "=" * 60)
    print("B站视频信息")
    print("=" * 60)
    for key, value in video_info.items():
        print(f"{key}: {value}")
    print("=" * 60)


if __name__ == "__main__":
    url = input("请输入B站视频链接：\n").strip()

    if not url:
        print("链接不能为空！")
        exit()

    # 清理URL
    url = url.split('?')[0]

    try:
        video_info = get_video_info(url)
        if video_info:
            display_video_info(video_info)

            # 询问是否保存到文件
            save_choice = input("\n是否保存到CSV文件？(y/n): ").strip().lower()
            if save_choice == "y":
                save_video_info(video_info)
                print("信息已保存！")

            # 询问是否下载封面
            cover_choice = input("\n是否下载高清封面图片？(y/n): ").strip().lower()
            if cover_choice == "y":
                cover_path = download_cover(
                    video_info["封面链接"],
                    video_info["视频标题"],
                )
                if cover_path:
                    print(f"高清封面图片已保存到: {cover_path}")
        else:
            print("未能获取到视频信息，请检查链接或Cookie是否有效")
    except Exception as e:
        print(f"获取视频信息时出错: {e}")
        traceback.print_exc()