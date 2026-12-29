#!/usr/bin/env python3
"""Build /aeons/ (formerly /voices/): the SPX6900 creators featured in Flip the Stock's Art & Culture Archive.

Run from the repo root:
    python3 _tools/build_voices.py          # rewrite aeons/index.html
    python3 _tools/build_voices.py --check  # exit 1 if the page is out of date

Built purely from STACKS.memes, STACKS.videos, STACKS.events (hosts with X
handles), data/voices.json descriptions, and assets/voices/<handle>.jpg
headshots. Never includes @FlipTheStock or critics/non-supporters.
"""
from __future__ import annotations

import html as _html
import json
import re
import subprocess
import sys
from pathlib import Path

import media_pages
import sync_chrome

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "aeons" / "index.html"
LIBRARY = ROOT / "library.js"
DESCRIPTIONS = ROOT / "data" / "voices.json"
HEADSHOTS = ROOT / "assets" / "voices"
ORIGIN = "https://www.flipthestock.com"

FALLBACK_MEME = "Featured SPX6900 meme creator."
FALLBACK_VIDEO = "Featured SPX6900 video creator."
FALLBACK_MEME_VIDEO = "Featured SPX6900 meme and video creator."
FALLBACK_EVENT = "SPX6900 community gathering host."

NOTE_X_RE = re.compile(r"\bon X as @([A-Za-z0-9_]{1,15})\b")
CREDIT_HANDLE_RE = re.compile(r"@([A-Za-z0-9_]{1,15})\b")
HANDLE_RE = re.compile(r"^[A-Za-z0-9_]{1,15}$")

TITLE = "Aeons — Flip the Stock"
DESCRIPTION = (
    "Aeons are the artists, builders, and believers shaping SPX6900's culture. "
    "Meet the people behind the memes, videos, and gatherings in the Flip the Stock archive. "
    "A community site. Not financial advice."
)
DEK = (
    "Aeons are the artists, builders, and believers shaping SPX6900’s culture: the meme makers, "
    "video editors, hosts, and organizers behind the work in this archive. "
    "Each card links to their featured works, newest first."
)

MONTHS_LONG = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]
MONTHS_SHORT = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def esc(value) -> str:
    return _html.escape(str(value or ""), quote=True)


def format_date(iso) -> str:
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", str(iso or ""))
    if not m:
        return ""
    return "%d %s %s" % (int(m.group(3)), MONTHS_LONG[int(m.group(2)) - 1], m.group(1))


def short_date(iso) -> str:
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", str(iso or ""))
    if not m:
        return ""
    return "%d %s %s" % (int(m.group(3)), MONTHS_SHORT[int(m.group(2)) - 1], m.group(1))


def load_stacks() -> dict:
    script = (
        'const fs = require("fs"), vm = require("vm");'
        'const ctx = { window: {} }; ctx.window = ctx;'
        'vm.runInNewContext(fs.readFileSync(process.argv[1], "utf8"), ctx);'
        'process.stdout.write(JSON.stringify(ctx.STACKS || {}));'
    )
    proc = subprocess.run(
        ["node", "-e", script, str(LIBRARY)],
        capture_output=True, text=True, check=True,
    )
    return json.loads(proc.stdout)


def voice_anchor(handle: str) -> str:
    return str(handle).lower()


def load_data() -> dict:
    if not DESCRIPTIONS.exists():
        return {}
    try:
        raw = json.loads(DESCRIPTIONS.read_text())
    except (OSError, ValueError):
        return {}
    return raw if isinstance(raw, dict) else {}


def _key(key) -> str:
    return str(key).strip().lstrip("@").lower()


def load_descriptions() -> dict[str, str]:
    out = {}
    for key, value in load_data().items():
        if str(key) == "_note":
            continue
        if isinstance(value, dict):
            value = value.get("description")
        if not isinstance(value, str) or not value.strip():
            continue
        out[_key(key)] = value.strip()
    return out


def headshot_handles() -> list[str]:
    if not HEADSHOTS.is_dir():
        return []
    return sorted(p.stem.lower() for p in HEADSHOTS.glob("*.jpg") if p.is_file())


def monogram(handle: str) -> str:
    letters = [c for c in str(handle) if c.isalnum()]
    return "".join(letters[:2]).upper() or "?"


