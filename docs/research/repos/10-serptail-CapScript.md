# serptail/CapScript-Youtube-Subtitle-Search-Tool（GitHub 仓库档案）

- **链接**: https://github.com/serptail/CapScript-Youtube-Subtitle-Search-Tool
- **形态**: Windows 桌面 GUI（Qt6/C++17 + 嵌入式 Python）+ 独立 Python CLI（`python/cli.py`）
- **许可**: MIT + Commons Clause（可自由使用/修改/分发，但**禁止转售或作为付费 SaaS 提供**）
- **版本**: v2.6.0

## 主要思考

1. **面向人的批量字幕搜索产品**（非 agent）：五步工作流——关键词跨频道/视频搜索 → 转录稿查看器核对时间戳命中 → 按命中时刻剪辑片段 → FFmpeg 渲染合并 → 保存可复用视频 ID 列表。**证明"字幕级搜索"有真实用户需求**。
2. **v2.5 起完全去 API 化**："No YouTube Data API. As of v2.5, CapScript Pro runs entirely on yt-dlp — no API key, no quota limits, no credential management."——又一次验证 yt-dlp 是字幕获取的事实标准。
3. **架构**：原生 Qt/C++ 界面 + 嵌入式 Python 引擎跑 yt-dlp，C++↔Python 通过 PythonBridge + callback 回流进度。UI 快、生态复用。
4. **登录/代理**：`--cookies-from-browser chrome|firefox|edge|brave`、Webshare/通用代理、代理可保存复用。
5. **CLI 示例**：`python cli.py --search-type channel --channel "@mkbhd" --keyword "sponsors" --max-results 20`——频道级批量关键词命中。

## 总结

**一句话**：yt-dlp 路线批量字幕搜索的"人类版成品"，搜索→命中→剪辑→渲染链路完整，但不服务 agent。
**对我们的启发**：①**频道级批量搜索**（handle → 全部/区间视频 → 批量拉字幕 → 关键词命中）应作为我们 `--channel/--list` 的目标能力；②`--cookies-from-browser` 是标准答案；③命中→片段跳转（他们剪辑，我们给 `?t=` 链接，成本更低）。**空白**：它需要人工操作 GUI，无 agent 接口；仅 YouTube。
