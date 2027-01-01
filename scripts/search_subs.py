#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""search_subs.py — 在 .video-subs/ 字幕缓存中做关键词全文检索。

输出带时间戳和跳转链接（YouTube ?t= / Bilibili ?t= / 其他 #t=）的命中片段，
按分数排序；支持多关键词 AND（默认）/ OR（--any）、限定单视频、整篇导出。

用法：
  python search_subs.py "学习率"                    # 全库搜
  python search_subs.py "学习率 warmup" --ctx 12    # 多关键词同段命中
  python search_subs.py "SGD Adam" --any --top 15   # 任一关键词命中
  python search_subs.py "字幕" --video BV1xx411c7mD # 只搜某个视频
  python search_subs.py --dump BV1xx411c7mD         # 导出整篇带时间戳转录稿(喂给LLM)

退出码：0=有命中；1=无命中；2=缓存为空。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vsindex import record_hits, consume, load_index  # noqa: E402  永久台账


def index_fallback(cache: Path, kws: list[str], any_mode: bool, top: int) -> list[dict]:
    """正文已清理时的兜底：检索台账里的标题/历史命中，链接仍然有效（防幻觉可溯源）。"""
    out = []
    for r in load_index(cache):
        title_hay = (r.get("title", "") + " " + r.get("uploader", "")).lower()
        matched_hit = None
        for h in r.get("hits", []):
            hay = (h.get("q", "") + " " + h.get("snippet", "")).lower()
            if any(k.lower() in hay for k in kws):
                matched_hit = h  # hits 按时间序 append，遍历后留下最新一条
        covered_title = [k for k in kws if k.lower() in title_hay]
        if not matched_hit and not covered_title:
            continue
        if not any_mode and matched_hit and len([k for k in kws if k.lower() in (matched_hit.get("q", "") + matched_hit.get("snippet", "")).lower()]) < len(kws) and len(covered_title) < len(kws):
            continue
        if matched_hit:
            out.append({"id": r.get("id"), "title": r.get("title"), "ts": matched_hit.get("ts"),
                        "link": matched_hit.get("link"), "q": matched_hit.get("q"),
                        "snippet": matched_hit.get("snippet")})
        else:
            url = r.get("webpage_url", "")
            sep = "&" if "?" in url else "?"
            out.append({"id": r.get("id"), "title": r.get("title"), "ts": "",
                        "link": url + (sep + "t=0" if url else ""), "q": "标题命中",
                        "snippet": r.get("title", "")})
    return out[:top]


def fmt_ts(sec: float) -> str:
    sec = max(0, int(sec))
    h, m, s = sec // 3600, sec % 3600 // 60, sec % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def jump_link(meta: dict, sec: float) -> str:
    url = meta.get("webpage_url") or ""
    if not url:
        return ""
    t = int(sec)
    sep = "&" if "?" in url else "?"
    host = url.lower()
    if "youtube.com" in host or "youtu.be" in host:
        return f"{url}{sep}t={t}"
    if "bilibili.com" in host:
        return f"{url}{sep}t={t}"
    return f"{url}#t={t}"


def load_videos(cache: Path, video_filter: str | None) -> list[tuple[dict, list[dict]]]:
    out = []
    if not cache.exists():
        return out
    fl = (video_filter or "").lower()
    for d in sorted(cache.iterdir()):
        if not d.is_dir() or d.name == "_tmp":
            continue
        mf, sf = d / "meta.json", d / "subs.jsonl"
        if not (mf.exists() and sf.exists()):
            continue
        if fl and fl not in d.name.lower() and fl not in mf.read_text(encoding="utf-8", errors="replace").lower():
            continue
        try:
            meta = json.loads(mf.read_text(encoding="utf-8"))
            cues = [json.loads(l) for l in sf.read_text(encoding="utf-8").splitlines() if l.strip()]
        except (json.JSONDecodeError, OSError):
            continue
        if cues:
            out.append((meta, cues))
    return out