def avatar_html(handle: str, size: int, shots: set, prefix: str = "../") -> str:
    key = str(handle).lower()
    if key in shots:
        return (
            '<img class="voice-avatar" src="%sassets/voices/%s.jpg" alt="" '
            'width="%d" height="%d" loading="lazy" decoding="async">'
            % (esc(prefix), esc(key), size, size)
        )
    return '<span class="voice-avatar voice-monogram" aria-hidden="true">%s</span>' % esc(monogram(handle))


def media_handle(entry: dict) -> str:
    """Return the X handle credited on a meme or video entry, never FlipTheStock."""
    for field in ("credit",):
        m = CREDIT_HANDLE_RE.search(str(entry.get(field) or ""))
        if m:
            handle = m.group(1)
            if handle.lower() != "flipthestock" and HANDLE_RE.fullmatch(handle):
                return handle
    m = NOTE_X_RE.search(str(entry.get("note") or ""))
    if m:
        handle = m.group(1)
        if handle.lower() != "flipthestock" and HANDLE_RE.fullmatch(handle):
            return handle
    return ""


def video_image(video: dict) -> str:
    """Thumbnail for a video: its local poster, else the YouTube still."""
    poster = str(video.get("poster") or "")
    if poster and re.fullmatch(r"[A-Za-z0-9_./-]+", poster) and ".." not in poster:
        return "../" + poster
    ident = media_pages.youtube_id(video)
    if ident:
        return "https://i.ytimg.com/vi/%s/hqdefault.jpg" % ident
    return ""


def featured_work_html(rec: dict) -> str:
    """One small matted thumbnail of the Aeon's newest featured piece, beside the portrait."""
    items = [("meme", m) for m in rec["memes"]] + [("video", v) for v in rec["videos"]]
    items = [it for it in items if it[1].get("image")]
    if not items:
        return ""
    # Newest first; on the same day a meme comes before a video, matching the lists below.
    items.sort(key=lambda it: (str(it[1].get("date") or ""), it[0] == "meme"), reverse=True)
    kind, item = items[0]
    folder = "memes" if kind == "meme" else "videos"
    label = "Featured meme" if kind == "meme" else "Featured video"
    title = str(item.get("title") or "")
    return (
        '<a class="voice-work voice-work-%s" href="../%s/%s/" aria-label="%s: %s">'
        '<span class="voice-work-frame"><img src="%s" alt="" loading="lazy" decoding="async"></span>'
        '<span class="voice-work-label">%s</span></a>'
        % (kind, folder, esc(item["slug"]), esc(label), esc(title), esc(item["image"]), esc(label))
    )


def collect(stacks: dict | None = None) -> list[dict]:
    """Collect creator records from memes and videos, newest first."""
    stacks = stacks if stacks is not None else load_stacks()
    memes = stacks.get("memes") or []
    videos = stacks.get("videos") or []
    meme_slugs = media_pages.meme_slugs(memes)
    video_slugs = media_pages.video_slugs(videos)

    appearances: list[tuple[str, str, str, dict]] = []
    for meme in memes:
        slug = meme_slugs.get(media_pages.meme_key(meme))
        handle = media_handle(meme)
        if not handle or not slug:
            continue
        date = str(meme.get("date") or media_pages.entry_date(meme, "meme") or "")
        appearances.append((date, "meme", handle, {
            "slug": slug,
            "title": str(meme.get("caption") or "").strip(),
            "date": date,
            "image": ("../memes/" + media_pages.meme_key(meme)) if media_pages.meme_key(meme) else "",
        }))
    for video in videos:
        slug = video_slugs.get(media_pages.video_key(video))
        handle = media_handle(video)
        if not handle or not slug:
            continue
        date = str(video.get("date") or media_pages.entry_date(video, "video") or "")
        appearances.append((date, "video", handle, {
            "slug": slug,
            "title": str(video.get("title") or "").strip(),
            "date": date,
            "image": video_image(video),
        }))

    appearances.sort(key=lambda row: row[0], reverse=True)
    records: dict[str, dict] = {}
    for date, kind, handle, item in appearances:
        key = handle.lower()
        rec = records.get(key)
        if rec is None:
            rec = records[key] = {
                "handle": handle,
                "memes": [],
                "videos": [],
                "newest": date,
                "_seen": set(),
            }
        bucket = "memes" if kind == "meme" else "videos"
        ident = (kind, item["slug"])
        if ident in rec["_seen"]:
            continue
        rec["_seen"].add(ident)
        rec[bucket].append(item)

    out = []
    for rec in records.values():
        rec.pop("_seen", None)
        rec["count"] = len(rec["memes"]) + len(rec["videos"])
        dates = [str(m["date"] or "") for m in rec["memes"]] + [str(v["date"] or "") for v in rec["videos"]]
        dates = [d for d in dates if d]
        rec["oldest"] = min(dates) if dates else ""
        out.append(rec)
    out.sort(key=lambda r: r["handle"].lower())
    out.sort(key=lambda r: r["count"], reverse=True)
    out.sort(key=lambda r: r["newest"], reverse=True)
    return out


