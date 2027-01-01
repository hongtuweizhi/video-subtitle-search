#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""vsindex.py — 字幕索引台账（防幻觉的永久层）。

设计：字幕正文是临时文件（查完即删），index.jsonl 是永久台账：
每个视频一行 {id,title,uploader,webpage_url,duration,lang,n_cues,fetched_at,
deleted_at,hits:[{q,ts,link,snippet}]}。正文删除后，历史命中与跳转链接仍在，
检索与引用永远可溯源，不会出现"AI 声称看过但其实没有"的幻觉。

供 fetch_subs.py / receiver.py / search_subs.py 复用：
  from vsindex import upsert, record_hits, consume, load_index
"""
from __future__ import annotations

import json
import time
from pathlib import Path

MAX_HITS_PER_VIDEO = 20  # 每视频保留最近 N 条命中记录


def _index_path(cache_root: Path) -> Path:
    return Path(cache_root) / "index.jsonl"


def _load(cache_root: Path) -> list[dict]:
    p = _index_path(cache_root)
    if not p.exists():
        return []
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out


def _save(cache_root: Path, rows: list[dict]) -> None:
    Path(cache_root).mkdir(parents=True, exist_ok=True)
    with _index_path(cache_root).open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def upsert(cache_root, meta: dict) -> None:
    """fetch/回传成功后登记或刷新台账（正文在位 → deleted_at=None）。"""
    cache_root = Path(cache_root)
    rows = _load(cache_root)
    entry = {
        "id": meta.get("id"), "title": meta.get("title", ""),
        "uploader": meta.get("uploader", ""), "duration": meta.get("duration", 0),
        "webpage_url": meta.get("webpage_url", ""), "lang": meta.get("lang", ""),
        "n_cues": meta.get("n_cues", 0), "fetched_at": meta.get("fetched_at", ""),
        "deleted_at": None, "hits": [],
    }
    for i, r in enumerate(rows):
        if r.get("id") == entry["id"]:
            entry["hits"] = r.get("hits", [])  # 保留历史命中
            rows[i] = entry
            break
    else:
        rows.append(entry)
    _save(cache_root, rows)


def record_hits(cache_root, vid: str, hits: list[dict]) -> None:
    """把本次检索命中（带时间戳链接）记入台账。hits: [{q,ts,link,snippet}]"""
    if not hits:
        return
    cache_root = Path(cache_root)
    rows = _load(cache_root)
    for r in rows:
        if r.get("id") == vid:
            merged = r.get("hits", []) + hits
            r["hits"] = merged[-MAX_HITS_PER_VIDEO:]
            break
    else:  # 正文从未在本地（理论上少见）：补一条最小台账
        rows.append({"id": vid, "title": "", "uploader": "", "duration": 0,
                     "webpage_url": f"https://www.bilibili.com/video/{vid}"
                     if str(vid).upper().startswith("BV") else "",
                     "lang": "", "n_cues": 0, "fetched_at": "",
                     "deleted_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                     "hits": hits[-MAX_HITS_PER_VIDEO:]})
    _save(cache_root, rows)


def consume(cache_root, vid: str) -> bool:
    """查完即删：删该视频字幕正文目录，台账标记 deleted_at（保留命中历史）。"""
    cache_root = Path(cache_root)
    removed = False
    for d in Path(cache_root).glob(str(vid) + "*"):
        if d.is_dir() and d.name != "_tmp":
            import shutil
            shutil.rmtree(d, ignore_errors=True)
            removed = True
    rows = _load(cache_root)
    for r in rows:
        if str(r.get("id")) == str(vid) or str(r.get("id")).startswith(str(vid)):
            r["deleted_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    _save(cache_root, rows)
    return removed


def load_index(cache_root):
    return _load(Path(cache_root))
