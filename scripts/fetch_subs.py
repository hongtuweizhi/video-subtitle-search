#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fetch_subs.py — 光速抓取视频字幕（官方CC字幕 / AI自动字幕），不下载视频。

原理：字幕轨只是几十 KB 的文本元数据。用 yt-dlp 的 skip_download 直接拉字幕，
单个视频通常 1~3 秒。抓到的字幕统一清洗为 JSONL 缓存在 .video-subs/ 下，
配合 search_subs.py 做跨视频关键词检索与时间戳定位。

输入支持：
  视频    URL / BV号 / 11位YouTube ID / b23.tv 短链 / 分P链接(?p=N)
  搜索    ytsearch5:关键词   bilisearch5:关键词   （裸关键词默认走 bilisearch）

用法示例：
  python fetch_subs.py https://www.bilibili.com/video/BV1xx411c7mD
  python fetch_subs.py BV1GJ411x7h7 --cookies-from-browser edge   # B站AI字幕需登录态
  python fetch_subs.py "ytsearch3:transformer explained" --langs en
  python fetch_subs.py bilisearch5:强化学习 入门 --workers 5

退出码：0=至少抓到1个视频；1=全部失败；2=缺 yt-dlp。
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

BV_RE = re.compile(r"^BV[0-9A-Za-z]{8,12}$")
YT_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")
SEARCH_RE = re.compile(r"^(ytsearch|bilisearch)(\d+):(.+)$", re.I)
DEFAULT_LANGS = "ai-zh,ai-en,zh-Hans,zh-CN,zh,zh-Hant,en,ja,ko"
LANG_PRIORITY = ["ai-zh", "ai-en", "zh-Hans", "zh-CN", "zh", "zh-Hant", "zh-TW", "zh-HK", "en", "ja", "ko"]
SUB_EXTS = {"vtt", "srt", "json"}


def norm_input(s: str, default_engine: str, default_n: int) -> dict:
    s = s.strip()
    m = SEARCH_RE.match(s)
    if m:
        return {"type": "search", "engine": m.group(1).lower(), "n": int(m.group(2)), "query": m.group(3)}
    if BV_RE.match(s):
        return {"type": "video", "url": f"https://www.bilibili.com/video/{s}"}
    if YT_ID_RE.match(s):
        return {"type": "video", "url": f"https://www.youtube.com/watch?v={s}"}
    if "://" in s:
        return {"type": "video", "url": s}
    return {"type": "search", "engine": default_engine, "n": default_n, "query": s}


def id_from_url(url: str) -> str | None:
    """尽力从 URL 字符串直接提取视频ID（无网络），用于缓存命中跳过。"""
    m = re.search(r"(BV[0-9A-Za-z]{8,12})", url)
    if m:
        pid = re.search(r"[?&]p=(\d+)", url)
        return m.group(1) + (f"_p{pid.group(1)}" if pid and pid.group(1) != "1" else "")
    m = re.search(r"[?&]v=([A-Za-z0-9_-]{11})", url)
    if m:
        return m.group(1)
    m = re.search(r"youtu\.be/([A-Za-z0-9_-]{11})", url)
    if m:
        return m.group(1)
    m = re.search(r"shorts/([A-Za-z0-9_-]{11})", url)
    if m:
        return m.group(1)
    return None


# ---------------------------------------------------------------- 字幕解析

def _ts(sec_str: str) -> float:
    sec_str = sec_str.strip().replace(",", ".")
    parts = sec_str.split(":")
    if len(parts) == 3:
        return int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
    if len(parts) == 2:
        return int(parts[0]) * 60 + float(parts[1])
    return float(parts[0] or 0)


TAG_RE = re.compile(r"<[^>]+>")


def _clean(line: str) -> str:
    line = TAG_RE.sub("", line)
    line = line.replace("&nbsp;", " ").replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
    return line.strip()


def parse_vtt(text: str) -> list[dict]:
    cues, cur = [], None  # cur = [start, end, [lines]]
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            if cur and cur[2]:
                cues.append({"start": cur[0], "end": cur[1], "text": " ".join(cur[2])})
            cur = None
            continue
        if "-->" in line:
            a, b = line.split("-->", 1)
            cur = [_ts(a), _ts(b.split()[0] if b.split() else b), []]
            continue
        if line.startswith(("WEBVTT", "NOTE", "Kind:", "Language:", "STYLE", "Region:")):
            continue
        if cur is not None:
            t = _clean(line)
            if t:
                cur[2].append(t)
    if cur and cur[2]:
        cues.append({"start": cur[0], "end": cur[1], "text": " ".join(cur[2])})
    return cues


