# Changelog

## 0.2.0 — 2027-01-01

- **抓完自动关闭**：agent 用 `?vs_auto=1` 打开的 B站任务页，回传成功后自动关闭标签页（`@grant window.close`）。
- **页面开关按钮**：B站页面右下角「字幕桥：开 / 关」，开=自动抓，关=不抓，状态持久保存；`vs_auto=1` 任务页不受开关影响。
- **AI 字幕优先**：`receiver.py` / `fetch_subs.py` 选轨改为 `ai-zh > ai-en > 其它 ai > 人工中文 > 人工英文 > 其它`，残轨（如 1 行广告）一律丢弃。
- **全网文本搜索**：新增 `scripts/web_search.py`（360 搜索主用、Bing RSS 兜底），不再只看 B站/字幕。
- **视频搜索脚本**：新增 `scripts/search_videos.py`（B站搜索接口直连 → `candidates.json` → `rank.py`），替代易被 412 的 yt-dlp `bilisearch`。
- **输出规范**：回答开头带「检索词」；末尾自动附纯文字「总结」（不带出处）；只有文档才要求标出处。
- **适配 Codex / DeepSeek Harness**：统一走 `~/.agents/skills/`；新增 `agents/openai.yaml`。
- **修复**：`fetch_subs.py` 语言解析 `stem.split(".") > 2` 恒假导致 lang 丢失。

## 0.1.0 — 2026-11-28

- 首个可用版本：`fetch_subs.py` / `search_subs.py` / `receiver.py` / `vsindex.py` / `rank.py` + 篡改猴桥脚本。
- B站字幕经篡改猴桥回传、本地 JSONL 缓存、关键词检索、`?t=` 时间戳跳转、查完即删 + 永久台账。
