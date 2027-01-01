# chosenecho/biliyt-archiver（GitHub 仓库档案）

- **链接**: https://github.com/chosenecho/biliyt-archiver
- **形态**: 跨平台 CLI（Python 3.11+ / uv tool install；ffmpeg 必需；YouTube 需 Deno/Node 跑 yt-dlp-ejs 挑战脚本）
- **许可**: MIT；v0.1.0 Beta
- **README 语言**: 原生中文

## 主要思考

1. **定位是"长期增量归档器"而非即时搜索**：多目标长期追更（B站UP主 + YouTube频道），两阶段同步——先轻量探查并过滤已归档/不达标条目，再按限速与并发上限逐条下载。与我们"现搜现抓"互补。
2. **本地全文检索是核心卖点**：SQLite WAL + **FTS5 trigram** 索引，`biliyt search "关键词" --kind subtitle,article` 跨视频/字幕/动态/专栏/评论检索，且**可零网络从 downloads/ 重建**索引。这是"中文全文检索"最实用的现成方案（trigram 分词器天然支持中文，无需分词）。
3. **B站覆盖远超视频**：主页档案/合集、动态（含转发与原图本地化）、专栏（旧 cv + 新版 Opus）、公开收藏夹、精选评论（置顶+UP主回复+热门N），Markdown+JSON 双存。
4. **风控工程**：B站直连 + YouTube 独立代理分开配置；B站 `-352`/`-412` 风控降频冷却；curl_cffi 浏览器 TLS 指纹模拟；yt-dlp-ejs 应对 YouTube 挑战。
5. **凭据安全红线**：config/cookies/state/downloads 全部 .gitignore，提交 issue 前必须清除 SESSDATA/bili_jct/代理账密。
6. **失败队列**：失败自动进 `state/failed.jsonl`，`sync --retry-failed` 随时补漏。

## 总结

**一句话**：目前最接近"字幕全文检索"愿景的归档工具，FTS5 trigram 中文检索方案可直接借鉴，但它是重配置的长期归档器，不是 agent 的即搜即得工具。
**对我们的启发**：①**FTS5 trigram = 中文全文检索正解**（我们 v1 用纯 Python 子串匹配保证零依赖，v2 可升级 SQLite FTS5）；②两阶段增量同步与失败队列；③"仅用自己 Cookie、个人研究用途"的合规表述可参考；④B站直连/YouTube 代理分离配置。**空白**：初始化重（config+cookie+probe）、依赖 ffmpeg/JS runtime、面向追更而非按需问答。
