# Video Subtitle Search

视频字幕搜索增强 + 全网文本补充 —— 一个同时适配 **OpenAI Codex** 与 **DeepSeek Harness (DSH)** 的 Agent Skill（遵循 agentskills.io 公开规范）。

**一句话**：给一个概念或问题 → 全网搜相关文字 → 搜视频候选并打分 → 抓 **AI 字幕** → 本地检索 → 带时间戳的引用回答；回答末尾自动附纯文字总结。

![六步流程](docs/demo-flow.svg)

---

## 目录结构

```
video-subtitle-search/
├── SKILL.md                         # agent 读的操作手册（入口）
├── README.md                        # 本文件（给人看）
├── LICENSE                          # MIT（含 wbi 部分的来源声明）
├── CHANGELOG.md                     # 版本记录
├── agents/
│   └── openai.yaml                  # Codex 可选元数据（显示名/触发策略）
├── scripts/
│   ├── web_search.py                # 全网文本搜索（360 主用 / Bing 兜底）
│   ├── search_videos.py             # 概念 → B站候选视频 → candidates.json
│   ├── rank.py                      # 候选打分：时效×热度×权威×相关
│   ├── fetch_subs.py                # yt-dlp 抓字幕；--wait 等桥回传
│   ├── receiver.py                  # 本地接收器（127.0.0.1:17325），桥的另一半
│   ├── search_subs.py               # 字幕关键词检索 → 带 ?t= 时间戳
│   └── vsindex.py                   # 永久台账 index.jsonl
├── bridge/
│   └── bilibili-sub-catcher.user.js # 篡改猴脚本（B站字幕回传桥）
├── docs/
│   └── research/                    # 同类项目与论文调研（仅链接 + 原创结论）
└── tests/
    ├── smoke_fake.py                # 合成字幕，验证检索链路
    └── cands.json                   # rank.py 测试用候选
```

## 安装

### 1) 放到 skills 目录（Codex 和 DSH 共用同一个路径）

```bash
# Windows (PowerShell / Git Bash 都可以)
mkdir -p ~/.agents/skills
cp -r video-subtitle-search ~/.agents/skills/

# macOS / Linux
mkdir -p ~/.agents/skills && cp -r video-subtitle-search ~/.agents/skills/
```

- **Codex**：从 `~/.agents/skills/<name>/SKILL.md` 自动发现（项目级放 `.agents/skills/`）。
  用 `/skills` 浏览，或输入 `$video-subtitle-search` 显式调用；描述匹配时自动触发。
- **DeepSeek Harness**：同样扫 `~/.agents/skills/`，新开会话即可触发。
- 旧版 Codex 若只认 `~/.codex/skills/`，建一个目录联接即可（Windows）：
  `cmd /c mklink /J "%USERPROFILE%\.codex\skills\video-subtitle-search" "%USERPROFILE%\.agents\skills\video-subtitle-search"`

### 2) 装篡改猴桥（B站字幕必需，一次性）

1. Edge / Chrome 安装 **Tampermonkey（篡改猴）** 扩展。
2. 篡改猴 → 添加新脚本 → 全选删除模板 → 粘贴 `bridge/bilibili-sub-catcher.user.js` 全文 → Ctrl+S 保存。
3. 在浏览器里**登录 B站**。
4. 打开任意 B站视频页，右下角应出现两个控件：
   - 按钮 **「🔎 字幕桥：开 / 关」** —— 点一下切换，状态记在浏览器里；
     - **开**：浏览视频页时自动抓字幕回传（后台需有 receiver）
     - **关**：日常浏览不再自动抓，也不回传
   - 状态角标 **「🔁字幕桥: …」** —— 点一下 = 手动重抓当前页

> agent 打开的视频链接会带 `?vs_auto=1`：该参数让桥**无视开关强制抓一次**，回传成功后**自动把标签页关掉**（浏览器不允许自动关闭时会提示手动关闭）。
>
> 更新脚本：篡改猴里打开旧脚本 → 全选替换为新版 → 保存。

