# kimtaeyoon83/mcp-server-youtube-transcript（GitHub 仓库档案）

- **链接**: https://github.com/kimtaeyoon83/mcp-server-youtube-transcript
- **形态**: MCP Server（TypeScript/Node，npx 一键跑，Claude Desktop/Cursor 等）
- **许可**: MIT；⭐ 610（同类最高星）
- **最后更新**: 2026-11-24

## 主要思考

1. **极简单工具**：核心就一个 `get_transcript` 工具（url + lang + include_timestamps + strip_ads）。610 颗星证明"拉转录稿"是 MCP 生态最刚需的能力之一。
2. **广告/赞助过滤**（`strip_ads`，默认开）：**基于章节标记（chapter markers）识别赞助、广告、推广段落并从转录稿中剔除**——纯文本层面就能做的"去水化"，很聪明的启发式。
3. **语言自动回退**：请求的 `lang` 不存在时自动回退到可用语言。
4. **可选视觉分析**：`analyze_video` 工具接 TwelveLabs Pegasus 视频理解模型，覆盖"少台词视频"（演示、游戏、音乐视频）——但它要**直链 mp4/mov/webm**，YouTube 页面 URL 不行（返回的是 HTML 不是视频流）。需要 `TWELVELABS_API_KEY`。
5. **零外部依赖**：转录获取不依赖第三方库。

## 总结

**一句话**：同类最高星的"单工具拉 YouTube 转录稿"MCP，赢在极简与广告过滤启发式。
**对我们的启发**：①`strip_ads` 按章节过滤赞助段——我们的字幕缓存也可以按章节标记标注"广告段"；②`include_timestamps` 可选参数设计；③语言回退策略。**空白**：仅 YouTube 单视频、无缓存、无跨视频检索、无时间戳跳转链接。
