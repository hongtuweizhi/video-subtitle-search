# YacratesWyh/Bilibili_Youtube_summarizer_mcp（GitHub 仓库档案）

- **链接**: https://github.com/YacratesWyh/Bilibili_Youtube_summarizer_mcp
- **形态**: Python 工具（GUI `gui.py` + CLI `main.py` + 可选 Cursor MCP 接入）
- **README 语言**: 原生中文
- **模型依赖**: OpenAI 兼容 API（示例配置为智谱 bigmodel.cn 的 GLM）

## 主要思考

1. **动机直击痛点**：README 开宗明义"通过获取B站AI字幕来总结视频，**规避模型高花费问题**"——用几十 KB 字幕文本代替视觉/音频处理，是成本最优路径。和我们"AI 只查文件不看视频太长"的动机一致。
2. **硬门槛**：**需要B站大会员 cookie**（含 SESSDATA 的 Cookie-Editor 导出 JSON `key.json`）。说明该作者实测中 AI 字幕接口对登录态/会员有要求。
3. **双产物+缓存**：字幕落盘为 `srt + md` 两份；开启自动总结再加 `summary.md`；**命中字幕缓存跳过重复抓取、产物齐全直接走"已完成"路径**——与我们的缓存复用思路一致。
4. **GLM 生态**：示例 `AI_BASE_URL=https://open.bigmodel.cn/api/paas/v4`、`DEFAULT_MODEL=GLM-4.7`——作者就在智谱生态里。
5. **YouTube 部分**：README 写着"油管字幕建设中……"（未完成）。

## 总结

**一句话**：个人工具化的"AI字幕省钱总结"思路验证，缓存复用 + GLM 生态与我们完全同频。
**对我们的启发**：①"字幕代替看视频省钱"是公认动机；②**大会员 cookie 是B站 AI 字幕的实测门槛之一**（比 Initsnow 要求更严，可能与视频UP主是否开启AI字幕有关）；③srt+md 双产物与三级缓存判定。**空白**：单视频处理、无检索、无索引、无时间戳跳转。
