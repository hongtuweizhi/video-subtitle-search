#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""search_videos.py — 概念/主题 → B站候选视频列表 → candidates.json（给 rank.py 打分）

yt-dlp 的 bilisearch 提取器偶尔被 B站 412 风控拦截；这里直接调 B站公开搜索接口
（api.bilibili.com/x/web-interface/search/type，带 UA/Referer），把结果清洗成
rank.py 能吃的 candidates.json。

用法：
  python search_videos.py "土豆姐 AI编程 提示词" [--top 20] [--out candidates.json]
  python search_videos.py "关键词" --page 2          # 翻页（每页 20 条）
  python search_videos.py "关键词" --json            # 只打印 JSON，不写文件

输出 candidates.json 字段（与 rank.py 对应）：
  id / aid / title / uploader / view_count / duration / upload_date / webpage_url / description

退出码：0 成功；1 失败（风控/网络）
"""
from __future__ import annotations

import argparse
import html as htmllib
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
TAG_RE = re.compile(r"<[^>]+>")


def clean(s: str) -> str:
    return htmllib.unescape(TAG_RE.sub("", s or "")).strip()


def parse_duration(s) -> int:
    if isinstance(s, (int, float)):
        return int(s)
    sec = 0
    for part in str(s).split(":"):
        try:
            sec = sec * 60 + int(part)
        except ValueError:
            pass
    return sec


def search_page(query: str, page: int = 1) -> list[dict]:
    qs = urllib.parse.urlencode({"search_type": "video", "keyword": query, "page": page})
    url = "https://api.bilibili.com/x/web-interface/search/type?" + qs
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Referer": "https://search.bilibili.com/",
    })
    with urllib.request.urlopen(req, timeout=20) as r:
        j = json.loads(r.read().decode("utf-8", errors="replace"))
    code = j.get("code")
    if code != 0:
        raise RuntimeError(f"B站搜索接口 code={code} message={j.get('message')}")
    return (j.get("data") or {}).get("result") or []


def to_candidate(r: dict) -> dict | None:
    if r.get("type") != "video" or not r.get("bvid"):
        return None
    return {
        "id": r.get("bvid"),
        "aid": r.get("id"),
        "title": clean(r.get("title") or ""),
        "uploader": r.get("author") or "",
        "view_count": int(r.get("play") or 0),
        "duration": parse_duration(r.get("duration")),
        "upload_date": time.strftime("%Y%m%d", time.localtime(r.get("pubdate") or 0)),
        "webpage_url": f"https://www.bilibili.com/video/{r.get('bvid')}",
        "description": clean(r.get("description") or "")[:120],
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="B站视频搜索 → candidates.json（配合 rank.py）")
    ap.add_argument("query", help="搜索词（概念/主题/原问题）")
    ap.add_argument("--top", type=int, default=20, help="最多保留几条（默认 20）")
    ap.add_argument("--page", type=int, default=1, help="结果页码（默认 1）")
    ap.add_argument("--out", default="candidates.json", help="输出文件（默认 candidates.json）")
    ap.add_argument("--json", action="store_true", help="只输出 JSON 到 stdout，不写文件")
    args = ap.parse_args()

    try:
        results = search_page(args.query, args.page)
    except urllib.error.HTTPError as e:
        print(f"[SEARCH] 失败：B站搜索被风控 HTTP {e.code}。等几秒重试，或换同义关键词/改用 BV/链接。",
              file=sys.stderr)
        return 1
    except Exception as e:
        print(f"[SEARCH] 失败：{type(e).__name__}: {e}", file=sys.stderr)
        return 1

    items = [c for c in (to_candidate(r) for r in results) if c]
    # 去重（同 bvid）
    seen, uniq = set(), []
    for it in items:
        if it["id"] in seen:
            continue
        seen.add(it["id"])
        uniq.append(it)
    uniq.sort(key=lambda x: -x["view_count"])
    uniq = uniq[: args.top]

    if args.json:
        print(json.dumps(uniq, ensure_ascii=False, indent=1))
        return 0

    Path(args.out).write_text(json.dumps(uniq, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"[SEARCH] {args.query!r} -> {len(uniq)} 条候选，写入 {args.out}（按播放量粗排）\n")
    for i, it in enumerate(uniq, 1):
        print(f"{i:2d}. {it['id']} | {it['title'][:46]} | {it['uploader']} | "
              f"播放 {it['view_count']} | {it['upload_date']} | {it['duration']}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
