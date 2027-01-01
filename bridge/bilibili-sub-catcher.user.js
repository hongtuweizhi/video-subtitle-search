// ==UserScript==
// @name         B站字幕回传桥 (video-subtitle-search)
// @namespace    vsearch-bridge
// @version      0.2.0
// @description  在B站视频页抓取 AI字幕/CC字幕，回传本地接收器(127.0.0.1:17325)。右下角有 开/关 按钮；带 vs_auto=1 打开的页面抓完自动关闭标签。
// @author       hongtuweizhi
// @match        https://www.bilibili.com/video/*
// @match        https://www.bilibili.com/medialist/play/*
// @run-at       document-idle
// @connect      127.0.0.1
// @grant        GM_xmlhttpRequest
// @grant        GM_getValue
// @grant        GM_setValue
// @grant        unsafeWindow
// @grant        window.close
// ==/UserScript==

/* 工作流程:
   1. 读取页面 __INITIAL_STATE__ 的 aid/bvid/cid/标题/UP主 (支持分P ?p=N)
   2. 调 /x/player/v2 取字幕列表(无签名,优先), 失败则用 wbi 签名调 /x/player/wbi/v2
   3. 拉取每个字幕 JSON (ai-zh / zh-Hans / en ...) —— 选轨交给 receiver.py（AI 字幕优先）
   4. POST http://127.0.0.1:17325/subs 回传 -> receiver.py 写入 .video-subs/ 缓存
   5. 右下角：开关按钮（字幕桥：开/关，持久保存）+ 状态角标；分P切换/换视频自动重跑
   6. 带 ?vs_auto=1 打开的任务页（agent 用）：无视开关强制抓取，成功后自动关闭标签 */

