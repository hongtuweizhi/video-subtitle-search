---
name: video-subtitle-search
description: 视频字幕搜索增强 + 全网文本补充。当用户问「某个/某类视频里有没有讲过 X」「谁讲过 X」「帮我找相关视频」「视频里那句话在第几分钟」「这个视频讲了什么」，或贴出 B站/YouTube 链接、BV 号时使用。能自动搜视频并排序、抓 AI 字幕做带时间戳的检索，同时全网搜相关文字资料，回答末尾自动附纯文字总结。
---

# Video Subtitle Search — 视频字幕搜索 + 全网文本补充

把视频变成可检索文本：**搜视频 → 打分排序 → 抓 AI 字幕 → 本地缓存 → 关键词定位 → 时间戳跳转**；并用**全网文本搜索**补足视频之外的信息。

## 0. 路径约定（Codex / DeepSeek Harness 通用，先读）

- 本文档所在目录记为 `<SKILL_DIR>`（通常为 `~/.agents/skills/video-subtitle-search`，Windows 下即 `%USERPROFILE%\.agents\skills\video-subtitle-search`）。
- **调用脚本一律用绝对路径**：`python "<SKILL_DIR>/scripts/xxx.py" ...`，不要假设 cwd 在 skill 目录。
- **数据目录 = 当前项目目录的 `.video-subs/`**（脚本按 cwd 落盘）。**cwd 留在用户项目目录，不要 cd 进 skill 目录**。
- Codex 与 DeepSeek Harness 都从 `~/.agents/skills/` 自动发现本 skill；Codex 里也可用 `$video-subtitle-search` 显式点名。

## 1. 模式开关（每次先查）

读 `<cwd>/.video-subs/mode.json`（不存在 = auto）：

| 值 | 行为 |
|---|---|
| **off** | 不做任何视频相关动作（不搜视频、不抓字幕）；可做普通回答或全网文本检索；回答里告知用户当前 off |
| **auto**（默认） | 按下方路由判断是否需要视频证据 |
| **force** | 跳过判断，任何问题都走完整视频流程 |

用户说「关闭视频搜索 / 打开视频搜索 / 强制视频搜索 / vsearch mode off|auto|force」→ 直接改写 `mode.json`。

## 2. 路由：要不要看视频（auto 模式）

**要**：操作演示、教程、访谈与观点、事件现场、画面内容、谁讲过某概念、找相关视频、用户贴了视频链接/ BV 号。
**不要**：纯定义、语法、数学推导、时效新闻等文本源更快的 → 直接回答（可顺手做一次全网文本搜索），不必走视频流程。

## 3. 工作流（按顺序，能跳则跳）

### 3.1 全网文本搜索（先做/并行做，不局限 B 站）
```
python "<SKILL_DIR>/scripts/web_search.py" "查询词" --top 8
```
返回 标题 / 链接 / 摘要（360 主用、Bing 兜底）。与字幕互相印证；需要正文可加 `--fetch 2`。

### 3.2 先查本地字幕缓存（零成本）
```
python "<SKILL_DIR>/scripts/search_subs.py" "关键词1 关键词2" [--any] [--top 8] [--video ID]
python "<SKILL_DIR>/scripts/search_subs.py" --dump <视频ID>
```
命中 → 按 §5 输出。没命中且用户没给视频 → 3.3。

### 3.3 找视频（用户没给链接时）
```
python "<SKILL_DIR>/scripts/search_videos.py" "查询词" --top 20
python "<SKILL_DIR>/scripts/rank.py" --file candidates.json --query "原查询" --profile 默认 --top 3
```
profile：含"最新/今年/版本" → **时效**；"什么是/原理/入门" → **原理**；"怎么做/教程" → **实操**；"对比/哪个好" → **对比**。
只抓排名头部 2–3 个；告诉用户抓了哪几个、为什么。

### 3.4 抓字幕（B站走篡改猴桥）

前置：`receiver.py` 在后台（先探活：`curl http://127.0.0.1:17325/ping`，没有就启动）
```
python "<SKILL_DIR>/scripts/receiver.py"
```

打开视频页 —— **必须带 `?vs_auto=1`**（桥会对该页强制抓一次，成功后**自动关闭这个标签页**）：
```
Windows:  cmd /c start "" "https://www.bilibili.com/video/BVxxxx?vs_auto=1"
macOS:    open "https://www.bilibili.com/video/BVxxxx?vs_auto=1"
```
等待回传：
```
python "<SKILL_DIR>/scripts/fetch_subs.py" --wait BVxxxx --timeout 120
```
- 一次只开 1 个视频页，等 `--wait` 返回再开下一个。
- 页面右下角有「**字幕桥：开 / 关**」开关（记忆在浏览器里）：关 = 日常浏览 B站 时不再自动抓取；`vs_auto=1` 任务页不受开关影响，抓完自动关闭。
- 若桥是旧版（不认 vs_auto、无开关按钮）：提示用户在篡改猴里重贴 `bridge/bilibili-sub-catcher.user.js`。

