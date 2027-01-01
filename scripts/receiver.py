#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""receiver.py — 篡改猴脚本的本地字幕接收器（桥的另一半）。

篡改猴脚本在 B 站视频页抓到字幕后 POST 到这里，本接收器把字幕写进
.video-subs/ 缓存（格式与 fetch_subs.py 完全一致），search_subs.py 即可检索。
只监听 127.0.0.1，不对外网开放。

用法：
  python receiver.py                    # 默认端口 17325，缓存 ./.video-subs
  python receiver.py --port 17325 --cache .video-subs
（Ctrl+C 停止；配合篡改猴脚本 bilibili-sub-catcher.user.js 使用）

接口：
  GET  /ping  → {"ok":true}              # 健康检查
  POST /subs  ← 字幕负载                 # 篡改猴回传
负载格式：
  {"bvid":"BV1xx","page":1,"title":"...","uploader":"...","duration":123,
   "subtitles":[{"lan":"ai-zh","cues":[{"start":1.2,"end":3.4,"text":"..."}]}]}
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

LANG_PRIORITY = ["ai-zh", "ai-en", "zh-Hans", "zh-CN", "zh", "en", "ja", "ko"]
SAFE = re.compile(r"[^A-Za-z0-9_.-]")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from vsindex import upsert  # noqa: E402  永久台账登记


def lang_rank(lan: str) -> int:
    """选轨优先级：AI 字幕（语音识别）> 人工/CC 字幕（常有广告、简介或与音频无关）。

    0 ai-中文 | 1 ai-英文 | 2 其他 ai | 3 人工中文 | 4 人工英文 | 5 其他
    """
    l = (lan or "").lower()
    ai = l.startswith("ai-") or l == "ai"
    zh = any(k in l for k in ("zh", "chs", "hans", "hant"))
    en = "en" in l.split("-")
    if ai and zh:
        return 0
    if ai and en:
        return 1
    if ai:
        return 2
    if zh:
        return 3
    if en:
        return 4
    return 5


def save_payload(payload: dict, cache_root: Path) -> dict:
    bvid = SAFE.sub("_", payload.get("bvid") or "unknown")
    page = payload.get("page") or 1
    vid = bvid if int(page) <= 1 else f"{bvid}_p{int(page)}"
    subs = payload.get("subtitles") or []
    if not subs:
        return {"ok": False, "error": "负载中没有字幕"}
    # 选轨：优先 AI 字幕（人工/CC 常是广告或无关文本），且残轨（只有几行）不参与
    # 规则：先过滤出「内容量足够」的轨道，再按 AI 优先的语言优先级挑第一条
    def _cue_n(s):
        return len(s.get("cues") or [])
    subs_sorted = sorted(subs, key=lambda s: lang_rank(s.get("lan") or ""))
    usable = [s for s in subs_sorted if _cue_n(s) > 0]
    if not usable:
        return {"ok": False, "error": "所有字幕轨为空"}
    max_n = max(_cue_n(s) for s in usable)
    solid = [s for s in usable if _cue_n(s) >= max(3, max_n * 0.2)]
    best = solid[0] if solid else max(usable, key=_cue_n)
    cues = best.get("cues") or []
    d = cache_root / vid
    d.mkdir(parents=True, exist_ok=True)
    meta = {
        "id": vid,
        "title": payload.get("title") or "",
        "uploader": payload.get("uploader") or "",
        "duration": payload.get("duration") or 0,
        "webpage_url": f"https://www.bilibili.com/video/{bvid}" + (f"?p={page}" if int(page) > 1 else ""),
        "lang": best.get("lan") or "unknown",
        "langs": [s.get("lan") for s in subs_sorted],
        "n_cues": len(cues),
        "source": "tampermonkey-bridge",
        "fetched_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    (d / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    with (d / "subs.jsonl").open("w", encoding="utf-8") as f:
        for c in cues:
            f.write(json.dumps({"start": float(c.get("start") or 0),
                                "end": float(c.get("end") or 0),
                                "text": (c.get("text") or "").strip()}, ensure_ascii=False) + "\n")
    # 其余语言不落盘（防多语言冗余；需要其他语言时对视频重传或改用 yt-dlp 路线）。
    upsert(cache_root, meta)  # 永久台账：正文即使之后"查完即删"，元数据与命中仍可溯源
    return {"ok": True, "id": vid, "lang": meta["lang"], "n_cues": len(cues),
            "langs": meta["langs"], "path": str(d.resolve())}


class Handler(BaseHTTPRequestHandler):
    cache_root: Path = Path(".video-subs")  # 类属性，main 里注入

    def _send(self, obj: dict, code: int = 200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.startswith("/ping"):
            self._send({"ok": True, "ts": time.time()})
        else:
            self._send({"ok": False, "error": "not found"}, 404)

    def do_POST(self):
        if not self.path.startswith("/subs"):
            self._send({"ok": False, "error": "not found"}, 404)
            return
        try:
            n = int(self.headers.get("Content-Length") or 0)
            payload = json.loads(self.rfile.read(n).decode("utf-8"))
            result = save_payload(payload, self.cache_root)
        except Exception as e:
            result = {"ok": False, "error": f"{type(e).__name__}: {e}"}
        self._send(result, 200 if result.get("ok") else 400)
        tag = "RECV" if result.get("ok") else "FAIL"
        who = result.get("id") or payload.get("bvid", "?")
        print(f"[{tag}] {who} lang={result.get('lang')} 行数={result.get('n_cues')} -> {result.get('error') or ''}")

    def log_message(self, *args):  # 关掉默认访问日志，保留自己的 RECV 日志
        pass


def main() -> int:
    ap = argparse.ArgumentParser(description="篡改猴字幕回传接收器(仅监听127.0.0.1)")
    ap.add_argument("--port", type=int, default=17325)
    ap.add_argument("--cache", default=".video-subs")
    args = ap.parse_args()
    Handler.cache_root = Path(args.cache)
    Handler.cache_root.mkdir(parents=True, exist_ok=True)
    srv = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"[BRIDGE] 接收器已启动 http://127.0.0.1:{args.port}  (Ctrl+C 停止)")
    print(f"[BRIDGE] 缓存目录: {Handler.cache_root.resolve()}")
    print("[BRIDGE] 等待篡改猴脚本回传…（在浏览器打开B站视频页即自动抓取）")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\n[BRIDGE] 已停止")
    return 0


if __name__ == "__main__":
    sys.exit(main())