def parse_srt(text: str) -> list[dict]:
    cues = []
    for block in re.split(r"\n\s*\n", text):
        lines = [l for l in block.strip().splitlines() if l.strip()]
        if len(lines) < 2:
            continue
        tl = next((l for l in lines if "-->" in l), None)
        if not tl:
            continue
        a, b = tl.split("-->", 1)
        body = " ".join(_clean(l) for l in lines[lines.index(tl) + 1:])
        if body:
            cues.append({"start": _ts(a), "end": _ts(b), "text": body})
    return cues


def parse_bili_json(text: str) -> list[dict]:
    data = json.loads(text)
    body = data.get("body") if isinstance(data, dict) else None
    if not body and isinstance(data, list):
        body = data
    cues = []
    for item in body or []:
        c = item.get("content") or item.get("text") or ""
        if c:
            cues.append({"start": float(item.get("from") or item.get("start") or 0),
                         "end": float(item.get("to") or item.get("end") or 0), "text": c})
    return cues


def dedupe(cues: list[dict]) -> list[dict]:
    """去掉相邻重复；合并 YouTube 滚动字幕（后一条以前一条为前缀时保留更全的后条）。"""
    out: list[dict] = []
    for c in cues:
        t = c["text"].strip()
        if not t:
            continue
        if out and t == out[-1]["text"]:
            continue
        out.append({"start": c["start"], "end": c["end"], "text": t})
    res: list[dict] = []
    for c in out:
        if res and c["text"].startswith(res[-1]["text"]) and c["start"] - res[-1]["start"] < 8:
            res[-1] = c
        else:
            res.append(c)
    return res


def _lang_rank(lang: str) -> int:
    lang_l = lang.lower()
    for i, p in enumerate(LANG_PRIORITY):
        if lang_l.startswith(p.lower()):
            return i
    return len(LANG_PRIORITY)


# ---------------------------------------------------------------- 抓取

def build_opts(args, tmp_dir: Path, max_parts: int | None = None) -> dict:
    import yt_dlp  # noqa: 局部导入，缺依赖时报错友好
    opts = {
        "skip_download": True,
        "writesubtitles": True,
        "writeautomaticsub": True,
        "subtitleslangs": [x.strip() for x in args.langs.split(",") if x.strip()],
        "subtitlesformat": "vtt/srt/best",
        "outtmpl": {"default": str(tmp_dir / "%(id)s.%(ext)s")},
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "socket_timeout": 25,
        "retries": 1,
        "noplaylist": False,
    }
    if max_parts:
        opts["playlist_items"] = f"1:{max_parts}"
    if args.cookies_from_browser:
        opts["cookiesfrombrowser"] = (args.cookies_from_browser,)
    if args.proxy:
        opts["proxy"] = args.proxy
    return opts


def parse_sub_files(tmp_dir: Path, vid: str) -> tuple[list[dict], str] | None:
    """从临时目录挑出该视频的最好一条字幕轨并解析。"""
    files = [p for p in Path(tmp_dir).glob(vid + ".*") if p.suffix.lstrip(".").lower() in SUB_EXTS]
    if not files:
        return None
    def keyf(p: Path):
        stem_parts = p.stem.split(".")  # e.g. BVxxx.zh-Hans.vtt / BVxxx.ai-zh.vtt
        lang = stem_parts[1] if len(stem_parts) > 1 else ""
        is_ai = 0 if lang.lower().startswith("ai-") else 1  # AI 字幕优先（B站 ai-zh 等）
        return (is_ai, _lang_rank(lang))
    files.sort(key=keyf)
    p = files[0]
    _parts = p.stem.split(".")
    lang = _parts[1] if len(_parts) > 1 else "unknown"
    raw = p.read_text(encoding="utf-8", errors="replace")
    if p.suffix.lower() == ".vtt":
        cues = parse_vtt(raw)
    elif p.suffix.lower() == ".srt":
        cues = parse_srt(raw)
    else:
        cues = parse_bili_json(raw)
    return dedupe(cues), lang


