#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
小红书笔记下载器
支持下载笔记中的图片和视频
"""

import sys
import os
import re
import json
import requests
import pillow_heif
from PIL import Image
from urllib.parse import urlparse

# 注册 HEIF opener
pillow_heif.register_heif_opener()

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
    'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
    'Referer': 'https://www.xiaohongshu.com/',
}

OUTPUT_DIR = "/root/.openclaw/workspace/xiaohongshu"


def get_real_url(url):
    """获取重定向后的真实URL"""
    try:
        resp = requests.get(url, headers=HEADERS, allow_redirects=True, timeout=10)
        final_url = resp.url

        if 'xhslink.com' in final_url:
            match = re.search(r'href=["\']?(https?://www\.xiaohongshu\.com/[^"\'>\s]+)', resp.text)
            if match:
                final_url = match.group(1)
            else:
                match = re.search(r'location\.href\s*=\s*["\']([^"\']+)', resp.text)
                if match:
                    final_url = match.group(1)
        return final_url
    except Exception as e:
        print(f"解析链接失败: {e}")
        return None


def get_original_image_url(url):
    """处理图片URL，转换为可下载的格式"""
    if not url:
        return url
    url = url.replace('\\u002F', '/')
    if url.startswith('//'):
        url = 'https:' + url
    elif url.startswith('http://'):
        url = url.replace('http://', 'https://')
    if '!' in url:
        url = url.split('!')[0]
    match = re.search(r'/(notes_pre_post|spectrum|priv_watermark)/([a-zA-Z0-9!]+)', url)
    if match:
        path_type = match.group(1)
        file_id = match.group(2)
        return f"https://sns-img-bd.xhscdn.com/{path_type}/{file_id}"
    return url


def download_images(images, title, save_dir):
    """下载图片列表"""
    os.makedirs(save_dir, exist_ok=True)

    download_headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8',
        'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        'Referer': 'https://www.xiaohongshu.com/',
        'Origin': 'https://www.xiaohongshu.com',
    }

    for i, img_url in enumerate(images):
        ext = '.jpg'
        if '.png' in img_url.lower() or img_url.endswith('.png'):
            ext = '.png'
        file_path = os.path.join(save_dir, f"{title}_{i+1}{ext}")

        try:
            resp = requests.get(img_url, headers=download_headers, timeout=30)
            resp.raise_for_status()
            with open(file_path, 'wb') as f:
                f.write(resp.content)

            # 如果是 HEIF/HEVC 格式，转换为 JPEG
            if img_url.endswith('.png') or resp.headers.get('content-type', '').startswith('image/heic'):
                try:
                    img = Image.open(file_path)
                    img = img.convert('RGB')
                    new_path = file_path.replace(ext, '.jpg')
                    img.save(new_path, 'JPEG', quality=95)
                    os.remove(file_path)
                    file_path = new_path
                except Exception:
                    pass

            print(f"  ✅ {file_path}")
            return file_path
        except Exception as e:
            print(f"  ❌ 下载失败: {e}")
            return None


def download_video(url, title, save_dir):
    """下载视频"""
    os.makedirs(save_dir, exist_ok=True)
    url = url.replace('\\u002F', '/')
    file_path = os.path.join(save_dir, f"{title}.mp4")

    try:
        resp = requests.get(url, headers=HEADERS, stream=True, timeout=120)
        resp.raise_for_status()

        total_size = int(resp.headers.get('content-length', 0))
        downloaded = 0

        with open(file_path, 'wb') as f:
            for chunk in resp.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
                    downloaded += len(chunk)
                    if total_size > 0:
                        percent = int(downloaded / total_size * 100)
                        print(f"\r  下载中: {percent}%", end='')

        print(f"\n  ✅ {file_path}")
        return file_path
    except Exception as e:
        print(f"\n  ❌ 下载失败: {e}")
        return None


def extract_media(url):
    """从页面提取媒体信息"""
    # 获取真实URL
    real_url = get_real_url(url)
    if not real_url:
        return None

    print(f"  真实链接: {real_url[:60]}...")

    # 获取页面内容
    page = requests.get(real_url, headers=HEADERS, timeout=15).text

    # 解析JSON
    pattern = r'window\.__INITIAL_STATE__\s*=\s*({.+?})\s*</script>'
    match = re.search(pattern, page, re.DOTALL)
    if not match:
        pattern = r'window\.__INITIAL_STATE__\s*=\s*({.+?});\s*\(function'
        match = re.search(pattern, page, re.DOTALL)

    if not match:
        print("  ❌ 无法解析页面")
        return None

    try:
        json_str = match.group(1).replace('undefined', 'null')
        data = json.loads(json_str)

        # 获取笔记数据
        note_data = None
        if 'note' in data and 'noteDetailMap' in data['note']:
            for note_id, note_info in data['note']['noteDetailMap'].items():
                note_data = note_info.get('note')
                break

        if not note_data:
            print("  ❌ 无法获取笔记数据")
            return None

        title = note_data.get('title', '') or note_data.get('desc', '')[:50]
        title = re.sub(r'[\\/:*?"<>|]', '_', title)
        print(f"  标题: {title}")

        result = {'title': title, 'images': [], 'video': None}

        # 视频
        video_info = note_data.get('video')
        if video_info:
            stream = video_info.get('media', {}).get('stream', {})
            h264 = stream.get('h264', [])
            if h264:
                result['video'] = h264[0].get('masterUrl', '').replace('\\u002F', '/')

        # 图片
        image_list = note_data.get('imageList', [])
        for img in enumerate(image_list):
            url_default = img[1].get('urlDefault', '') if isinstance(img[1], dict) else ''
            original_url = get_original_image_url(url_default)
            if original_url:
                result['images'].append(original_url)

        return result

    except Exception as e:
        print(f"  ❌ 解析失败: {e}")
        return None


def main():
    if len(sys.argv) < 2:
        print("用法: python download.py <小红书链接>")
        print("示例: python download.py http://xhslink.com/xxxx")
        sys.exit(1)

    url = sys.argv[1]
    print("=" * 50)
    print("小红书下载器")
    print("=" * 50)

    # 提取媒体
    print("\n正在解析...")
    media = extract_media(url)
    if not media:
        sys.exit(1)

    # 下载
    save_dir = OUTPUT_DIR
    downloaded_files = []

    if media.get('video'):
        print(f"\n下载视频...")
        path = download_video(media['video'], media['title'], save_dir)
        if path:
            downloaded_files.append(path)

    if media['images']:
        print(f"\n下载 {len(media['images'])} 张图片...")
        for img_url in media['images']:
            path = download_images([img_url], media['title'], save_dir)
            if path:
                downloaded_files.append(path)

    if downloaded_files:
        print(f"\n✅ 完成! 共下载 {len(downloaded_files)} 个文件")
        print(f"保存目录: {save_dir}")
    else:
        print("\n❌ 未找到可下载的媒体")


if __name__ == '__main__':
    main()