### 3) 依赖

- Python ≥ 3.10
- 仅 YouTube / 非 B站 需要：`pip install -U yt-dlp`
- 全网文本搜索、B站搜索、桥、检索：只用 Python 标准库，无需额外依赖

## 使用

直接用自然语言（Codex / DSH 通用）：

- `帮我搜一下「土豆姐的 AI 编程提示词」，找相关视频并总结`
- `这个视频讲了什么：https://www.bilibili.com/video/BV1xxxx`
- `关闭视频搜索` / `打开视频搜索` / `强制视频搜索`（写 `.video-subs/mode.json`）
- `把这个结果整理成一份文档`（文档会带出处；普通回答只附纯文字总结）

可选：把 `.video-subs/` 加进项目的 `.gitignore`。

## 数据目录（相对当前项目 cwd）

```
.video-subs/
├── index.jsonl            # 永久台账（每视频一行）
├── mode.json              # {"mode":"auto|off|force","keep":"ephemeral|all"}
├── candidates.json        # 最近一次 search_videos.py 的输出（由脚本写）
└── <视频ID>/{meta.json, subs.jsonl}
```

## 本次更新（v0.2.0）

- **抓完自动关闭**：agent 用 `?vs_auto=1` 打开的 B站任务页，回传成功后自动关闭标签。
- **页面开关按钮**：B站页面右下角「字幕桥：开 / 关」，开=自动抓，关=不抓，状态持久保存。
- **AI 字幕优先**：`receiver.py` / `fetch_subs.py` 选轨改为 `ai-zh > ai-en > 其它 ai > 人工中文 > 人工英文 > 其它`，残轨一律丢弃。
- **全网文本搜索**：新增 `scripts/web_search.py`（360 搜索主用、Bing RSS 兜底），不再只看 B站/字幕。
- **补上视频搜索脚本**：新增 `scripts/search_videos.py`（B站搜索接口直连 → `candidates.json` → `rank.py`），替代易被 412 的 yt-dlp `bilisearch`。
- **输出规范**：回答开头带「检索词」；末尾自动附纯文字「总结」（不带出处）；文档才要求标出处。
- **修复**：`fetch_subs.py` 语言解析 `stem.split(".") > 2` 恒假导致 lang 丢失；`__pycache__` 不再随包分发。
- **适配**：统一走 `~/.agents/skills/`（Codex 与 DSH 共用）；新增 `agents/openai.yaml`。

## 测试

```bash
python tests/smoke_fake.py              # 生成合成字幕缓存 .video-subs/BVTEST00001
python scripts/search_subs.py "学习率"   # 应命中带时间戳的片段
```

## 许可与合规

- 本项目原创代码以 **MIT License** 发布，见 [LICENSE](LICENSE)。
- `bridge/bilibili-sub-catcher.user.js` 中的 **wbi 签名逻辑**（`MIXIN_TAB` 与签名流程）参考自
  [bilibili-API-collect](https://github.com/SocialSisterYi/bilibili-API-collect) 公开文档
  （CC BY-NC 4.0，非商业）。该部分按 **CC BY-NC 4.0** 使用，仅作学习 / 非商业参考；
  本文件其余代码为原创（MIT）。脚本优先走无需签名的 `/x/player/v2`，仅在失败时回退到 wbi。
- 仓库**不包含任何抓取到的字幕数据**：运行时缓存写在各自的 `.video-subs/`（已 `.gitignore`），
  仅供本机个人检索。
- 抓取基于使用者**自己已登录的浏览器会话**，请遵守目标平台的用户协议：不要大规模抓取、
  不要再分发抓到的内容、不要用于商业产品。
- YouTube 路线依赖 [yt-dlp](https://github.com/yt-dlp/yt-dlp)（Unlicense）。
- `docs/research/` 只保留原文链接与原创分析结论，不含翻译或摘录。
