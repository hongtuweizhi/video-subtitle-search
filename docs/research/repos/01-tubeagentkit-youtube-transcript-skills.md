# tubeagentkit/youtube-transcript-skills（GitHub 仓库档案）

- **链接**: https://github.com/tubeagentkit/youtube-transcript-skills
- **形态**: Agent Skill（SKILL.md + scripts，兼容 Claude Code / Cursor / Codex / OpenClaw 等 70+ agent 运行时）
- **许可**: MIT
- **星数**: 在 awesome-claude-code 收录

## 主要思考

1. **商业 SaaS 路线**：所有能力都走 `getyoutubetranscript.com` 的付费 API（1 credit = 1 次成功请求；注册送 100 次；$5/月 1000 次）。技能本体只是"SKILL.md + 脚本"封装这个 API。
2. **AI 转写兜底**：视频完全没字幕时，`mode=auto` 可让服务端做 AI 语音转文字，按 **3 credits / 每分钟视频** 计费（最长 4 小时）——说明"没字幕的视频"在这个赛道也要覆盖，但成本高。
3. **时间戳是可选参数**：默认返回整段纯文本（省流量），`timestamps=true` 才返回逐行 segments（start/duration/text）。"要引用/跳转时才带时间戳"是个好的默认策略。
4. **批量端点**：`POST /batch` 一次最多 100 个视频，失败不扣费。
5. **覆盖面大**：不只转录稿——视频搜索、频道解析、频道全量上传列表、频道内搜索、播放列表、相关视频、评论、点赞/点踩估计等 11 个端点。

## 总结

**一句话**：把"YouTube 转录稿+频道数据"包装成 Agent Skill 的成熟商业样板，但核心依赖付费第三方 API。
**对我们的启发**：①"任务示例表"直接写进 README/SKILL 便于 agent 触发；②时间戳按需返回；③批量失败不扣费的容错思路。**局限**：收费、仅 YouTube、无本地缓存索引、无关键词定位检索——正是我们要做的空白点。
