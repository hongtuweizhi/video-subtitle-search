# 视频字幕搜索增强 · 调研档案总索引

调研时间：2026-11-27 · 每个项目一份档案（链接 + 主要思考 + 总结）。仅保留链接与原创分析结论，不含原文翻译或摘录；原始资料请访问各项目链接。

## GitHub 仓库（11 个）

| # | 项目 | 形态 | 档案 |
|---|------|------|------|
| 01 | [tubeagentkit/youtube-transcript-skills](https://github.com/tubeagentkit/youtube-transcript-skills) | Agent Skill（付费 SaaS API） | [repos/01](repos/01-tubeagentkit-youtube-transcript-skills.md) |
| 02 | [wjgoarxiv/youtube-digest-skill](https://github.com/wjgoarxiv/youtube-digest-skill) | Skill（转录稿→结构化摘要） | [repos/02](repos/02-wjgoarxiv-youtube-digest-skill.md) |
| 03 | [kimtaeyoon83/mcp-server-youtube-transcript](https://github.com/kimtaeyoon83/mcp-server-youtube-transcript) | MCP（⭐610，单工具+广告过滤） | [repos/03](repos/03-kimtaeyoon83-mcp-server-youtube-transcript.md) |
| 04 | [jkawamoto/mcp-youtube-transcript](https://github.com/jkawamoto/mcp-youtube-transcript) | MCP（⭐502，分页+抗封禁） | [repos/04](repos/04-jkawamoto-mcp-youtube-transcript.md) |
| 05 | [alirezarezvani claude-skills/youtube-full](https://github.com/alirezarezvani/claude-skills) | SKILL.md 教科书（纯开源三件套） | [repos/05](repos/05-alirezarezvani-youtube-full.md) |
| 06 | [acidghost/yt-dlp-mcp](https://github.com/acidghost/yt-dlp-mcp) | MCP（yt-dlp 搜索+字幕，与我们同源路线） | [repos/06](repos/06-acidghost-yt-dlp-mcp.md) |
| 07 | [Initsnow/bilibili-subtitle-fetch](https://github.com/Initsnow/bilibili-subtitle-fetch) | MCP+CLI（B站字幕，Cookie 自动刷新） | [repos/07](repos/07-Initsnow-bilibili-subtitle-fetch.md) |
| 08 | [adoresever/bilibili-mcp](https://github.com/adoresever/bilibili-mcp) | MCP（B站全家桶 27 工具，扫码登录） | [repos/08](repos/08-adoresever-bilibili-mcp.md) |
| 09 | [YacratesWyh/Bilibili_Youtube_summarizer_mcp](https://github.com/YacratesWyh/Bilibili_Youtube_summarizer_mcp) | Python 工具（B站AI字幕+GLM 总结） | [repos/09](repos/09-YacratesWyh-bilibili-summarizer.md) |
| 10 | [serptail/CapScript](https://github.com/serptail/CapScript-Youtube-Subtitle-Search-Tool) | Windows GUI+CLI（批量字幕搜索→剪辑） | [repos/10](repos/10-serptail-CapScript.md) |
| 11 | [chosenecho/biliyt-archiver](https://github.com/chosenecho/biliyt-archiver) | CLI 归档器（SQLite FTS5 中文检索） | [repos/11](repos/11-chosenecho-biliyt-archiver.md) |

## 论文（5 篇）

| # | 论文 | 关键词 | 档案 |
|---|------|--------|------|
| 12 | [TVR](https://arxiv.org/abs/2001.09099)（ECCV 2020） | 任务奠基：109K 查询↔时刻；字幕查询占相当比例 | [papers/12](papers/12-TVR-video-subtitle-moment-retrieval.md) |
| 13 | [mTVR](https://arxiv.org/abs/2108.00061)（ACL 2021） | 中英双语 218K；中文查询×中文字幕配对 | [papers/13](papers/13-mTVR-multilingual-moment-retrieval.md) |
| 14 | [DiTraR](https://arxiv.org/abs/2611.27931)（2026-11） | 冻结 LLM 读带时间戳转录稿重排序 | [papers/14](papers/14-DiTraR-transcript-guided-reranking.md) |
| 15 | [Hendricks 2017](https://arxiv.org/abs/1708.01641)（ICCV 2017） | 任务起源："整视频检索答不了何时" | [papers/15](papers/15-Hendricks2017-localizing-moments.md) |
| 16 | [Beyond Caption-Based Queries](https://arxiv.org/abs/2603.02363)（CVPR 2026） | 真实搜索词短/模糊/多命中 | [papers/16](papers/16-beyond-caption-queries-vmr.md) |

## 核心结论 → 插件设计决策

1. **空白确认**：现有项目全是"单视频拉稿→总结"或"重配置归档器"；没有"**秒抓 AI 字幕 → 本地缓存索引 → 关键词定位 → 时间戳跳转链接**"的 agent 搜索增强 skill，且无一个同时覆盖 YouTube + Bilibili。
2. **技术路线已验证**：yt-dlp `--skip-download --write-subs --write-auto-subs` 只拉字幕轨（06/10 双重验证），单视频秒级、零 API key。
3. **B站硬事实**：AI 字幕接口需要登录态（07：SESSDATA；09：甚至要大会员），fetch 必须支持 `--cookies-from-browser`；分P（?p=N）要处理。
4. **SKILL.md 写法抄 05**：Decision Rules + Error Handling 表 + Anti-Patterns（不编造转录、不丢时间戳、批量限速）。
5. **输出规范抄 02**：`Claim (at 12:34)` + 类型标注；重要信息前置；支持多命中（16 的 multi-moment gap）。
6. **LLM 工作流印证 14**：脚本关键词粗筛 → agent 精读命中片段重排/综合 = 零训练实现 transcript verifier。
7. **升级路线 11**：v1 纯 Python 子串匹配（零依赖），v2 SQLite FTS5 trigram 中文全文检索。