### 3.5 YouTube / 非 B站：yt-dlp 路线
```
python "<SKILL_DIR>/scripts/fetch_subs.py" "<URL|ID|ytsearchN:词>" [--proxy http://127.0.0.1:7890]
```
B站 cookie 直连常被浏览器锁/加密 → B站只用桥（3.4）。

### 3.6 检索
```
python "<SKILL_DIR>/scripts/search_subs.py" "关键词" [--any] [--top 8]
```
最终确认要引用的那次检索可加 `--consume`（查完即删，台账永久保留）。命中 → §5。

## 4. 字幕轨规则：AI 字幕优先

- 桥回传可能带多条轨（`ai-zh` / `zh-Hans` / `ai-en` …）。**优先 AI 字幕**——人工/CC 轨常是广告、简介或与音频无关。
  选轨顺序：`ai-zh > ai-en > 其它 ai > 人工中文 > 人工英文 > 其它`（receiver 已实现）。
- **残轨直接丢弃**（只有几行，如 1 行广告）；只有 AI 轨缺失时才退回人工轨。
- AI 字幕是同音错字：搜不到先试同音/近形变体；引用前结合上下文读通再下结论。

## 5. 输出规范（必须遵守）

### 5.1 聊天回答（默认）
1. 开头一行：`检索词：<用户原始问的那句话>` —— 别丢掉最基础的搜索文本。
2. 结论要点：引用视频用 `[视频标题 mm:ss](https://...?t=秒)`（`search_subs.py` 输出的 link）；原样引用不篡改。
3. **末尾自动附一段「总结」**：3–6 句**纯文字**，**不要链接、不要出处、不做成文档**——用户不用要求，每次都要给。

### 5.2 文档（用户明确要生成/保存文件时）
- 文档里**必须**标注出处：视频时间戳链接 + 网页来源链接/标题，开头保留检索词。
- 格式随用户要求（md / docx / …）。

### 5.3 诚实
- 没命中就说没命中并建议换词/换视频；纯画面内容字幕检索不到，要明说。
- 字幕与网页说法冲突时并列说明，不擅自裁决。

## 6. 故障速查

| 症状 | 处理 |
|---|---|
| 缺 yt-dlp | `pip install -U yt-dlp` |
| 桥无回传 | receiver 在跑？篡改猴已装？看页面右下角角标提示 |
| B站搜索 412/风控 | 等 5 秒重试 / 换同义查询词；`search_videos.py` 已直连接口 |
| B站 无字幕轨 | 未登录 / 视频真无字幕；让用户确认页面上能看到字幕 |
| cookies-from-browser DPAPI 错 | 新版浏览器无解，走桥 |
| 桥自动关闭没生效 | 浏览器拒绝 `window.close()`；页面会提示手动关闭，数据不受影响 |

## 7. 反模式（不要做）

- 拉取失败**不编造**字幕或网页内容。
- 不丢时间戳。
- 不默认批量抓整频道 / 播放列表。
- 不高频刷搜索接口、不并发轰炸。
- `.video-subs/` 写进 `.gitignore`。

## 8. 存储策略：查完即删 + 永久台账

```
.video-subs/
  index.jsonl          ← 永久台账（每视频一行，含历史命中与时间戳链接）
  <视频ID>/subs.jsonl  ← 字幕正文（--consume 后删除）
  <视频ID>/meta.json   ← 视频元信息 + 语言 + 来源
  mode.json            ← {"mode":"auto|off|force","keep":"ephemeral|all"}
```
- 正文删了，`[INDEX HIT]` 仍能从台账给出「哪个视频、哪个时刻、什么内容」的跳转链接。
- 要全量保留：`mode.json` 写 `"keep":"all"`，检索时就不加 `--consume`。

## 9. 参数备忘

- `search_subs.py`：`--any` `--video ID` `--top N` `--ctx N` `--dump ID` `--consume` `--json`
- `rank.py`：`--profile 时效|原理|实操|对比|默认` `--top N` `--json`
- `web_search.py`：`--top N` `--engine 360|bing` `--fetch N` `--json`
- `search_videos.py`：`--top N` `--page N` `--out FILE` `--json`
- `fetch_subs.py`：`--wait ID` `--timeout N` `--proxy URL` `--langs` `--workers N`
- `receiver.py`：`--port 17325` `--cache .video-subs`

## 10. 一次性安装（详见 README.md）

1. 把本目录放到 `~/.agents/skills/video-subtitle-search/`（Codex 和 DSH 都读这里）。
2. Edge 装篡改猴 → 添加新脚本 → 粘贴 `bridge/bilibili-sub-catcher.user.js` → 保存。
3. 之后 agent 自动启动 receiver，并用 `?vs_auto=1` 打开视频页；抓完页面自动关闭。