def fallback_description(rec: dict) -> str:
    if rec["memes"] and rec["videos"]:
        return FALLBACK_MEME_VIDEO
    if rec["videos"]:
        return FALLBACK_VIDEO
    return FALLBACK_MEME


def x_link(handle: str, prefix_class: str = "voice-x") -> str:
    return (
        '<a class="%s" href="https://x.com/%s" target="_blank" rel="noopener noreferrer" '
        'aria-label="@%s on X" title="@%s on X">X<span aria-hidden="true">&#8599;</span></a>'
        % (prefix_class, esc(handle), esc(handle), esc(handle))
    )


MEDIA_LABELS = {"meme": ("Featured meme", "memes"), "video": ("Featured video", "videos")}


def media_html(rec: dict, kind: str) -> str:
    items = rec[kind + "s"]
    if not items:
        return ""
    label, folder = MEDIA_LABELS[kind]
    rows = []
    for item in items:
        date = str(item.get("date") or "")
        stamp_label = format_date(date) if date else ""
        stamp = (
            ' <time class="voice-date" datetime="%s">%s</time>' % (esc(date), esc(stamp_label))
            if stamp_label else ""
        )
        rows.append(
            '              <li><a href="../%s/%s/">%s</a>%s</li>'
            % (folder, esc(item["slug"]), esc(item.get("title") or ""), stamp)
        )
    head_label = label if len(items) == 1 else ("Featured %s" % folder)
    out = (
        '          <p class="voice-latest voice-media"><span class="voice-latest-label">%s</span>'
        '<a href="../%s/%s/">%s</a></p>\n'
        % (head_label, folder, esc(items[0]["slug"]), esc(items[0].get("title") or ""))
    )
    if len(items) > 1:
        out += (
            '          <details class="voice-more"><summary>All %d %s</summary>\n'
            '            <ul class="voice-stories voice-%s">\n%s\n            </ul>\n'
            '          </details>\n' % (len(items), folder, folder, "\n".join(rows))
        )
    else:
        out += (
            '          <ul class="voice-stories voice-%s" hidden>\n%s\n          </ul>\n'
            % (folder, "\n".join(rows))
        )
    return out


def entries_html(records: list[dict], descriptions: dict[str, str], shots: set) -> str:
    out = []
    for index, rec in enumerate(records):
        handle = rec["handle"]
        anchor = voice_anchor(handle)
        desc = descriptions.get(handle.lower()) or fallback_description(rec)
        count = rec["count"]
        newest = str(rec["newest"] or "")
        oldest = str(rec["oldest"] or "")
        search = " ".join(
            ["@" + handle, handle, desc]
            + [str(m.get("title") or "") for m in rec["memes"]]
            + [str(v.get("title") or "") for v in rec["videos"]]
        )
        search = re.sub(r"\s+", " ", search).strip().lower()
        badge_bits = []
        if rec["memes"]:
            n = len(rec["memes"])
            badge_bits.append("1 meme" if n == 1 else "%d memes" % n)
        if rec["videos"]:
            n = len(rec["videos"])
            badge_bits.append("1 video" if n == 1 else "%d videos" % n)
        badges = " ".join('<span class="voice-badge">%s</span>' % b for b in badge_bits)
        if short_date(oldest):
            badges += ' <span class="voice-badge voice-badge-soft">First featured %s</span>' % esc(short_date(oldest))
        body = media_html(rec, "meme") + media_html(rec, "video")
        out.append(
            '        <li class="voice-entry" id="%s" data-newest="%d" data-count="%d" data-name="%s" data-date="%s" data-search="%s">\n'
            '          <div class="voice-hang"><span class="voice-frame">%s</span>%s</div>\n'
            '          <div class="voice-top">\n'
            '            <h2 class="voice-handle"><a class="voice-self" href="#%s">%s</a> %s</h2>\n'
            '            <p class="voice-label"><a href="#%s">@%s</a></p>\n'
            '          </div>\n'
            '          <p class="voice-desc">%s</p>\n'
            '%s'
            '          <p class="voice-badges">%s</p>\n'
            '        </li>'
            % (
                esc(anchor), index, count, esc(anchor), esc(newest), esc(search),
                avatar_html(handle, 160, shots), featured_work_html(rec),
                esc(anchor), esc(handle), x_link(handle),
                esc(anchor), esc(handle),
                esc(desc), body, badges,
            )
        )
    return "\n".join(out)


