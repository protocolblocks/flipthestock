#!/usr/bin/env node
/* Checks that the fallback article page (articles/piece.html, drawn by
   stacks.js renderPiece) shows "Voices in this story" and adds the quoted
   handles to Share on X, the same way the static pages from build_articles.py do.

   Run from the repo root: node _tools/test_voices.js */
"use strict";
const fs = require("fs");
const path = require("path");
const root = path.resolve(__dirname, "..");

let failed = 0;
function assert(cond, msg) {
  if (!cond) { failed += 1; console.error("FAIL " + msg); }
  else console.log("ok   " + msg);
}

class El {
  constructor(id) { this.id = id || ""; this.innerHTML = ""; this.attrs = {}; }
  getAttribute(n) { return Object.prototype.hasOwnProperty.call(this.attrs, n) ? this.attrs[n] : null; }
  setAttribute(n, v) { this.attrs[n] = String(v); }
  addEventListener() {}
  querySelector() { return null; }
  scrollIntoView() {}
}
const elements = {};
function el(id) { if (!elements[id]) elements[id] = new El(id); return elements[id]; }

global.window = global;
global.document = {
  getElementById: el,
  querySelectorAll() { return []; },
  querySelector() { return null; },
  addEventListener() {},
  createElement() { return new El(""); },
  title: ""
};
global.location = { search: "", hash: "", pathname: "/articles/piece.html" };
window.location = global.location;

(0, eval)(fs.readFileSync(path.join(root, "library.js"), "utf8"));
(0, eval)(fs.readFileSync(path.join(root, "stacks.js"), "utf8"));

function render(slug) {
  global.location.search = "?slug=" + encodeURIComponent(slug);
  const rootEl = new El("stack");
  window.renderPiece(rootEl);
  return rootEl.innerHTML;
}

function decode(s) { return s.replace(/&amp;/g, "&").replace(/&quot;/g, '"').replace(/&lt;/g, "<").replace(/&gt;/g, ">"); }

function shareTextOf(html) {
  const m = html.match(/<p class="share">\s*<a href="([^"]+)"/);
  if (!m) return null;
  return new URL(decode(m[1])).searchParams.get("text");
}

function staticPage(slug) {
  const p = path.join(root, "articles", slug, "index.html");
  return fs.existsSync(p) ? fs.readFileSync(p, "utf8") : null;
}

const articles = window.STACKS.articles;
let withVoices = 0;
for (const a of articles) {
  const voices = (Array.isArray(a.voices) ? a.voices : []).map(v => String(v).replace(/^@/, ""));
  const html = render(a.slug);
  const line = html.match(/<p class="article-voices">([\s\S]*?)<\/p>/);
  const text = shareTextOf(html);
  if (voices.length) {
    withVoices += 1;
    assert(!!line && line[1].indexOf("Voices in this story: ") === 0, a.slug + ": voices line present");
    const linked = line ? Array.from(line[1].matchAll(/<a href="\.\.\/voices\/#([a-z0-9_]+)">@([A-Za-z0-9_]+)<\/a> <a class="voice-x" href="https:\/\/x\.com\/([A-Za-z0-9_]+)" target="_blank" rel="noopener noreferrer"/g)).filter(m => m[1] === m[2].toLowerCase() && m[3] === m[2]).map(m => m[2]) : [];
    assert(JSON.stringify(linked) === JSON.stringify(voices), a.slug + ": voices line links " + voices.join(", "));
    const byline = html.indexOf('<div class="byline">');
    assert(byline !== -1 && html.indexOf("article-voices") > byline, a.slug + ": voices line follows the byline");
    assert(text && text.indexOf(a.title + " — with @") === 0, a.slug + ": share text adds voices");
  } else {
    assert(!line && html.indexOf("Voices in this story") === -1, a.slug + ": no voices line");
    assert(text === a.title, a.slug + ": share text is the headline only");
  }
  assert(!/flipthestock/i.test(html.replace(/flipthestock\.com/gi, "")), a.slug + ": never credits @FlipTheStock");

  // The fallback page must match the static page.
  const page = staticPage(a.slug);
  if (page) {
    const staticLine = page.match(/<p class="article-voices">([\s\S]*?)<\/p>/);
    // Static pages live one folder deeper (articles/<slug>/), so their links use ../../voices/.
    assert(!!staticLine === !!line && (!line || staticLine[1] === line[1].replace(/href="\.\.\/voices\//g, 'href="../../voices/')), a.slug + ": voices line matches static page");
    assert(shareTextOf(page) === text, a.slug + ": share text matches static page");
  }
}
assert(withVoices > 0, "some articles carry voices");

// Normalising and exclusions, using a made-up entry.
window.STACKS.articles.push({ slug: "zz-test-voices", title: "Test piece", kicker: "Community", dek: "", html: "<p>x</p>",
  voices: ["@Alpha", "alpha", "FlipTheStock", "@flipthestock", "bad handle", "Beta_2"] });
let html = render("zz-test-voices");
let line = html.match(/<p class="article-voices">([\s\S]*?)<\/p>/);
assert(line && /@Alpha<\/a> <a class="voice-x"[^>]*>.*?<\/a>, <a href="\.\.\/voices\/#beta_2">@Beta_2<\/a> <a class="voice-x"/.test(line[1]), "leading @ stripped, duplicates and bad handles dropped, FlipTheStock dropped");
assert(shareTextOf(html) === "Test piece — with @Alpha @Beta_2", "share text uses cleaned handles");

window.STACKS.articles.push({ slug: "zz-test-many", title: "Many voices", kicker: "Community", dek: "", html: "<p>x</p>",
  voices: ["h1", "h2", "h3", "h4", "h5", "h6", "h7"] });
html = render("zz-test-many");
assert((shareTextOf(html).match(/@/g) || []).length === 5, "share text caps at five handles");
line = html.match(/<p class="article-voices">([\s\S]*?)<\/p>/);
assert((line[1].match(/x\.com\//g) || []).length === 7, "voices line still lists every handle");

window.STACKS.articles.push({ slug: "zz-test-long", title: "L".repeat(245), kicker: "Community", dek: "", html: "<p>x</p>",
  voices: ["someone"] });
html = render("zz-test-long");
assert(shareTextOf(html).length + 1 + 23 <= 280, "share text stays within 280 characters");

if (failed) {
  console.error("\n" + failed + " voices test(s) failed");
  process.exit(1);
}
console.log("\nall voices tests passed");
