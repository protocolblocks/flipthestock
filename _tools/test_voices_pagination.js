#!/usr/bin/env node
/* Browser check for the /voices/ search box and pagination (20 per page).

   Serves the repo on a local port, opens voices/index.html in headless Chrome
   over the DevTools protocol, and checks: 20 entries on load with page buttons,
   page 2 shows entries 21-40, search filters across all voices, and a
   #handle deep link to a later page switches to that page and reveals the entry.
   Runs at desktop (1280 px) and phone (390 px) widths.

   Skips (exit 0) with a note if google-chrome or Node's WebSocket is missing.
   Run from the repo root: node _tools/test_voices_pagination.js */
"use strict";
const fs = require("fs");
const http = require("http");
const os = require("os");
const path = require("path");
const { spawn, spawnSync } = require("child_process");

const root = path.resolve(__dirname, "..");
let failed = 0;
function check(cond, msg) {
  if (!cond) { failed += 1; console.error("FAIL " + msg); }
  else console.log("ok   " + msg);
}

const chromeBin = ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser"].find(
  (b) => spawnSync("which", [b], { stdio: "ignore" }).status === 0
);
if (!chromeBin || typeof WebSocket === "undefined") {
  console.log("skip voices pagination browser check (needs Chrome and Node 22+)");
  process.exit(0);
}

const TYPES = { ".html": "text/html", ".css": "text/css", ".js": "text/javascript", ".jpg": "image/jpeg",
  ".png": "image/png", ".svg": "image/svg+xml", ".woff2": "font/woff2", ".json": "application/json", ".ico": "image/x-icon" };
