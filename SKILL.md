---
name: xhs-downloader
description: 小红书笔记下载器。支持通过分享链接下载小红书笔记中的图片和视频。自动处理链接解析、媒体提取和格式转换。
---

# 小红书下载器

## 快速开始

当用户提供小红书分享链接时，自动触发此 skill：

```
用户: 帮我下载这个笔记 http://xhslink.com/xxxx
```

## 工作流程

1. **解析链接** - 获取重定向后的真实笔记链接
2. **提取数据** - 从页面 __INITIAL_STATE__ JSON 中解析媒体信息
3. **下载媒体** - 下载视频（最高质量）或所有图片
4. **格式转换** - HEIF/HEVC 图片自动转换为 JPEG

## 输出

- 图片保存为 `笔记标题_序号.jpg`
- 视频保存为 `笔记标题.mp4`
- 默认保存到 `workspace/xiaohongshu/` 目录

## 依赖

```bash
pip install requests pillow pillow-heif
```

## 使用限制

- 需要网络连接访问小红书
- 部分链接可能因登录态限制无法访问
- 仅支持公开笔记
