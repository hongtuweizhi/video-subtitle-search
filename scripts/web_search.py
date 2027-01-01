#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""web_search.py — 全网文本搜索（免 API key，不局限 B站）

给「概念/主题」补全网文字信息：先用 360 搜索（www.so.com）解析标题/链接/摘要，
失败或 0 结果时自动降级到 Bing RSS（cn.bing.com/search?format=rss）。

用法：
  python web_search.py "土豆姐 AI 编程 提示词" [--top 8]
  python web_search.py "关键词" --engine 360|bing
  python web_search.py "关键词" --json
  python web_search.py "关键词" --fetch 2      # 顺带抓前 2 条网页正文开头

--json 输出数组：[{title,url,snippet,engine[,page_text]}]

退出码：0 有结果；1 全部引擎失败或无结果
"""
from __future__ import annotations

import argparse
import html as htmllib
import json
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
TAG_RE = re.compile(r"<[^>]+>")
WS_RE = re.compile(r"\s+")


def clean(s: str) -> str:
    return WS_RE.sub(" ", htmllib.unescape(TAG_RE.sub(" ", s or ""))).strip()


def _get(url: str, timeout: int = 20) -> bytes:
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Accept-Language": "zh-CN,zh;q=0.9",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    })
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


# ---------------- 360 搜索 ----------------
def search_360(query: str, top: int = 8) -> list[dict]:
    url = "https://www.so.com/s?q=" + urllib.parse.quote(query)
    page = _get(url).decode("utf-8", errors="ignore")
    blocks = re.findall(r'<li[^>]*class="res-list[^"]*"[^>]*>.*?</li>', page, re.S)
    out: list[dict] = []
    for b in blocks:
        m = re.search(r'<h3[^>]*>.*?<a[^>]*data-mdurl="([^"]+)"[^>]*>(.*?)</a>', b, re.S)
        if not m:
            continue
        link = htmllib.unescape(m.group(1)).strip()
        title = clean(m.group(2))
        sm = re.search(r'<p[^>]*class="res-desc"[^>]*>(.*?)</p>', b, re.S)
        snippet = clean(sm.group(1)) if sm else ""
        if not title or not link.startswith("http"):
            continue
        out.append({"title": title[:120], "url": link, "snippet": snippet[:300], "engine": "360"})
        if len(out) >= top:
            break
    return out


# ---------------- Bing RSS（兜底） ----------------
def search_bing(query: str, top: int = 8) -> list[dict]:
    url = "https://cn.bing.com/search?format=rss&q=" + urllib.parse.quote(query)
    data = _get(url).decode("utf-8", errors="ignore")
    root = ET.fromstring(data)
    out: list[dict] = []
    for item in root.iter("item"):
        title = clean(item.findtext("title") or "")
        link = (item.findtext("link") or "").strip()
        desc = clean(item.findtext("description") or "")
        if title and link.startswith("http"):
            out.append({"title": title[:120], "url": link, "snippet": desc[:300], "engine": "bing"})
        if len(out) >= top:
            break
    return out


# ---------------- 可选：抓网页开头正文 ----------------
def fetch_text(url: str, limit: int = 700, timeout: int = 10) -> str:
    try:
        raw = _get(url, timeout=timeout)
    except Exception:
        return ""
    text = None
    for enc in ("utf-8", "gb18030", "latin-1"):
        try:
            text = raw.decode(enc)
            break
        except Exception:
            continue
    if not text:
        return ""
    text = re.sub(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>", " ", text)
    text = re.sub(r"(?is)<[^>]+>", " ", text)
    text = WS_RE.sub(" ", htmllib.unescape(text)).strip()
    return text[:limit]


def main() -> int:
    ap = argparse.ArgumentParser(description="全网文本搜索（360 主用 / Bing RSS 兜底）")
    ap.add_argument("query", help="搜索词")
    ap.add_argument("--top", type=int, default=8, help="返回条数（默认 8）")
    ap.add_argument("--engine", choices=["auto", "360", "bing"], default="auto")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    ap.add_argument("--fetch", type=int, default=0, help="顺带抓前 N 条网页正文开头")
    args = ap.parse_args()

    engines = ["360", "bing"] if args.engine == "auto" else [args.engine]
    results: list[dict] = []
    used = ""
    for eng in engines:
        try:
            got = search_360(args.query, args.top) if eng == "360" else search_bing(args.query, args.top)
        except Exception as e:
            print(f"[WEB] {eng} 失败: {type(e).__name__}: {e}", file=sys.stderr)
            got = []
        if got:
            results, used = got, eng
            break

    if not results:
        print("[WEB] 全网搜索无结果（引擎都失败或被限流）。可换关键词或稍后再试。", file=sys.stderr)
        return 1

    # 去重
    seen, uniq = set(), []
    for r in results:
        if r["url"] in seen:
            continue
        seen.add(r["url"])
        uniq.append(r)
    results = uniq[: args.top]

    if args.fetch > 0:
        for r in results[: args.fetch]:
            r["page_text"] = fetch_text(r["url"])

    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=1))
        return 0

    print(f"[WEB] 全网文本检索：{args.query!r}  ({used}, {len(results)} 条)\n")
    for i, r in enumerate(results, 1):
        print(f"{i}. {r['title']}")
        print(f"   {r['url']}")
        if r["snippet"]:
            print(f"   {r['snippet']}")
        if r.get("page_text"):
            print(f"   正文: {r['page_text']}")
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
