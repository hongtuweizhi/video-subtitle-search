# alirezarezvani/claude-skills · youtube-full（GitHub 仓库档案）

- **链接**: https://github.com/alirezarezvani/claude-skills/blob/main/marketing-skill/skills/youtube-full/SKILL.md
- **形态**: 单个 SKILL.md（零脚本，全部是给 agent 的 bash 命令指令）
- **许可**: MIT（移植自 ZeroPointRepo/youtube-skills）

## 主要思考

1. **纯开源零 key 路线**：`yt-dlp` + `youtube-transcript-api` + YouTube 公开 RSS，三件套覆盖转录/搜索/频道/播放列表/更新监控，**不下载音视频**。与付费 SaaS 路线（01号档案）形成鲜明对照，是"免费可行"的存在证明。
2. **决策规则（Decision Rules）写得极规范**：给了 URL 就直接操作不要先搜；说"monitor"就用 RSS；知道频道要搜主题就频道内搜索；**不批量转写整个频道除非明确要求**（防 IP 封锁）。
3. **错误处理表**：`TranscriptsDisabled`→换语言或告知；`IpBlocked`/429/"Sign in to confirm you're not a bot"→降速/换住宅网络/可选付费后端；extractor 报错→`pip install -U yt-dlp` 重试一次。
4. **反模式清单（Anti-Patterns）**：别默认付费服务、别大规模爬（会被封 IP）、**拉取失败时别编造转录文本**、**别丢时间戳**（用户可能要引用或跳转）。
5. **优雅降级链**：youtube-transcript-api 失败→yt-dlp `--write-subs --write-auto-subs --convert-subs srt` 兜底。

## 总结

**一句话**：SKILL.md 写法教科书——决策规则+错误表+反模式三件套，纯开源零成本路线的存在证明。
**对我们的启发**：①SKILL.md 的"Decision Rules / Error Handling / Anti-Patterns"结构直接可抄；②`ytsearchN:` + `--flat-playlist --print` 的免费搜索模式；③"失败不编造、不丢时间戳"写进我们 SKILL 的铁律；④RSS 监控可作为后续扩展。**空白**：同样无缓存、无索引、无跨视频检索——它是"取"，我们是"取+存+检索"。
