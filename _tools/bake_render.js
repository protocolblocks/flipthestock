#!/usr/bin/env node
"use strict";

const fs = require("fs");
const path = require("path");
const vm = require("vm");

const ROOT = path.resolve(__dirname, "..");

const elements = {};
function el(id) {
  const node = {
    id: id || "",
    innerHTML: "",
    textContent: "",
    hidden: false,
    children: {},
    classList: { add() {}, remove() {}, toggle() {}, contains() { return false; } },
    addEventListener() {},
    setAttribute() {},
    getAttribute() { return null; },
    querySelector(sel) {
      if (!node.children[sel]) node.children[sel] = el(sel);
      return node.children[sel];
    },
    querySelectorAll() { return []; },
    appendChild(child) { return child; },
    insertAdjacentHTML(pos) { if (pos === 'afterend') node.nextElementSibling = el('pager'); },
    scrollIntoView() {},
    nextElementSibling: null,
    parentNode: null,
  };
  if (id) elements[id] = node;
  return node;
}

const docEl = {
  getAttribute(name) {
    if (name === "data-newsletter") return "off";
    return null;
  },
};

const w = {
  STACKS_BAKE_MODE: true,
  location: { search: "", hash: "", pathname: "/" },
  history: { replaceState() {} },
  document: {
    documentElement: docEl,
    head: el("head"),
    body: el("body"),
    getElementById(id) { return elements[id] || null; },
    querySelector() { return null; },
    querySelectorAll() { return []; },
    createElement(tag) { return el(tag); },
    addEventListener() {},
  },
  addEventListener() {},
};
w.window = w;
w.self = w;

const context = vm.createContext(Object.assign({
  console,
  Date,
  Math,
  Intl,
  URL,
  URLSearchParams,
  encodeURIComponent,
  decodeURIComponent,
  setTimeout,
  clearTimeout,
  document: w.document,
  window: w,
  location: w.location,
  history: w.history,
}, w));

vm.runInContext(fs.readFileSync(path.join(ROOT, "library.js"), "utf8"), context, { filename: "library.js" });
vm.runInContext(fs.readFileSync(path.join(ROOT, "stacks.js"), "utf8"), context, { filename: "stacks.js" });

function need(name) {
  if (typeof w[name] !== "function") {
    throw new Error("stacks.js did not define window." + name);
  }
  return w[name];
}

const jobs = {
  "index.html": [
    ["home-hero", "renderHomeHero", []],
    ["home-memes", "renderHomeMemes", []],
    ["home-videos", "renderHomeVideos", []],
    ["home-voices", "renderHomeVoices", []],
  ],
  "memes/index.html": [
    ["stack", "renderMemes", []],
  ],
  "videos/index.html": [
    ["stack", "renderVideos", []],
  ],
  "events/index.html": [
    ["stack", "renderEvents", []],
  ],
};

const out = {};
Object.keys(jobs).forEach(function (page) {
  out[page] = {};
  jobs[page].forEach(function (job) {
    const id = job[0];
    Object.keys(elements).forEach(function (k) { delete elements[k]; });
    const rootEl = el(id);
    need(job[1]).apply(null, [rootEl].concat(job[2]));
    out[page][id] = rootEl.innerHTML;
  });
});

process.stdout.write(JSON.stringify(out));