const server = http.createServer((req, res) => {
  let p = decodeURIComponent(req.url.split("?")[0].split("#")[0]);
  if (p.endsWith("/")) p += "index.html";
  const file = path.join(root, path.normalize(p));
  if (!file.startsWith(root) || !fs.existsSync(file) || fs.statSync(file).isDirectory()) { res.writeHead(404); res.end(); return; }
  res.writeHead(200, { "Content-Type": TYPES[path.extname(file)] || "application/octet-stream" });
  fs.createReadStream(file).pipe(res);
});

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function runWidth(port, cdpPort, width, label) {
  const url = "http://127.0.0.1:" + port + "/voices/";
  const profile = fs.mkdtempSync(path.join(os.tmpdir(), "fts-voices-"));
  const chrome = spawn(chromeBin, ["--headless=new", "--no-sandbox", "--disable-gpu", "--remote-debugging-port=" + cdpPort,
    "--user-data-dir=" + profile, "about:blank"], { stdio: "ignore" });
  try {
    let targets;
    for (let i = 0; i < 60 && !targets; i++) {
      try { targets = await (await fetch("http://127.0.0.1:" + cdpPort + "/json")).json(); } catch (e) { await sleep(250); }
    }
    if (!targets) throw new Error("Chrome did not start");
    const page = targets.find((t) => t.type === "page");
    const ws = new WebSocket(page.webSocketDebuggerUrl);
    await new Promise((r) => (ws.onopen = r));
    let id = 0; const pending = {};
    ws.onmessage = (m) => { const d = JSON.parse(m.data); if (d.id && pending[d.id]) { pending[d.id](d); delete pending[d.id]; } };
    const send = (method, params) => new Promise((r) => { const i = ++id; pending[i] = r; ws.send(JSON.stringify({ id: i, method, params: params || {} })); });
    const ev = async (expr) => {
      const r = await send("Runtime.evaluate", { expression: expr, returnByValue: true, awaitPromise: true });
      if (r.result.exceptionDetails) throw new Error(JSON.stringify(r.result.exceptionDetails));
      return r.result.result.value;
    };
    await send("Page.enable");
    await send("Emulation.setDeviceMetricsOverride", { width, height: 900, deviceScaleFactor: 1, mobile: width < 600 });
    const nav = async (u) => { await send("Page.navigate", { url: u }); await sleep(1500); };
    const state = () => ev(`(() => {
      const all = [...document.querySelectorAll(".voices-grid .voice-entry")];
      const vis = all.filter((e) => e.getClientRects().length > 0);
      const pager = document.querySelector(".voices-pager");
      return { total: all.length, visible: vis.length, ids: vis.map((e) => e.id),
        status: document.querySelector(".voices-status").textContent,
        pagerShown: pager.getClientRects().length > 0,
        pagerText: [...pager.querySelectorAll("button")].map((b) => b.textContent + (b.disabled ? "(d)" : "") + (b.getAttribute("aria-current") ? "*" : "")).join(" "),
        current: (pager.querySelector('[aria-current="page"]') || {}).textContent,
        overflow: document.documentElement.scrollWidth > window.innerWidth,
        featured: document.querySelector(".voice-featured") ? document.querySelector(".voice-featured").getClientRects().length > 0 : true };
    })()`);
    const inView = (hid) => ev("(() => { const r = document.getElementById(" + JSON.stringify(hid) + ").getBoundingClientRect(); return r.height > 0 && r.bottom > 0 && r.top < window.innerHeight; })()");
    const tag = label + ": ";

    await nav(url);
    const ids = await ev("[...document.querySelectorAll('.voices-grid .voice-entry')].map(e => e.id)");
    let s = await state();
    const pages = Math.ceil(s.total / 20);
    check(s.visible === Math.min(20, s.total), tag + "initial load shows " + s.visible + " of " + s.total + " entries (max 20)");
    check(s.ids.join() === ids.slice(0, 20).join(), tag + "initial load shows entries 1-20");
    check(!s.overflow, tag + "no horizontal overflow");
    check(s.featured, tag + "featured voice card is shown");
    const lay = await ev(`(() => {
      const R = (q) => { const r = document.querySelector(q).getBoundingClientRect(); return { l: r.left, r: r.right, t: r.top, b: r.bottom, w: r.width }; };
      return { sort: R(".voices-sort"), label: R(".voices-search-label"), input: R("#voices-search"), status: R(".voices-status"),
        list: R(".voices-grid"), wrap: R("main .wrap"), width: window.innerWidth };
    })()`);
    const mid = (r) => (r.t + r.b) / 2;
    if (width >= 1000) {
      const sameRow = lay.sort.t < lay.input.b && lay.input.t < lay.sort.b && Math.abs(mid(lay.sort) - mid(lay.input)) < 12;
      check(sameRow, tag + "Sort by and Search voices share one row");
      check(lay.input.l > lay.sort.r && lay.label.l > lay.sort.r, tag + "search sits to the right of Sort by");
      check(Math.abs(lay.input.r - lay.wrap.r) < 2, tag + "search input is aligned to the right edge");
    } else {
      check(lay.input.t >= lay.sort.b - 1, tag + "search wraps onto a second line below Sort by");
      check(lay.input.w >= 200, tag + "search input stays comfortably wide (" + Math.round(lay.input.w) + " px)");
    }
    check(lay.status.t >= Math.max(lay.input.b, lay.sort.b) - 1 && lay.status.b <= lay.list.t + 1, tag + "status line sits below the toolbar and above the list");
    if (pages > 1) {
      check(s.pagerShown && /^Previous\(d\) 1\*/.test(s.pagerText) && / Next$/.test(s.pagerText), tag + "page buttons on load: " + s.pagerText);
      check(s.status === "Showing 1–20 of " + s.total + " voices", tag + "status line: " + s.status);
      await ev("[...document.querySelectorAll('.voices-pager button')].find(b => b.getAttribute('data-page') === '2').click()"); await sleep(500);
      s = await state();
      check(s.current === "2" && s.ids.join() === ids.slice(20, 40).join(), tag + "page 2 shows entries 21-40");
      const top = await ev("Math.round(document.querySelector('.voices-bar').getBoundingClientRect().top)");
      check(top > -5 && top < 200, tag + "page change scrolls to the top of the directory (top " + top + ")");
    }

    const type = async (q) => { await ev("(() => { const i = document.getElementById('voices-search'); i.value = " + JSON.stringify(q) + "; i.dispatchEvent(new Event('input', {bubbles: true})); })()"); await sleep(300); };
    if (s.total > 40) {
      const late = ids[43];
      await type(late.toUpperCase());
      s = await state();
      check(s.ids.includes(late), tag + "search finds a handle from page 3 (" + late + ")");
    }
    const titleWord = await ev(`(() => {
      const late = [...document.querySelectorAll(".voices-grid .voice-entry")].slice(20);
      for (const e of late) {
        const a = e.querySelector(".voice-latest a");
        if (!a) continue;
        const w = a.textContent.split(/[^A-Za-z]+/).find((x) => x.length >= 7);
        if (w) return w.toLowerCase();
      }
      return "";
    })()`);
    if (titleWord) {
      await type(titleWord);
      s = await state();
      const expect = await ev("[...document.querySelectorAll('.voices-grid .voice-entry')].filter(e => (e.getAttribute('data-search') || '').includes(" + JSON.stringify(titleWord) + ")).length");
      check(expect > 0 && s.ids.length === Math.min(20, expect), tag + "search by story title word '" + titleWord + "' matches " + expect + " across all pages");
    }
    await type("zzqqxxnotavoice");
    s = await state();
    check(s.visible === 0 && /^No voices match/.test(s.status) && !s.pagerShown, tag + "no matches: " + s.status);
    await type("");
    s = await state();
    check(s.current === "1" || pages <= 1, tag + "clearing the search returns to page 1");
    check(s.visible === Math.min(20, s.total), tag + "clearing the search restores the full list");

    if (pages >= 3) {
      const p3 = ids[42], p2 = ids[24];
      await nav("about:blank");
      await nav(url + "#" + p3);
      s = await state();
      check(s.current === "3" && s.ids.includes(p3) && (await inView(p3)), tag + "opening #" + p3 + " switches to page 3 and reveals the entry");
      await ev("location.hash = '#" + p2 + "'"); await sleep(700);
      s = await state();
      check(s.current === "2" && s.ids.includes(p2) && (await inView(p2)), tag + "hashchange to #" + p2 + " switches to page 2 and reveals the entry");
      await type("zzqqxxnotavoice");
      await ev("location.hash = '#" + p3 + "'"); await sleep(700);
      s = await state();
      const q = await ev("document.getElementById('voices-search').value");
      check(s.current === "3" && s.ids.includes(p3) && q === "", tag + "a deep link clears a search that hides its target");
    }
    ws.close();
  } finally {
    chrome.kill();
    await sleep(200);
    try { fs.rmSync(profile, { recursive: true, force: true }); } catch (e) {}
  }
}

(async () => {
  await new Promise((r) => server.listen(0, "127.0.0.1", r));
  const port = server.address().port;
  const base = 9400 + Math.floor(Math.random() * 400);
  try {
    await runWidth(port, base, 1280, "desktop 1280");
    await runWidth(port, base + 1, 390, "mobile 390");
  } catch (e) {
    failed += 1;
    console.error("FAIL " + (e && e.stack || e));
  }
  server.close();
  console.log(failed ? failed + " failure(s)" : "voices pagination browser check passed");
  process.exit(failed ? 1 : 0);
})();