SORT_HTML = (
    '      <div class="voices-sort" role="group" aria-label="Sort Aeons" hidden>\n'
    '        <span class="voices-sort-label">Sort by</span>\n'
    '        <button type="button" data-sort="newest" aria-pressed="true">Newest</button>\n'
    '        <button type="button" data-sort="most" aria-pressed="false">Most featured</button>\n'
    '        <button type="button" data-sort="az" aria-pressed="false">A&#8211;Z</button>\n'
    '      </div>\n'
)

TOOLS_HTML = (
    '      <div class="voices-search" role="search" hidden>\n'
    '        <label class="voices-search-label" for="voices-search">Search Aeons</label>\n'
    '        <input class="voices-search-input" id="voices-search" type="search" '
    'placeholder="Search Aeons by handle or topic&#8230;" autocomplete="off" spellcheck="false">\n'
    '      </div>\n'
)

STATUS_HTML = '      <p class="voices-status" role="status" aria-live="polite" hidden></p>\n'
PAGER_HTML = '      <nav class="voices-pager" aria-label="Aeons pages" hidden></nav>\n'

SORT_SCRIPT = r"""  <script>
  (function () {
    var bar = document.querySelector(".voices-sort");
    var list = document.querySelector(".voices-grid");
    if (!bar || !list) return;
    bar.hidden = false;
    var buttons = bar.querySelectorAll("button[data-sort]");
    var tools = document.querySelector(".voices-bar");
    var search = document.querySelector(".voices-search");
    var input = document.getElementById("voices-search");
    var status = document.querySelector(".voices-status");
    var pager = document.querySelector(".voices-pager");
    var totalEl = document.querySelector(".voices-total");
    var PAGE_SIZE = 20;
    var page = 1;
    var query = "";
    var paged = !!(tools && search && input && status && pager);

    function num(el, name) { return parseInt(el.getAttribute(name), 10) || 0; }
    function entries() {
      return Array.prototype.filter.call(list.children, function (el) {
        return el.classList.contains("voice-entry");
      });
    }
    function norm(s) { return String(s || "").toLowerCase().replace(/\s+/g, " ").trim(); }
    function matches(el) {
      if (!query) return true;
      var hay = el.getAttribute("data-search") || norm(el.textContent);
      var words = query.split(" ");
      for (var i = 0; i < words.length; i++) {
        if (hay.indexOf(words[i]) === -1) return false;
      }
      return true;
    }
    function plural(n) { return n === 1 ? " Aeon" : " Aeons"; }

    function renderPager(pages) {
      pager.innerHTML = "";
      if (pages <= 1) { pager.hidden = true; return; }
      pager.hidden = false;
      function button(label, target, opts) {
        var b = document.createElement("button");
        b.type = "button";
        b.className = "voices-page" + (opts.cls ? " " + opts.cls : "");
        b.textContent = label;
        b.setAttribute("data-page", String(target));
        if (opts.current) b.setAttribute("aria-current", "page");
        if (opts.disabled) b.disabled = true;
        if (opts.label) b.setAttribute("aria-label", opts.label);
        pager.appendChild(b);
      }
      button("Previous", page - 1, { cls: "voices-page-prev", disabled: page <= 1, label: "Previous page" });
      for (var n = 1; n <= pages; n++) {
        button(String(n), n, { current: n === page, label: "Page " + n });
      }
      button("Next", page + 1, { cls: "voices-page-next", disabled: page >= pages, label: "Next page" });
    }

    function render() {
      if (!paged) return;
      var all = entries();
      var total = all.length;
      var shown = all.filter(matches);
      var pages = Math.max(1, Math.ceil(shown.length / PAGE_SIZE));
      if (page > pages) page = pages;
      if (page < 1) page = 1;
      var start = (page - 1) * PAGE_SIZE;
      var end = Math.min(start + PAGE_SIZE, shown.length);
      all.forEach(function (el) { el.hidden = true; });
      shown.slice(start, end).forEach(function (el) { el.hidden = false; });
      if (!shown.length) {
        status.textContent = "No Aeons match \u201c" + input.value.trim() + "\u201d";
      } else if (query && shown.length <= PAGE_SIZE) {
        status.textContent = "Showing " + shown.length + " of " + total + plural(total);
      } else {
        status.textContent = "Showing " + (start + 1) + "\u2013" + end + " of " + shown.length + plural(shown.length)
          + (query ? " matching \u201c" + input.value.trim() + "\u201d" : "");
      }
      if (totalEl) totalEl.hidden = true;
      renderPager(pages);
    }

    function scrollToList() {
      var top = tools || list;
      top.scrollIntoView({ block: "start", behavior: "instant" });
    }

    function sort(mode) {
      var items = Array.prototype.slice.call(list.children);
      items.sort(function (a, b) {
        if (mode === "most") {
          return (num(b, "data-count") - num(a, "data-count")) || (num(a, "data-newest") - num(b, "data-newest"));
        }
        if (mode === "az") {
          var an = a.getAttribute("data-name") || "", bn = b.getAttribute("data-name") || "";
          return an < bn ? -1 : an > bn ? 1 : 0;
        }
        return num(a, "data-newest") - num(b, "data-newest");
      });
      items.forEach(function (item) { list.appendChild(item); });
      Array.prototype.forEach.call(buttons, function (b) {
        b.setAttribute("aria-pressed", b.getAttribute("data-sort") === mode ? "true" : "false");
      });
      page = 1;
      render();
    }
    bar.addEventListener("click", function (event) {
      var button = event.target.closest("button[data-sort]");
      if (button) sort(button.getAttribute("data-sort"));
    });

    if (paged) {
      search.hidden = false;
      status.hidden = false;
      input.addEventListener("input", function () {
        query = norm(input.value);
        page = 1;
        render();
      });
      input.addEventListener("search", function () {
        query = norm(input.value);
        page = 1;
        render();
      });
      pager.addEventListener("click", function (event) {
        var button = event.target.closest("button[data-page]");
        if (!button || button.disabled) return;
        var target = parseInt(button.getAttribute("data-page"), 10);
        if (!target || target === page) return;
        page = target;
        render();
        scrollToList();
        var current = pager.querySelector('[aria-current="page"]');
        if (current && document.activeElement === document.body) current.focus({ preventScroll: true });
      });
    }

    function revealHash() {
      var id = String(location.hash || "").slice(1);
      try { id = decodeURIComponent(id); } catch (err) {}
      id = id.toLowerCase();
      if (!id) return;
      var target = document.getElementById(id);
      if (!target || !target.classList.contains("voice-entry")) return;
      if (paged) {
        if (query && !matches(target)) {
          query = "";
          input.value = "";
        }
        var shown = entries().filter(matches);
        var index = shown.indexOf(target);
        if (index !== -1) page = Math.floor(index / PAGE_SIZE) + 1;
        render();
      }
      target.scrollIntoView();
    }
    window.addEventListener("hashchange", revealHash);
    render();
    if (location.hash) {
      if (document.readyState === "complete") setTimeout(revealHash, 0);
      else window.addEventListener("load", function () { setTimeout(revealHash, 0); });
    }
  })();
  </script>
"""


