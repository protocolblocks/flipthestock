#!/usr/bin/env node
/* Checks that stacks.js shows "Reader’s pick · nominated by @handle" beside the
   credit of a meme or video whose library.js entry has nominated_by, on the
   Memes and Videos pages and the homepage rows, and leaves credits alone when
   the field is absent or names FlipTheStock.

   Run from the repo root: node _tools/test_nominations.js */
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
  constructor(id) { this.id = id || ""; this.innerHTML = ""; this.attrs = {}; this.children = {}; this.nextElementSibling = null; }
  getAttribute(n) { return Object.prototype.hasOwnProperty.call(this.attrs, n) ? this.attrs[n] : null; }
  setAttribute(n, v) { this.attrs[n] = String(v); }
  addEventListener() {}
  insertAdjacentHTML() { this.nextElementSibling = { classList: { contains() { return false; } }, addEventListener() {}, remove() {} }; }
  querySelector(sel) {
    if (sel === "[data-most]") { if (!this.children[sel]) this.children[sel] = new El(""); return this.children[sel]; }
    return null;
  }
  scrollIntoView() {}
}
const elements = {};
function el(id) { if (!elements[id]) elements[id] = new El(id); return elements[id]; }
global.window = global;
global.STACKS_BAKE_MODE = true;
global.document = { getElementById: el, querySelectorAll() { return []; }, querySelector() { return null; }, addEventListener() {}, createElement() { return new El(""); }, title: "" };
global.location = { search: "", hash: "", href: "https://www.flipthestock.com/", pathname: "/" };
global.history = { replaceState() {} };

(0, eval)(fs.readFileSync(path.join(root, "library.js"), "utf8"));
(0, eval)(fs.readFileSync(path.join(root, "stacks.js"), "utf8"));

const LABEL = "Reader’s pick · nominated by ";
function span(h) {
  return '<span class="nominator">' + LABEL + '<a href="https://x.com/' + h + '" target="_blank" rel="noopener noreferrer">@' + h + "</a></span>";
}
function draw(fn) {
  Object.keys(elements).forEach(k => delete elements[k]);
  const r = el("t");
  window[fn](r);
  return r.innerHTML;
}
const places = [
  ["renderMemes", "Memes page"],
  ["renderVideos", "Videos page"],
  ["renderHomeMemes", "homepage meme gallery"],
  ["renderHomeVideos", "homepage video showcase"]
];

const S = window.STACKS;
const baseline = {};
places.forEach(([fn]) => { baseline[fn] = draw(fn); });
places.forEach(([fn, name]) => assert(baseline[fn].indexOf("nominator") === -1, name + ": no reader’s pick without nominations"));

// Nominate the newest meme and video; try to credit FlipTheStock on the next ones.
S.memes[0].nominated_by = "@reader_meme";
S.videos[0].nominated_by = "reader_video";
if (S.memes[1]) S.memes[1].nominated_by = "FlipTheStock";
if (S.videos[1]) S.videos[1].nominated_by = "@flipthestock";

const memes = draw("renderMemes");
assert(memes.indexOf(span("reader_meme")) !== -1, "Memes page: nominated meme shows reader’s pick linked to x.com");
assert((memes.match(/class="nominator"/g) || []).length === 1, "Memes page: FlipTheStock nomination dropped");
const mi = memes.indexOf(span("reader_meme"));
assert(memes.lastIndexOf('class="credit"', mi) > memes.lastIndexOf("<figure", mi), "Memes page: reader’s pick sits beside the credit");
assert(memes.indexOf("</figcaption>", mi) !== -1 && memes.indexOf("</figcaption>", mi) < memes.indexOf("</figure>", mi), "Memes page: reader’s pick is in the caption");

const videos = draw("renderVideos");
assert(videos.indexOf(span("reader_video")) !== -1, "Videos page: nominated video shows reader’s pick linked to x.com");
assert((videos.match(/class="nominator"/g) || []).length === 1, "Videos page: FlipTheStock nomination dropped");

const fm = draw("renderHomeMemes");
assert(fm.indexOf(span("reader_meme")) !== -1, "homepage meme gallery: reader’s pick renders outside the artwork link");
// The newest landscape video is the hero, which is not part of this showcase.
// Pick the first landscape video shown after the hero.
const landscapeVideos = S.videos.filter(v => v.poster && v.width >= v.height);
var showcaseVideo = landscapeVideos[1];
var showcaseVideoPrevious = showcaseVideo.nominated_by;
showcaseVideo.nominated_by = "reader_vid";

const fv = draw("renderHomeVideos");
assert(fv.indexOf(span("reader_vid")) !== -1, "homepage video showcase: reader’s pick renders outside the poster link");

// Removing the field restores the original markup exactly.
delete S.memes[0].nominated_by; delete S.videos[0].nominated_by;
delete S.memes[1]?.nominated_by; delete S.videos[1]?.nominated_by;
if (showcaseVideoPrevious === undefined) delete showcaseVideo.nominated_by;
else showcaseVideo.nominated_by = showcaseVideoPrevious;
places.forEach(([fn, name]) => assert(draw(fn) === baseline[fn], name + ": markup unchanged when nominated_by is removed"));

// Handle cleaning.
S.memes[0].nominated_by = "  @@reader_two ";
assert(draw("renderMemes").indexOf(span("reader_two")) !== -1, "leading @ and spaces are stripped");
S.memes[0].nominated_by = "bad handle!";
assert(draw("renderMemes").indexOf("nominator") === -1, "malformed handle is dropped");
S.memes[0].nominated_by = "FLIPTHESTOCK";
assert(draw("renderMemes").indexOf("nominator") === -1, "FlipTheStock in any spelling is dropped");
S.memes[0].nominated_by = "";
S.memes[0].nominator = "legacy_reader";
assert(draw("renderMemes").indexOf(span("legacy_reader")) !== -1, "older nominator field still works");

if (failed) { console.error("\n" + failed + " nomination test(s) failed"); process.exit(1); }
console.log("\nall nomination tests passed");