(function () {
  "use strict";
  const PORT = 17325;
  const POLL_MS = 1500;
  const KEY_ON = "vsearch_bridge_on";
  const AUTO = new URLSearchParams(location.search).get("vs_auto") === "1";

  /* ---------------- MD5 (经典公开实现, 用于 wbi 签名) ---------------- */
  /* RFC-1321 循环式实现(已对照参考向量验证) */
  function md5_block(state, X) {
    const S = [7,12,17,22,7,12,17,22,7,12,17,22,7,12,17,22,
               5,9,14,20,5,9,14,20,5,9,14,20,5,9,14,20,
               4,11,16,23,4,11,16,23,4,11,16,23,4,11,16,23,
               6,10,15,21,6,10,15,21,6,10,15,21,6,10,15,21];
    const K = []; for (let i = 0; i < 64; i++) K[i] = Math.floor(Math.abs(Math.sin(i + 1)) * 4294967296) | 0;
    let a = state[0], b = state[1], c = state[2], d = state[3];
    const add = (u, v) => (((u + v) & 0xFFFFFFFF) | 0);
    const rol = (n, s) => (n << s) | (n >>> (32 - s));
    for (let j = 0; j < 64; j++) {
      let f, g;
      if (j < 16)      { f = (b & c) | (~b & d);  g = j; }
      else if (j < 32) { f = (d & b) | (~d & c);  g = (5 * j + 1) % 16; }
      else if (j < 48) { f = b ^ c ^ d;           g = (3 * j + 5) % 16; }
      else             { f = c ^ (b | ~d);        g = (7 * j) % 16; }
      const tmp = add(add(a, f | 0), add(K[j], X[g]) | 0);
      const t = d; d = c; c = b; a = t;
      b = add(b, rol(tmp, S[j]));
    }
    return [add(a, state[0]), add(b, state[1]), add(c, state[2]), add(d, state[3])];
  }
  function binl_md5(x, len) {
    x[len >> 5] |= 0x80 << (len % 32); x[(((len + 64) >>> 9) << 4) + 14] = len;
    let state = [1732584193, -271733879, -1732584194, 271733878];
    for (let i = 0; i < x.length; i += 16) state = md5_block(state, x.slice(i, i + 16));
    return state;
  }
  function binl2hex(binl) {
    let hex = "";
    for (let i = 0; i < binl.length * 32; i += 8) hex += ((binl[i >> 5] >>> (i % 32)) & 0xFF).toString(16).padStart(2, "0");
    return hex;
  }
  function md5(s) {
    const utf8 = unescape(encodeURIComponent(s));
    const n = utf8.length;
    const words = [];
    for (let i = 0; i < n; i++) words[i >> 2] = (words[i >> 2] || 0) | (utf8.charCodeAt(i) << ((i % 4) * 8));
    // 预清零填充区（稀疏槽位 undefined 会污染哈希计算）
    for (let i = 0; i < (((n + 64) >>> 9) + 1) * 16; i++) words[i] |= 0;
    const out = binl_md5(words, n * 8);
    return binl2hex(out);
  }

  /* ---------------- wbi 签名 ----------------
     MIXIN_TAB 与签名流程参考自 bilibili-API-collect 公开文档
     (https://github.com/SocialSisterYi/bilibili-API-collect, CC BY-NC 4.0 非商业)。
     该部分仅作学习/非商业参考，其许可为 CC BY-NC 4.0；本文件其余部分为本项目原创(MIT)。
     注意：优先走无签名的 /x/player/v2，仅在失败时才回退到这里。 */
  const MIXIN_TAB = [46,47,18,2,53,8,23,32,15,50,10,31,58,3,45,35,27,43,5,49,33,9,42,19,29,28,14,39,12,38,41,13,37,48,7,16,24,55,40,61,26,17,0,1,60,51,30,4,22,25,54,21,56,59,6,63,57,62,11,36,20,34,44,52];
  let mixinKeyCache = null;
  async function getMixinKey() {
    if (mixinKeyCache) return mixinKeyCache;
    const r = await fetch("https://api.bilibili.com/x/web-interface/nav", { credentials: "include" });
    const j = await r.json();
    const img = (j.data.wbi_img.img_url.split("/").pop() || "").split(".")[0];
    const sub = (j.data.wbi_img.sub_url.split("/").pop() || "").split(".")[0];
    let s = img + sub, key = "";
    for (const i of MIXIN_TAB) key += s[i] ?? "";
    mixinKeyCache = key.slice(0, 32);
    return mixinKeyCache;
  }
  function signWbiQuery(params, mixinKey) {
    const wts = Math.floor(Date.now() / 1000);
    const p = { ...params, wts };
    const q = Object.keys(p).sort()
      .map(k => encodeURIComponent(k) + "=" + encodeURIComponent(String(p[k]).replace(/[!'()*]/g, "")))
      .join("&");
    return q + "&w_rid=" + md5(q + mixinKey);
  }

  /* ---------------- 开关 + 角标 UI ---------------- */
  function isEnabled() {
    try { return GM_getValue(KEY_ON, true) !== false; } catch (e) { return true; }
  }
  function setEnabled(v) {
    try { GM_setValue(KEY_ON, !!v); } catch (e) {}
  }

  let uiEl = null, badgeEl = null, toggleEl = null, badgeTimer = null;

  function ensureUI() {
    if (uiEl) return;
    uiEl = document.createElement("div");
    uiEl.style.cssText = "position:fixed;right:16px;bottom:96px;z-index:2147483647;display:flex;flex-direction:column;align-items:flex-end;gap:6px;font:12px/1.5 sans-serif;";
    toggleEl = document.createElement("button");
    toggleEl.type = "button";
    toggleEl.style.cssText = "cursor:pointer;border:0;border-radius:999px;padding:6px 12px;font:600 12px/1.2 sans-serif;box-shadow:0 2px 8px rgba(0,0,0,.25);color:#fff;background:#00a1d6;";
    toggleEl.addEventListener("click", onToggle);
    badgeEl = document.createElement("div");
    badgeEl.style.cssText = "background:rgba(0,161,214,.92);color:#fff;padding:7px 12px;border-radius:8px;cursor:pointer;box-shadow:0 2px 10px rgba(0,0,0,.25);max-width:340px;";
    badgeEl.title = "B站字幕回传桥 — 点击手动重跑一次";
    badgeEl.addEventListener("click", () => run(true));
    uiEl.appendChild(toggleEl);
    uiEl.appendChild(badgeEl);
    document.body.appendChild(uiEl);
    paintToggle();
  }

  function paintToggle() {
    if (!toggleEl) return;
    const on = isEnabled();
    toggleEl.textContent = on ? "🔎 字幕桥：开" : "🔎 字幕桥：关";
    toggleEl.style.background = on ? "#00a1d6" : "#8a8a8a";
    toggleEl.title = on
      ? "当前开启：B站视频页会自动抓字幕回传。点一下关闭。"
      : "当前关闭：不会自动抓取。点一下开启。";
  }

  function onToggle() {
    const now = !isEnabled();
    setEnabled(now);
    paintToggle();
    if (now) {
      badge("已开启，抓取当前页…", true);
      run(true);
    } else {
      badge("已关闭（点按钮开启）", true);
    }
  }

  function badge(text, sticky = false) {
    ensureUI();
    badgeEl.textContent = "🔁字幕桥: " + text;
    clearTimeout(badgeTimer);
    if (!sticky) badgeTimer = setTimeout(() => {
      if (!badgeEl) return;
      if (isEnabled() || AUTO) badgeEl.textContent = "🔁字幕桥: 待命(点击重跑)";
      else badgeEl.textContent = "🔁字幕桥: 已关闭（点按钮开启）";
    }, 6000);
  }

  /* ---------------- 页面信息 ---------------- */
  function state() {
    const s = (typeof unsafeWindow !== "undefined" ? unsafeWindow : window).__INITIAL_STATE__;
    return s && s.videoData ? s : null;
  }
  function pageInfo() {
    const s = state();
    if (!s) return null;
    const vd = s.videoData;
    const m = location.search.match(/[?&]p=(\d+)/);
    const page = m ? parseInt(m[1], 10) : 1;
    const pg = (vd.pages && vd.pages[page - 1]) || {};
    return {
      bvid: vd.bvid, aid: vd.aid, page,
      cid: pg.cid || vd.cid,
      title: vd.title || "", part: pg.part || "",
      uploader: (vd.owner && vd.owner.name) || "",
      duration: pg.duration || vd.duration || 0,
    };
  }

  /* ---------------- 字幕抓取 ---------------- */
  async function fetchSubtitleList(info) {
    // 1) 优先无签名旧接口
    try {
      const r = await fetch(`https://api.bilibili.com/x/player/v2?aid=${info.aid}&cid=${info.cid}`, { credentials: "include" });
      const j = await r.json();
      const list = j && j.data && j.data.subtitle && j.data.subtitle.subtitles;
      if (list && list.length) return list;
    } catch (e) { /* 忽略,走 wbi */ }
    // 2) wbi 签名接口
    try {
      const key = await getMixinKey();
      const q = signWbiQuery({ aid: info.aid, cid: info.cid }, key);
      const r2 = await fetch(`https://api.bilibili.com/x/player/wbi/v2?${q}`, { credentials: "include" });
      const j2 = await r2.json();
      const list2 = j2 && j2.data && j2.data.subtitle && j2.data.subtitle.subtitles;
      if (list2 && list2.length) return list2;
    } catch (e) { /* 落到无字幕 */ }
    return [];
  }

  async function run(manual = false) {
    if (!manual && !AUTO && !isEnabled()) {
      badge("已关闭（点按钮开启）", true);
      return;
    }
    const info = pageInfo();
    if (!info || !info.cid) { badge("等待页面数据…", true); return; }
    badge(`抓取中 P${info.page} ${info.bvid}`, true);
    try {
      const list = await fetchSubtitleList(info);
      if (!list.length) {
        badge("本页无字幕轨(该视频无字幕/未登录/AI字幕无权限)", true);
        return;
      }
      const subtitles = [];
      for (const item of list) {
        const url = item.subtitle_url && (item.subtitle_url.startsWith("//") ? "https:" + item.subtitle_url : item.subtitle_url);
        if (!url) continue;
        const r = await fetch(url, { credentials: "omit" });
        const j = await r.json();
        const body = j.body || [];
        subtitles.push({ lan: item.lan || item.lan_doc || "unknown", cues: body.map(b => ({ start: b.from, end: b.to, text: b.content || "" })) });
      }
      if (!subtitles.length) { badge("字幕轨存在但内容为空", true); return; }
      const payload = { bvid: info.bvid, page: info.page, title: info.title, part: info.part,
                        uploader: info.uploader, duration: info.duration, subtitles };
      GM_xmlhttpRequest({
        method: "POST",
        url: `http://127.0.0.1:${PORT}/subs`,
        headers: { "Content-Type": "application/json" },
        data: JSON.stringify(payload),
        timeout: 8000,
        onload: (res) => {
          try {
            const j = JSON.parse(res.responseText);
            if (j.ok) {
              badge(`已回传 ${j.id} (${j.lang}, ${j.n_cues}行)` + (AUTO ? " · 即将关闭页面" : ""), true);
              if (AUTO) scheduleClose();
            } else {
              badge(`接收器报错: ${j.error}`, true);
            }
          } catch (e) { badge("接收器响应异常", true); }
        },
        onerror: () => badge("本地接收器未启动: 先运行 receiver.py", true),
        ontimeout: () => badge("回传超时(接收器未响应)", true),
      });
    } catch (e) {
      badge("抓取失败: " + (e && e.message || e), true);
    }
  }

  /* ---------------- 任务页抓完自动关闭标签（仅 ?vs_auto=1） ---------------- */
  function scheduleClose() {
    setTimeout(() => {
      badge("已回传，正在关闭标签…", true);
      try { window.close(); } catch (e) {}
      // 浏览器若拒绝 window.close()（非脚本打开的标签），退化为提示
      setTimeout(() => {
        if (!document.hidden) badge("已回传。浏览器未允许自动关闭，请手动关闭此标签", true);
      }, 600);
    }, 1200);
  }

  /* ---------------- SPA 导航监听 (换视频/切分P自动重跑) ---------------- */
  let lastKey = "";
  setInterval(() => {
    const info = pageInfo();
    if (!info) return;
    const key = info.bvid + "_p" + info.page;
    if (key !== lastKey) {
      lastKey = key;
      if (AUTO || isEnabled()) run();
      else badge("已关闭（点按钮开启）", true);
    }
  }, POLL_MS);

  ensureUI();
  if (AUTO) badge("任务页：自动抓取中…", true);
  else if (!isEnabled()) badge("已关闭（点按钮开启）", true);
  else badge("桥已就绪");
})();