def sync_library_voices(descriptions: dict[str, str], shots: list[str], check: bool = False) -> bool:
    """Keep STACKS.voiceDescriptions and STACKS.voiceHeadshots current in library.js."""
    stacks = load_stacks()
    changed = False
    if stacks.get("voiceDescriptions") != descriptions:
        stacks["voiceDescriptions"] = descriptions
        changed = True
    if stacks.get("voiceHeadshots") != shots:
        stacks["voiceHeadshots"] = shots
        changed = True
    if changed and not check:
        out = (
            "// Flip the Stock — SPX6900 Art & Culture Archive data.\n"
            "// Memes, videos, events, and community voices.\n"
            "// Optional nominated_by: \"handle\" credits a reader\u2019s pick on memes and videos.\n"
            "window.STACKS = " + json.dumps(stacks, indent=2, ensure_ascii=False) + ";\n"
        )
        LIBRARY.write_text(out, encoding="utf-8")
    return changed


def page_html(stacks: dict | None = None) -> str:
    descriptions = load_descriptions()
    shots = set(headshot_handles())
    records = collect(stacks)
    url = ORIGIN + "/aeons/"
    ld = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": "Aeons",
        "url": url,
        "description": DESCRIPTION,
        "isPartOf": {"@type": "WebSite", "name": "Flip the Stock", "url": ORIGIN + "/"},
        "inLanguage": "en",
    }
    header = sync_chrome.header("../", "Aeons", True)
    footer = sync_chrome.footer("../", True)
    total = len(records)
    total_line = '<p class="voices-total">%d %s</p>' % (total, "Aeon" if total == 1 else "Aeons")
    html = (
        '<!DOCTYPE html>\n'
        '<html lang="en">\n'
        '<head>\n'
        '  <meta charset="utf-8">\n'
        '  <meta name="viewport" content="width=device-width, initial-scale=1">\n'
        '  <title>%s</title>\n'
        '  <meta name="description" content="%s">\n'
        '  <meta name="theme-color" content="#faf8f5">\n'
        '  <link rel="canonical" href="%s">\n'
        '  <meta property="og:site_name" content="Flip the Stock">\n'
        '  <meta property="og:type" content="website">\n'
        '  <meta property="og:title" content="%s">\n'
        '  <meta property="og:description" content="%s">\n'
        '  <meta property="og:url" content="%s">\n'
        '  <meta property="og:image" content="%s/assets/og.jpg?v=3">\n'
        '  <meta name="twitter:card" content="summary_large_image">\n'
        '  <link rel="icon" href="/favicon.svg" type="image/svg+xml">\n'
        '  <link rel="icon" href="/favicon.ico" sizes="32x32">\n'
        '  <link rel="apple-touch-icon" href="/apple-touch-icon.png">\n'
        '  <link rel="stylesheet" href="../site.css">\n'
        '  <script type="application/ld+json">\n%s\n  </script>\n'
        '</head>\n'
        '<body>\n'
        '  <a class="skip" href="#main">Skip to content</a>\n'
        '  %s\n'
        '  <main id="main" class="page">\n'
        '    <div class="wrap">\n'
        '      <header class="sec-head">\n'
        '        <p class="ft-tag">Community</p>\n'
        '        <h1>Aeons</h1>\n'
        '        <p class="dek">%s</p>\n'
        '      </header>\n'
        '      <div class="voices-bar">\n'
        '%s%s'
        '      </div>\n'
        '      %s\n'
        '%s'
        '      <ol class="voices-list voices-grid">\n'
        '%s\n'
        '      </ol>\n'
        '%s'
        '    </div>\n'
        '  </main>\n'
        '  %s\n'
        '  <script src="../gallery.js"></script>\n'
        '%s'
        '</body>\n'
        '</html>\n'
        % (
            esc(TITLE), esc(DESCRIPTION), esc(url), esc(TITLE), esc(DESCRIPTION), esc(url),
            ORIGIN, json.dumps(ld, indent=2), header, esc(DEK),
            SORT_HTML, TOOLS_HTML, total_line, STATUS_HTML,
            entries_html(records, descriptions, shots), PAGER_HTML, footer, SORT_SCRIPT,
        )
    )
    return sync_chrome.bust_asset_urls(html)


def build(stacks: dict | None = None, check: bool = False) -> bool:
    descriptions = load_descriptions()
    shots = headshot_handles()
    lib_changed = sync_library_voices(descriptions, shots, check=check)
    new_html = page_html(stacks)
    old_html = PAGE.read_text(encoding="utf-8") if PAGE.exists() else ""
    page_changed = new_html != old_html
    if page_changed and not check:
        PAGE.parent.mkdir(parents=True, exist_ok=True)
        PAGE.write_text(new_html, encoding="utf-8")
    return lib_changed or page_changed


def main(argv: list[str]) -> int:
    check = "--check" in argv
    changed = build(check=check)
    if check:
        if changed:
            print("aeons/index.html is out of date")
            return 1
        print("aeons/index.html is current")
        return 0
    print("updated aeons/index.html" if changed else "aeons/index.html unchanged")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