def join_text(cues: list[dict]) -> str:
    parts = [c["text"] for c in cues if c.get("text")]
    buf = ""
    for p in parts:
        if buf and re.search(r"[A-Za-z0-9,.;:!?]$", buf) and re.match(r"[A-Za-z0-9(]", p):
            buf += " "
        buf += p
    return buf


def clip_around(text: str, kws: list[str], width: int = 240) -> str:
    pos = -1
    for k in kws:
        i = text.lower().find(k.lower())
        if i >= 0 and (pos < 0 or i < pos):
            pos = i
    if pos < 0:
        return text[:width] + ("…" if len(text) > width else "")
    lo = max(0, pos - width // 2)
    hi = min(len(text), pos + width // 2)
    return ("…" if lo else "") + text[lo:hi] + ("…" if hi < len(text) else "")


def find_hits(cues: list[dict], kws: list[str], any_mode: bool, gap: float, ctx: float) -> list[dict]:
    idx = [i for i, c in enumerate(cues) if any(k in c["text"] for k in kws)]
    if not idx:
        return []
    clusters: list[list[int]] = [[idx[0]]]
    for i in idx[1:]:
        if cues[i]["start"] - cues[clusters[-1][-1]]["end"] <= gap:
            clusters[-1].append(i)
        else:
            clusters.append([i])
    hits = []
    for cl in clusters:
        lo_t, hi_t = cues[cl[0]]["start"] - ctx, cues[cl[-1]]["end"] + ctx
        seg = [c for c in cues if c.get("end", 0) >= lo_t and c.get("start", 0) <= hi_t]
        text = join_text(seg)
        covered = [k for k in kws if k.lower() in text.lower()]
        if not any_mode and len(covered) < len(kws):
            continue
        score = sum(text.lower().count(k.lower()) for k in kws) + 10 * len(covered)
        hits.append({"start": seg[0]["start"], "end": seg[-1]["end"], "text": text, "score": score})
    # 合并 ctx 扩展后重叠的命中
    hits.sort(key=lambda h: h["start"])
    merged: list[dict] = []
    for h in hits:
        if merged and h["start"] <= merged[-1]["end"]:
            if h["end"] > merged[-1]["end"]:
                merged[-1]["end"] = h["end"]
            merged[-1]["text"] += " " + h["text"]
            merged[-1]["score"] += h["score"]
        else:
            merged.append(dict(h))
    return merged


def main() -> int:
    ap = argparse.ArgumentParser(description="在视频字幕缓存中做关键词检索，输出时间戳+跳转链接")
    ap.add_argument("query", nargs="*", help="关键词（空格分隔多个=全部命中，--any 改为任一）")
    ap.add_argument("--video", default=None, help="只搜某个视频（ID/缓存目录名/URL片段）")
    ap.add_argument("--any", action="store_true", help="任一关键词命中即可（OR）")
    ap.add_argument("--top", type=int, default=8, help="最多返回的命中片段数，默认 8")
    ap.add_argument("--ctx", type=float, default=8.0, help="每条命中的上下文秒数(单侧)，默认 8")
    ap.add_argument("--gap", type=float, default=12.0, help="相邻命中合并的时间间隔上限(秒)，默认 12")
    ap.add_argument("--cache", default=".video-subs", help="缓存目录，默认 ./.video-subs")
    ap.add_argument("--dump", default=None, metavar="VID", help="导出某视频整篇带时间戳转录稿")
    ap.add_argument("--consume", action="store_true",
                    help="查完即删：输出结果后删除命中视频的字幕正文（台账与跳转链接永久保留）")
    ap.add_argument("--max-lines", type=int, default=400, help="--dump 的最大行数")
    ap.add_argument("--json", action="store_true", help="输出机器可读 JSON")
    args = ap.parse_args()

    cache = Path(args.cache)
    if not args.dump and (cache / "mode.json").exists():
        try:
            mode = json.loads((cache / "mode.json").read_text(encoding="utf-8")).get("mode", "auto")
        except json.JSONDecodeError:
            mode = "auto"
        if mode == "off":
            print("[MODE=OFF] 字幕搜索插件已关闭（/vsearch mode auto 可重新开启）")
            return 3
    videos = load_videos(cache, args.video)
    if not videos and not (cache / "index.jsonl").exists():
        print(f"[WARN] 缓存与台账均为空（{cache.resolve()}）。先用 fetch_subs.py 抓字幕，"
              f"例如: python fetch_subs.py <URL|BV号|搜索词>")
        return 2

    if args.dump:
        for meta, cues in videos:
            if args.dump.lower() in str(meta.get("id", "")).lower():
                print(f"# {meta.get('title','')} · {meta.get('uploader','')}")
                print(f"# {meta.get('webpage_url','')}  ({len(cues)} 行)\n")
                for c in cues[: args.max_lines]:
                    print(f"{fmt_ts(c['start'])} {c['text']}")
                return 0
        print(f"[MISS] 没找到 {args.dump}", file=sys.stderr)
        return 1

    kws = [k for k in " ".join(args.query).split() if k]
    if not kws:
        print("[ERROR] 请给出关键词", file=sys.stderr)
        return 2

    all_hits = []
    for meta, cues in videos:
        for h in find_hits(cues, kws, args.any, args.gap, args.ctx):
            all_hits.append({"video": meta.get("id"), "title": meta.get("title"),
                             "uploader": meta.get("uploader"), "webpage_url": meta.get("webpage_url"),
                             "start": round(h["start"], 1), "end": round(h["end"], 1),
                             "start_ts": fmt_ts(h["start"]), "end_ts": fmt_ts(h["end"]),
                             "text": clip_around(h["text"], kws), "score": h["score"],
                             "link": jump_link(meta, h["start"])})
    all_hits.sort(key=lambda h: -h["score"])
    all_hits = all_hits[: args.top]

    if not all_hits:
        idx = index_fallback(cache, kws, args.any, args.top)
        if idx:
            print(f"[INDEX HIT] 字幕正文已按省盘策略清理，但台账仍有 {len(idx)} 条历史命中"
                  f"（时间戳链接仍有效，正文需要时可秒级重抓）：\n")
            for i, h in enumerate(idx, 1):
                print(f"{i}. [{h['title'] or h['id']}]({h['link']})  {h['ts']}  ({h['q']})")
                print(f"   {h['snippet']}\n")
            return 0
        print(f"[NO HIT] 缓存共 {len(videos)} 个视频，关键词 {kws} 无命中。"
              f"可尝试 --any、减少关键词、换同义说法、或抓新视频。")
        return 1

    # 命中记账（永久台账：正文即使被"查完即删"，命中与跳转链接仍可溯源，杜绝幻觉）
    try:
        byvideo: dict[str, list[dict]] = {}
        for h in all_hits:
            byvideo.setdefault(str(h["video"]), []).append(
                {"q": " ".join(kws), "ts": h["start_ts"], "link": h["link"],
                 "snippet": h["text"][:80]})
        for vid, hs in byvideo.items():
            record_hits(cache, vid, hs)
    except Exception:
        pass

    if args.json:
        print(json.dumps(all_hits, ensure_ascii=False, indent=1))
    else:
        print(f"共 {len(all_hits)} 条命中（关键词 {kws}{' 任一' if args.any else ' 全部'}，"
              f"缓存 {len(videos)} 个视频）：\n")
        for i, h in enumerate(all_hits, 1):
            t = h["title"] or h["video"]
            print(f"{i}. [{t}]({h['link']})  {h['start_ts']}–{h['end_ts']}  (score {h['score']})")
            print(f"   {h['text']}\n")

    if args.consume:
        vids = list(dict.fromkeys(str(h["video"]) for h in all_hits))
        done = sum(1 for v in vids if consume(cache, v))
        print(f"[CONSUME] 已按\"查完即删\"清理 {done} 个视频的字幕正文"
              f"（台账与跳转链接永久保留，之后仍可 [INDEX HIT] 溯源）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
