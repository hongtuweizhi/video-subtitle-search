#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""rank.py — 候选视频打分排序器（纯本地计算，零网络请求，零额外依赖）。

干什么用：搜索展开后（bilisearch10:/ytsearch10: 得到 N 个候选），先打分再只抓头部，
实现"时效问题→新视频优先；原理问题→大UP高播放老视频优先"的读取策略。

四维评分（权重占比由 --profile 问题类型决定）：
  F 新鲜度 = 0.5^(距今天数/半衰期)          无日期信息时取中性值 0.5
  P 热度   = min(1, log10(播放量+1)/6)      无播放量字段(YouTube搜索)取中性 0.5 并提示
  A 权威度 = UP主含官方/大学/教育等关键词→0.85，否则 0.4
  Q 相关度 = 标题+UP主对查询词的字符命中占比

score = 100 × (wf·F + wp·P + wa·A + wq·Q)

输入：候选 JSON（stdin 或 --file），数组每项：
  {"title":..., "uploader":..., "view_count":..., "upload_date":"YYYYMMDD"|"YYYY-MM-DD",
   "duration":..., "webpage_url":..., "id":...}   缺的字段自动降级

用法：
  cat candidates.json | python rank.py --query "强化学习 最新进展" --profile 时效 --top 3
  python rank.py --file c.json --query "什么是梯度下降" --profile 原理 --json
  python rank.py --file c.json --query "xxx" --profile 默认 --weights '{"F":0.4,"P":0.1,"A":0.1,"Q":0.4}'
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from datetime import datetime, timezone

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

# 问题类型 → (权重占比, 新鲜度半衰期天数)
PROFILES = {
    "时效": ({"F": 0.5, "P": 0.15, "A": 0.15, "Q": 0.2}, 30),
    "原理": ({"F": 0.05, "P": 0.3, "A": 0.35, "Q": 0.3}, 1095),
    "实操": ({"F": 0.2, "P": 0.25, "A": 0.15, "Q": 0.4}, 365),
    "对比": ({"F": 0.15, "P": 0.25, "A": 0.2, "Q": 0.4}, 365),
    "默认": ({"F": 0.25, "P": 0.25, "A": 0.2, "Q": 0.3}, 730),
}
OFFICIAL_KW = ("官方", "官方号", "大学", "学院", "出版社", "央视", "教育", "MOOC",
               "课程", "研究院", "实验室", "Lab", "University", "Channel", "公开课")
YEAR_RE = re.compile(r"(19|20)\d{2}")


def parse_date(item: dict) -> float | None:
    """尽量拿到发布时间戳；拿不到返回 None。"""
    d = item.get("upload_date")
    if d:
        s = str(d).replace("-", "")
        try:
            return datetime.strptime(s[:8], "%Y%m%d").replace(tzinfo=timezone.utc).timestamp()
        except ValueError:
            pass
    m = YEAR_RE.search(item.get("title") or "")
    if m:  # 标题里有年份 → 估作该年年末
        y = int(m.group(0))
        if 1990 <= y <= time.gmtime().tm_year:
            return datetime(y, 12, 31, tzinfo=timezone.utc).timestamp()
    return None


def freshness(item: dict, halflife_days: float) -> tuple[float, str]:
    ts = parse_date(item)
    if ts is None:
        return 0.5, "无日期,取中性"
    days = max(0.0, (time.time() - ts) / 86400)
    return 0.5 ** (days / halflife_days), f"{int(days)}天前"


def popularity(item: dict) -> tuple[float, str]:
    vc = item.get("view_count")
    if not vc:  # None 或 0 都算缺（YouTube 搜索 flat 无此字段）
        return 0.5, "无播放量,取中性"
    return min(1.0, __import__("math").log10(int(vc) + 1) / 6), f"{int(vc):,}"


def authority(item: dict) -> float:
    up = (item.get("uploader") or item.get("channel") or "")
    return 0.85 if any(k.lower() in up.lower() for k in OFFICIAL_KW) else 0.4


def relevance(item: dict, kws: list[str]) -> float:
    text = ((item.get("title") or "") + " " + (item.get("uploader") or "")).lower()
    total = sum(len(k) for k in kws) or 1
    hit = sum(len(k) for k in kws if k.lower() in text)
    return hit / total


def main() -> int:
    ap = argparse.ArgumentParser(description="候选视频打分排序（纯本地）")
    ap.add_argument("--query", required=True, help="用户查询原词（算相关度用）")
    ap.add_argument("--profile", default="默认", choices=list(PROFILES), help="问题类型")
    ap.add_argument("--file", default=None, help="候选 JSON 文件；不传则读 stdin")
    ap.add_argument("--top", type=int, default=10)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--weights", default=None, help='覆盖权重,如 {"F":0.4,"P":0.1,"A":0.1,"Q":0.4}')
    args = ap.parse_args()

    raw = open(args.file, encoding="utf-8").read() if args.file else sys.stdin.read()
    try:
        items = json.loads(raw)
        items = items if isinstance(items, list) else items.get("items", [])
    except json.JSONDecodeError:
        print("[ERROR] 候选 JSON 解析失败", file=sys.stderr)
        return 2

    weights, halflife = PROFILES[args.profile]
    if args.weights:
        weights = {**weights, **json.loads(args.weights)}

    kws = [k for k in re.split(r"\s+", args.query.strip()) if k]
    out = []
    for it in items:
        f, f_note = freshness(it, halflife)
        p, p_note = popularity(it)
        a = authority(it)
        q = relevance(it, kws)
        score = 100 * (weights["F"] * f + weights["P"] * p + weights["A"] * a + weights["Q"] * q)
        out.append({"score": round(score, 1), "url": it.get("webpage_url") or it.get("url") or "",
                    "id": it.get("id") or "", "title": it.get("title") or "",
                    "uploader": it.get("uploader") or it.get("channel") or "",
                    "breakdown": {"F": round(f, 2), "P": round(p, 2), "A": a, "Q": round(q, 2)},
                    "notes": [f"新鲜度:{f_note}", f"热度:{p_note}"]})
    out.sort(key=lambda x: -x["score"])
    out = out[: args.top]

    if args.json:
        print(json.dumps({"profile": args.profile, "weights": weights, "items": out}, ensure_ascii=False))
        return 0

    print(f"[RANK] profile={args.profile} 权重={weights} · 共 {len(items)} 个候选，显示前 {len(out)}：\n")
    for i, r in enumerate(out, 1):
        b = r["breakdown"]
        print(f"{i}. [{r['score']}] {r['title'][:52]}  — {r['uploader']}")
        print(f"   F新{b['F']} P热{b['P']} A权{b['A']} Q关{b['Q']}  ({'; '.join(r['notes'])})")
        if r["url"]:
            print(f"   {r['url']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
