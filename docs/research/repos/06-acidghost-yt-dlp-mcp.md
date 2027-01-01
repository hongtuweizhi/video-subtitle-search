# acidghost/yt-dlp-mcp（GitHub 仓库档案）

- **链接**: https://github.com/acidghost/yt-dlp-mcp
- **形态**: HTTP MCP Server（Go，默认 http://localhost:3000/mcp）
- **许可**: Unlicense（公有领域）；⭐ 0（新仓库）
- **供应链**: 运行镜像基于 digest 固定的 `yt-dlp-oci`（内置 yt-dlp + Deno），发布带 SBOM + cosign 签名

## 主要思考

1. **与我们的技术路线完全同源**：一句话定义——"A tiny HTTP MCP server for YouTube search and subtitle extraction using the `yt-dlp` CLI"。用 `ytsearchN:query` 搜视频、`--write-auto-subs` 拉自动字幕，证明**"yt-dlp 只拉字幕不下载视频"这条路完全可行**。
2. **两个工具**：`search_videos`（返回 title/URL/id/duration/uploader/上传日期的结构化结果）+ `download_subtitles`（返回规范化纯文本，或 `timestamped_text` 格式即 `[HH:MM:SS] text` 行——用于摘要、章节提取、带时间戳目录）。
3. **明确只拉自动字幕**：`--write-auto-subs`，不请求手动字幕。
4. **并发与超时控制**：`YT_DLP_MCP_MAX_CONCURRENCY=2`（默认）、超时默认 60s 最大 5 分钟——避免并发拉爆。
5. **无鉴权 HTTP 服务**：README 自己提醒"deploy only behind your trusted boundary"——常驻服务形态的安全负担。

## 总结

**一句话**：和我们同源的极简实现（yt-dlp 搜索+自动字幕），但只有 YouTube、单视频、无缓存无检索——**恰好是"原始素材"而不是"搜索增强"**。
**对我们的启发**：①路线验证：`--write-auto-subs` 秒拉自动字幕成立；②`[HH:MM:SS] text` 的紧凑时间戳文本格式可借鉴；③并发上限/超时参数设计。**空白**：无 B 站、无本地缓存复用（每次现拉）、无关键词命中定位、无跳转链接。
