# BiliSpider

哔哩哔哩数据采集工具集，支持收藏夹爬取、视频元信息抓取、高清视频下载与音频处理。

项目包含两套使用方式：

- **统一封装层**（推荐）：`bili_spider` 包 + `main.py`，提供一致的 API 与命令行接口
- **原始脚本**：各功能模块可独立运行，适合单独调试

## 功能概览

| 功能 | 说明 |
|------|------|
| 收藏夹列表 | 列出当前账号创建的全部收藏夹 |
| 收藏夹 URL 爬取 | 分页获取收藏夹内所有视频链接 |
| 视频信息抓取 | 标题、封面、播放量、点赞、作者粉丝数等 |
| 高清视频下载 | 解析 DASH 流，下载最高清晰度音视频并合并 |
| 音频切分 | 按静音区间切分音频片段 |
| 人声分离 | 使用 Spleeter 分离人声与伴奏 |

## 项目结构

```
BiliSpider/
├── main.py                    # 统一命令行入口
├── bili_spider/               # 封装层（不修改原始脚本）
│   ├── client.py              # BiliSpiderClient 核心客户端
│   ├── cli.py                 # 子命令 CLI
│   ├── config.py              # SpiderConfig 配置
│   ├── types.py               # 类型化返回对象
│   └── adapters/audio.py      # 音频处理适配器
├── aa.py                      # 收藏夹爬取（原始脚本）
├── info_spider.py             # 视频信息抓取（原始脚本）
├── hight_resolution_spider.py # 高分辨率下载（原始脚本）
├── utils.py                   # 标准清晰度下载与合并（原始脚本）
├── space_audio.py             # 音频处理（原始脚本）
├── reference.md               # Cookie 参考配置
├── output/                    # 默认输出目录
└── tests/                     # 单元测试
```

## 环境要求

- Python 3.11+
- 依赖包（按功能按需安装）：

```bash
pip install requests pydub moviepy spleeter
```

| 依赖 | 用途 |
|------|------|
| `requests` | 网络请求（收藏夹、视频信息、下载） |
| `moviepy` | 音视频合并 |
| `pydub` | 音频静音切分 |
| `spleeter` | 人声伴奏分离 |

> 封装层对下载相关模块采用懒加载，未安装 `moviepy` 时仍可使用收藏夹与视频信息功能。

## Cookie 配置

大部分接口需要登录态 Cookie，按以下优先级自动解析：

1. 代码 / 命令行传入的 `--cookie` 参数
2. 环境变量 `BILIBILI_COOKIE`
3. `reference.md` 中的 Cookie 代码块

在 `reference.md` 中按如下格式填写：

```markdown
我的cookie
```
SESSDATA=xxx; DedeUserID=xxx; bili_jct=xxx
```
```

## 快速开始

### 命令行

```bash
# 查看帮助
python main.py --help

# 列出收藏夹
python main.py folders

# 获取收藏夹内视频 URL
python main.py fav-urls 3993308146 --output output/urls.txt

# 爬取收藏夹并导出 CSV
python main.py fav-crawl 3993308146 --csv output/videos.csv

# 获取单个视频信息
python main.py info "https://www.bilibili.com/video/BV1xxx" --json

# 获取视频信息并保存 CSV、下载封面
python main.py info "https://www.bilibili.com/video/BV1xxx" --csv output/info.csv --cover

# 下载高清视频（自动合并）
python main.py download "https://www.bilibili.com/video/BV1xxx" --quality high

# 仅下载音频（不下载视频，更省流量）
python main.py download-audio "https://www.bilibili.com/video/BV1xxx"

# 按静音切分音频
python main.py audio-split audio.mp3 --output-dir-chunks output/chunks

# 人声伴奏分离
python main.py audio-separate song.mp3 --output-dir-vocals output/vocals
```

全局参数：

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--cookie` | 哔哩哔哩 Cookie | 自动解析 |
| `--output-dir` | 默认输出目录 | `output` |
| `--sleep` | 请求间隔（秒） | `0` |
| `--page-size` | 收藏夹分页大小（1-20） | `20` |

### 编程接口

```python
from bili_spider import BiliSpiderClient, SpiderConfig

