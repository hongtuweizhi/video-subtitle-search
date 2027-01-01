# wjgoarxiv/youtube-digest-skill（GitHub 仓库档案）

- **链接**: https://github.com/wjgoarxiv/youtube-digest-skill
- **形态**: Claude Code / Codex / Gemini CLI 通用 Skill（SKILL.md + scripts + assets）
- **许可**: MIT；Python 3.8+
- **依赖**: `youtube-transcript-api`（必需）、`yt-dlp`（推荐，取元数据）、`markitdown`（可选备用转录源）

## 主要思考

1. **输出结构即产品**：把"视频→可读知识"定义为固定五段：TL;DR、Key Takeaways、带时间戳的断言（标注 `[cited study]/[opinion]/[anecdote]`）、主题时间线表、金句。**段落顺序刻意设计**——先读先得（TL;DR 在最前）。
2. **Triage 模式**："这 3 小时的视频值不值得看？"先给浓缩判定（TL;DR + 精选要点 + 看/跳过建议），再决定要不要完整消化。
3. **多视频对比**：2-5 个视频横向对比"共识/分歧/独特贡献"——这正是"把多个视频当语料库"的雏形。
4. **Obsidian 导出**：YAML frontmatter（title/channel/date/duration/url/tags）方便进个人知识库。
5. **管道三段式**：EXTRACT（youtube-transcript-api 拉稿+元数据）→ ANALYZE（LLM 结构化分析）→ FORMAT（Markdown/Obsidian）。

## 总结

**一句话**："转录稿 → 结构化阅读笔记"的最佳输出设计样板，但只有 YouTube、只有单视频总结，没有检索/缓存。
**对我们的启发**：①带时间戳引用的输出格式（`at 3:42` + 类型标注）直接可抄进 SKILL.md 的答案规范；②Triage 与"多视频对比"可做成 vsearch 的上层玩法；③段序设计（重要信息前置）适用于我们的回答规范。**空白**：它假设你已经给了 URL，不会"先搜再抓再检索"。
