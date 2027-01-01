# jkawamoto/mcp-youtube-transcript（GitHub 仓库档案）

- **链接**: https://github.com/jkawamoto/mcp-youtube-transcript
- **形态**: MCP Server（Python，uvx/Docker 部署，stdio）
- **许可**: MIT；⭐ 502
- **最后更新**: 2026-11-25

## 主要思考

1. **为 AI agent 专门设计**：核心卖点是"专为 AI agents 设计，自动分页处理长视频"——把"转录稿太长会撑爆上下文"当成一等公民问题来解决。
2. **智能分块+分页**：超过 50,000 字符自动切块，返回 `next_cursor` 让 agent 自己翻页拿剩余部分；`--response-limit -1` 可关掉分页一次拿全量。**这是处理长转录稿的通用模式**。
3. **抗 IP 封禁**：内置住宅代理支持（Webshare、ScrapingAnt）+ 标准 HTTP/HTTPS 代理。文档明确指出"YouTube 会激进封锁来自云厂商/数据中心 IP 的自动化转录请求"。
4. **四个工具**：`get_transcript`（纯文本）、`get_timed_transcript`（带开始时间+时长的分段）、`get_available_languages`（列所有可用语言，含自动生成）、`get_video_info`（标题/频道等元数据）。

## 总结

**一句话**：502 星的"抗封禁+可分页"YouTube 转录稿 MCP，把长上下文问题工程化了。
**对我们的启发**：①**长转录稿分块**思想——我们的 search_subs 输出同样要控制条数/字数上限（--top N）；②代理参数透传（HTTPS_PROXY env 自动生效，yt-dlp 原生支持）；③时间戳分段工具与纯文本工具分离。**空白**：仅 YouTube、无缓存索引、无关键词定位、无跳转链接。
