# Initsnow/bilibili-subtitle-fetch（GitHub 仓库档案）

- **链接**: https://github.com/Initsnow/bilibili-subtitle-fetch
- **形态**: MCP Server + CLI 双形态（`uv tool install bilibili-subtitle-fetch`）
- **README 语言**: 原生中文

## 主要思考

1. **B站字幕专用、极聚焦**：只做"取B站视频字幕"一件事，支持 BV 号、标准链接（含分P `?p=2`）、b23.tv 短链三种输入。
2. **登录态（Cookie）管理最完善**：`sessdata` 必需（访问需登录态的字幕接口）、`bili_jct`+`ac_time_value` 用于**自动刷新 Cookie**（两者齐备时服务在请求前自动检查并刷新回写 config.toml，不用手动续期）。`init` 命令引导粘贴 Cookie。
3. **ASR 回退**：视频没有自带字幕时，可开启 Whisper（默认 base 模型）下载音频转写——"没有就自己造字幕"的兜底，但明确是慢路径。
4. **输出双格式**：`text` 或 `timestamped`，CLI 成功后自动复制到剪贴板（对人友好）。

## 总结

**一句话**：B站字幕获取的最干净实现，Cookie 自动刷新和 ASR 兜底是亮点。
**对我们的启发**：①**B站 AI 字幕接口需要登录态（SESSDATA）**——这是硬事实，我们的 fetch 脚本必须支持 `--cookies-from-browser` 或 cookie 注入，否则大量视频拿不到 AI 字幕；②分P 视频（`?p=N`）要正确处理；③ASR 回退留作可选扩展（不进 v1，太慢违背"光速"定位）。