# 初始化客户端
client = BiliSpiderClient(cookie="SESSDATA=...")

# 或使用配置对象
config = SpiderConfig(
    cookie="SESSDATA=...",
    output_dir="output",
    sleep_seconds=0.5,
)
client = BiliSpiderClient(config)

# --- 收藏夹 ---
folders = client.list_folders()
for folder in folders:
    print(folder.title, folder.media_id, folder.media_count)

urls = client.fetch_favorite_urls(3993308146)
client.save_urls(urls, "output/urls.txt")

# 一站式爬取（按需导出）
result = client.crawl_favorite(
    3993308146,
    txt_path="output/urls.txt",   # 可选
    csv_path="output/videos.csv", # 可选
)
print(result.folder_title, len(result.urls))

# --- 视频信息 ---
info = client.get_video_info("https://www.bilibili.com/video/BV1xxx")
if info:
    print(info.title, info.view_count, info.author_name)
    client.save_video_info(info, "output/info.csv")
    client.download_cover(info.cover_url, info.title)

# --- 视频下载（需 moviepy）---
download = client.download_video(
    "https://www.bilibili.com/video/BV1xxx",
    quality="high",   # high | standard
    merge=True,
)
print(download.video_path, download.merged_path)

# --- 仅下载音频（不需要 moviepy）---
audio = client.download_audio("https://www.bilibili.com/video/BV1xxx")
print(audio.title, audio.audio_path)

# --- 音频处理（需 pydub / spleeter）---
client.split_audio_by_silence("audio.mp3", "output/chunks")
client.separate_vocals("song.mp3", "output/vocals")
```

### 返回类型

封装层提供类型化返回对象，便于后续处理：

| 类型 | 字段 |
|------|------|
| `FavoriteFolder` | `media_id`, `title`, `media_count` |
| `VideoInfo` | `title`, `cover_url`, `duration`, `view_count`, ... |
| `CrawlResult` | `media_id`, `folder_title`, `urls`, `txt_path`, `csv_export` |
| `ExportResult` | `success_count`, `failure_count`, `output_path` |
| `DownloadResult` | `video_path`, `audio_path`, `merged_path`, `quality` |
| `AudioDownloadResult` | `audio_path`, `title` |

## 原始脚本（独立使用）

各原始脚本仍可单独运行，互不依赖封装层：

```bash
# 收藏夹爬取
python aa.py 3993308146 --list-folders --csv output/videos.csv

# 视频信息（交互式）
python info_spider.py

# 高分辨率下载（交互式）
python hight_resolution_spider.py
```

## 输出说明

| 输出 | 格式 | 内容 |
|------|------|------|
| `fav_<media_id>.txt` | 纯文本 | 每行一个视频 URL |
| `fav_<media_id>.csv` | CSV（UTF-8 BOM） | 视频标题、播放量、点赞、粉丝数等 |
| `output/<标题>/` | 目录 | 合并后的 MP4 及分离的音视频文件 |
| `output/covers/` | 图片 | 高清封面 JPG |
| `output/silence_chunks/` | 音频 | 静音切分后的 MP3 片段 |
| `output/audio/` | 音频 | 仅下载音频时保存的 M4A 文件 |
| `output/vocals/` | 音频 | 人声 / 伴奏分离结果 |

### 仅下载音频的几种方式

| 方式 | 是否下载视频 | 说明 |
|------|-------------|------|
| `download-audio`（推荐） | 否 | 只拉取音频流，省流量、无需 moviepy |
| `download --no-merge` | 是 | 仍会下载视频流，只是不合并；音频在 `audio_*.mp3` |
| 原始脚本 `hight_resolution_spider.py` | 是 | 交互式，同样会下载视频和音频 |

## 测试

```bash
python -m pytest tests/ -q
```

## 注意事项

- Cookie 会过期，接口返回「账号未登录」时请重新获取并更新
- 请合理控制请求频率（`--sleep` / `SpiderConfig.sleep_seconds`），避免触发风控
- 视频下载功能仅供学习研究，请遵守哔哩哔哩服务条款与版权规定
- `space_audio.py` 原始脚本在导入时会执行顶层代码，封装层通过 `adapters/audio.py` 规避此问题

## License

本项目仅供学习交流使用。