def save_cache(cache_root: Path, vid: str, meta: dict, cues: list[dict]) -> Path:
    d = cache_root / vid
    d.mkdir(parents=True, exist_ok=True)
    (d / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    with (d / "subs.jsonl").open("w", encoding="utf-8") as f:
        for c in cues:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")
    try:  # 永久台账登记（查完即删后元数据/命中仍可溯源）
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from vsindex import upsert
        upsert(cache_root, meta)
    except Exception:
        pass
    return d


def fetch_one(url: str, args, tmp_dir: Path, cache_root: Path, source: str,
              max_parts: int | None = None) -> dict:
    """抓单个视频字幕并写缓存。返回结果记录。max_parts 限制多P/合集抓取的分P数。"""
    import yt_dlp
    vid_guess = id_from_url(url)
    if vid_guess and not args.refresh and (cache_root / vid_guess / "subs.jsonl").exists():
        return {"status": "SKIP", "url": url, "id": vid_guess, "reason": "已缓存(--refresh 可强制重抓)"}
    t0 = time.time()
    try:
        with yt_dlp.YoutubeDL(build_opts(args, tmp_dir, max_parts)) as ydl:
            info = ydl.extract_info(url, download=True)
    except Exception as e:
        return {"status": "MISS", "url": url, "reason": str(e).splitlines()[0][:220]}

    entries = info.get("entries") if info.get("_type") == "playlist" else [info]
    results = []
    for ent in entries or []:
        if not ent:
            continue
        vid = ent.get("id") or "unknown"
        cues_lang = parse_sub_files(tmp_dir, vid)
        meta = {
            "id": vid,
            "title": ent.get("title") or "",
            "uploader": ent.get("uploader") or ent.get("channel") or "",
            "duration": ent.get("duration") or 0,
            "webpage_url": ent.get("webpage_url") or url,
            "source_query": source,
            "fetched_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        }
        if not cues_lang or not cues_lang[0]:
            results.append({"status": "MISS", "url": meta["webpage_url"], "id": vid,
                            "title": meta["title"],
                            "reason": "无可用字幕轨（B站AI字幕需 --cookies-from-browser 登录态；或该视频无字幕）"})
            continue
        cues, lang = cues_lang
        meta["lang"] = lang
        meta["n_cues"] = len(cues)
        save_cache(cache_root, vid, meta, cues)
        # 清理该视频的临时字幕文件
        for p in Path(tmp_dir).glob(vid + ".*"):
            try:
                p.unlink()
            except OSError:
                pass
        results.append({"status": "OK", "id": vid, "title": meta["title"], "lang": lang,
                        "n": len(cues), "sec": round(time.time() - t0, 1),
                        "url": meta["webpage_url"]})
    return {"status": "MULTI", "url": url, "results": results} if len(results) != 1 else results[0]


def search_entries(engine: str, n: int, query: str, args) -> list[str]:
    """用 yt-dlp 的 flat 提取把 ytsearchN:/bilisearchN: 展开成视频 URL 列表。"""
    import yt_dlp
    opts = {"quiet": True, "no_warnings": True, "extract_flat": True,
            "skip_download": True, "socket_timeout": 25}
    if args.cookies_from_browser:
        opts["cookiesfrombrowser"] = (args.cookies_from_browser,)
    if args.proxy:
        opts["proxy"] = args.proxy
    prefix = f"{engine}{n}:{query}"
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(prefix, download=False)
    except Exception as e:
        print(f"[SEARCH-FAIL] {engine}{n}:{query} -> {str(e).splitlines()[0][:200]}", file=sys.stderr)
        print("             提示: B站搜索接口有风控(412/352)，通常需要 --cookies-from-browser；"
              "或让用户直接给 BV 号/URL。", file=sys.stderr)
        return []
    urls = []
    for e in (info or {}).get("entries") or []:
        if not e:
            continue
        u = e.get("url") or e.get("id") or ""
        if u and "://" not in u:
            u = f"https://www.bilibili.com/video/{u}" if engine == "bilisearch" \
                else f"https://www.youtube.com/watch?v={u}"
        if u:
            urls.append(u)
    return urls


def main() -> int:
    ap = argparse.ArgumentParser(description="光速抓取视频字幕(不下载视频)，缓存为可检索 JSONL")
    ap.add_argument("inputs", nargs="+", help="URL / BV号 / ytsearchN:词 / bilisearchN:词 / 裸关键词")
    ap.add_argument("--langs", default=DEFAULT_LANGS, help=f"字幕语言优先级(逗号分隔)，默认 {DEFAULT_LANGS}")
    ap.add_argument("--cookies-from-browser", default=None,
                    help="从浏览器取 cookie(edge/chrome/firefox/brave)——B站AI字幕必需")
    ap.add_argument("--proxy", default=None, help="代理，如 http://127.0.0.1:7890")
    ap.add_argument("--workers", type=int, default=4, help="并发数，默认 4")
    ap.add_argument("--engine", default="bilisearch", choices=["bilisearch", "ytsearch"],
                    help="裸关键词的默认搜索引擎，默认 bilisearch")
    ap.add_argument("--limit", type=int, default=5, help="裸关键词默认抓取条数，默认 5")
    ap.add_argument("--cache", default=".video-subs", help="缓存目录，默认 ./.video-subs")
    ap.add_argument("--max-parts", type=int, default=None,
                    help="多P/合集最多抓几个分P；不传=全部（搜索来源自动限 1）")
    ap.add_argument("--refresh", action="store_true", help="忽略缓存强制重抓")
    ap.add_argument("--wait", action="store_true",
                    help="不联网；轮询缓存等待篡改猴桥回传（配合 receiver.py 用，输入=视频ID/BV号）")
    ap.add_argument("--timeout", type=int, default=120, help="--wait 的最长等待秒数，默认 120")
    ap.add_argument("--json", action="store_true", help="结尾输出机器可读 JSON 汇总")
    args = ap.parse_args()

    cache_root = Path(args.cache)
    cache_root.mkdir(parents=True, exist_ok=True)

    # 三档模式开关：off = 插件关闭（auto/force 由 agent 层处理，脚本行为一致）
    mode_file = cache_root / "mode.json"
    if mode_file.exists():
        try:
            mode = json.loads(mode_file.read_text(encoding="utf-8")).get("mode", "auto")
        except json.JSONDecodeError:
            mode = "auto"
        if mode == "off":
            print("[MODE=OFF] 字幕搜索插件已关闭（/vsearch mode auto 可重新开启）")
            return 3

    # --wait 模式：轮询缓存等桥回传
    if args.wait:
        wanted = []
        for inp in args.inputs:
            vid = id_from_url(inp) or (inp.strip() if BV_RE.match(inp.strip()) else None)
            if vid:
                wanted.append(vid)
        if not wanted:
            print("[ERROR] --wait 需要 BV号/视频ID/URL 输入", file=sys.stderr)
            return 2
        t0 = time.time()
        pending = set(wanted)
        while pending and time.time() - t0 < args.timeout:
            done = {v for v in pending if any(cache_root.glob(v + "*"))}
            pending -= done
            if pending:
                time.sleep(2)
        for v in wanted:
            if v not in pending:
                print(f"[OK]   {v}  桥已回传并写入缓存")
            else:
                print(f"[MISS] {v}  等待 {args.timeout}s 未回传（确认 receiver.py 在跑、"
                      f"篡改猴已装、且页面右下角角标无报错）")
        return 0 if not pending else 1

    try:
        import yt_dlp  # noqa: F401
    except ImportError:
        print("[ERROR] 缺少 yt-dlp：请运行  pip install -U yt-dlp", file=sys.stderr)
        return 2

    tmp_dir = cache_root / "_tmp"
    tmp_dir.mkdir(exist_ok=True)

    tasks: list[tuple[str, str, int | None]] = []  # (url, source, max_parts)
    for inp in args.inputs:
        spec = norm_input(inp, args.engine, args.limit)
        if spec["type"] == "video":
            tasks.append((spec["url"], inp, args.max_parts))
        else:
            urls = search_entries(spec["engine"], spec["n"], spec["query"], args)
            print(f"[SEARCH] {spec['engine']}{spec['n']}:{spec['query']} -> {len(urls)} 个视频(每个默认只抓P1, 全系列加 --max-parts)")
            tasks.extend((u, inp, args.max_parts or 1) for u in urls)

    if not tasks:
        print("[WARN] 没有得到任何视频")
        return 1
    args.workers = max(1, min(args.workers, 8))

    records = []
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(fetch_one, u, args, tmp_dir, cache_root, src, mp): u
                for u, src, mp in tasks}
        for fut, u in futs.items():
            try:
                records.append(fut.result(timeout=150))
            except FutureTimeout:
                records.append({"status": "MISS", "url": u, "reason": "超时(150s)"})
            except Exception as e:  # 线程内意外异常兜底
                records.append({"status": "MISS", "url": u, "reason": f"内部错误: {e}"})

    ok = miss = skip = 0
    flat: list[dict] = []
    for r in records:
        for item in (r.get("results") if r.get("status") == "MULTI" else [r]):
            flat.append(item)
            if item["status"] == "OK":
                ok += 1
                print(f"[OK]   {item['id']}  {item.get('title','')[:60]}  "
                      f"lang={item.get('lang')} 行数={item.get('n')} 用时={item.get('sec')}s")
            elif item["status"] == "SKIP":
                skip += 1
                print(f"[SKIP] {item.get('id')}  {item.get('reason')}")
            else:
                miss += 1
                print(f"[MISS] {item.get('url', item.get('id',''))}\n       原因: {item.get('reason')}")
    print(f"\n[SUMMARY] 成功 {ok} · 跳过(已缓存) {skip} · 失败 {miss} · 缓存目录: {cache_root.resolve()}")
    if args.json:
        print("JSON " + json.dumps({"ok": ok, "skip": skip, "miss": miss, "items": flat},
                                   ensure_ascii=False))
    return 0 if ok or skip else 1


if __name__ == "__main__":
    sys.exit(main())
