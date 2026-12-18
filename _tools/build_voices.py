#!/usr/bin/env python3
"""Build /voices/: the community members quoted in Flip the Stock stories.

Run from the repo root:
    python3 _tools/build_voices.py          # rewrite voices/index.html
    python3 _tools/build_voices.py --check  # exit 1 if the page is out of date

The page is built from the "voices" arrays on article entries in library.js
(window.STACKS.articles): one entry per X handle, never FlipTheStock, with a
one-line description from data/voices.json and the stories the handle appears
in, newest first. Entries are ordered by most recent appearance.

Redesign (Dec 15, 2026): a featured voice at the top (the most recently quoted
person who has both a description and a verified verbatim quote in
data/voices.json), then profile cards in a grid with a round headshot from
assets/voices/<handle>.jpg (or an initials monogram when there is no file),
and optional sort tabs (Newest / Most quoted / A to Z) that need JavaScript.
The list of handles that have a headshot is copied into library.js as
STACKS.voiceHeadshots so the homepage Community voices strip can show the same
headshots.
build_articles.py calls build() on every run, so the daily article build keeps
the page current without manual work. A handle with no description in
data/voices.json gets the fallback line below, and the build prints a note.
Jekyll skips folders starting with "_", so this file is not published.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import build_articles as articles_build
import sync_chrome

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "voices" / "index.html"
DESCRIPTIONS = ROOT / "data" / "voices.json"
FALLBACK = "Quoted in SPX6900 community stories."
FALLBACK_MEME = "Featured SPX6900 meme creator."
FALLBACK_VIDEO = "Featured SPX6900 video creator."
FALLBACK_MEME_VIDEO = "Featured SPX6900 meme and video creator."
# A YouTube video has no credit field; its note may name the creator's X account,
# for example "on X as @leongaban".
NOTE_X_RE = re.compile(r"\bon X as @([A-Za-z0-9_]{1,15})\b")
CREDIT_HANDLE_RE = re.compile(r"@([A-Za-z0-9_]{1,15})\b")
ORIGIN = articles_build.ORIGIN
TITLE = "Voices — Flip the Stock"
DESCRIPTION = (
    "The community members quoted in Flip the Stock stories and the creators of its featured memes and videos, "
    "with the stories, memes and videos each one appears in. "
    "A community site. Not financial advice."
)
DEK = (
    "These are the community members quoted in Flip the Stock stories, and the creators of its featured memes and videos. "
    "Each entry links to the stories, memes and videos they appear in, newest first."
)


def voice_anchor(handle: str) -> str:
    return str(handle).lower()


HEADSHOTS = ROOT / "assets" / "voices"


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


def load_quotes() -> dict[str, dict]:
    """{handle: {"quote": str, "quote_slug": str}} for entries stored as objects with a quote."""
    out = {}
    for key, value in load_data().items():
        if str(key) == "_note" or not isinstance(value, dict):
            continue
        quote = value.get("quote")
        if isinstance(quote, str) and quote.strip():
            out[_key(key)] = {"quote": quote.strip(), "quote_slug": str(value.get("quote_slug") or "").strip()}
    return out


def plain_text(markup) -> str:
    import html as _html
    if isinstance(markup, list):
        markup = " ".join(str(x) for x in markup)
    text = re.sub(r"<[^>]+>", "", str(markup or ""))
    return re.sub(r"\s+", " ", _html.unescape(text))


def verified_quote(rec: dict, quotes: dict[str, dict]):
    """(quote, article) if the stored quote appears verbatim in one of the handle's stories."""
    q = quotes.get(rec["handle"].lower())
    if not q:
        return None
    for article in rec["stories"]:
        if q["quote_slug"] and article.get("slug") != q["quote_slug"]:
            continue
        if q["quote"] in plain_text(article.get("html")):
            return q["quote"], article
    return None


def headshot_handles() -> list[str]:
    if not HEADSHOTS.is_dir():
        return []
    return sorted(p.stem.lower() for p in HEADSHOTS.glob("*.jpg") if p.is_file())


def monogram(handle: str) -> str:
    letters = [c for c in str(handle) if c.isalnum()]
    return "".join(letters[:2]).upper() or "?"


def avatar_html(handle: str, size: int, shots: set, prefix: str = "../") -> str:
    e = articles_build.esc
    key = str(handle).lower()
    if key not in shots or not re.fullmatch(r"[a-z0-9_]+", key):
        return '<span class="voice-avatar voice-monogram" aria-hidden="true">%s</span>' % e(monogram(handle))
    return (
        '<img class="voice-avatar" src="%sassets/voices/%s.jpg" alt="" width="%d" height="%d" loading="lazy" decoding="async">'
        % (prefix, e(key), size, size)
    )


def _date_rank(iso: str) -> int:
    digits = re.sub(r"\D", "", str(iso or ""))[:8]
    return int(digits) if len(digits) == 8 else 0


def media_items(stacks: dict | None = None) -> list[dict]:
    """Featured memes and videos with a credited X handle.

    Each item: {kind: "meme"|"video", handle, slug, title, date}. Slugs and dates
    follow _tools/media_pages.py, so links match the generated detail pages.
    Never FlipTheStock; YouTube videos count only when the note names an X account.
    """
    import media_pages

    stacks = stacks if stacks is not None else articles_build.load_stacks()
    out: list[dict] = []
    memes = media_pages.valid_memes(stacks)
    mslugs = media_pages.meme_slugs(memes)
    for meme in memes:
        slug = mslugs.get(media_pages.meme_key(meme))
        if not slug:
            continue
        handles = CREDIT_HANDLE_RE.findall(str(meme.get("credit") or ""))
        for handle in handles[:1]:
            if handle.lower() in articles_build.EXCLUDED_VOICES:
                continue
            out.append({
                "kind": "meme", "handle": handle, "slug": slug,
                "title": str(meme.get("caption") or "").strip(),
                "date": media_pages.entry_date(meme, "meme"),
            })
    videos = media_pages.valid_videos(stacks)
    vslugs = media_pages.video_slugs(videos)
    for video in videos:
        slug = vslugs.get(media_pages.video_key(video))
        if not slug:
            continue
        credit = str(video.get("credit") or "")
        handles = CREDIT_HANDLE_RE.findall(credit)
        if not handles and not credit and not media_pages.x_post(video):
            handles = NOTE_X_RE.findall(str(video.get("note") or ""))
        for handle in handles[:1]:
            if handle.lower() in articles_build.EXCLUDED_VOICES:
                continue
            out.append({
                "kind": "video", "handle": handle, "slug": slug,
                "title": str(video.get("title") or "").strip(),
                "date": media_pages.entry_date(video, "video"),
            })
    return out


def collect(articles: list, stacks: dict | None = None) -> list[dict]:
    """One record per handle: {handle, stories, memes, videos, ...}, newest first.

    stories are article dicts, newest story first; memes and videos are media
    items ({kind, handle, slug, title, date}), newest first. Records are ordered
    by most recent appearance across stories, memes and videos, then by total
    appearances, then alphabetically. Handles are matched case-insensitively;
    the spelling from the newest appearance is shown (a story's spelling wins a
    tie on the same day).
    """
    if stacks is None:
        stacks = articles_build.load_stacks()
    appearances = []  # (date, source_rank, seq, handle, kind, item)
    order = sorted(articles, key=lambda a: str(a.get("date") or ""), reverse=True)
    for seq, article in enumerate(order):
        for handle in articles_build.article_voices(article):
            appearances.append((str(article.get("date") or ""), 0, seq, handle, "story", article))
    for seq, item in enumerate(media_items(stacks)):
        appearances.append((str(item["date"] or ""), 1, seq, item["handle"], item["kind"], item))
    # Newest first; stable so same-day items keep their source order.
    appearances = sorted(
        enumerate(appearances),
        key=lambda ia: (-_date_rank(ia[1][0]), ia[1][1], ia[1][2], ia[0]),
    )
    appearances = [a for _i, a in appearances]
    records: dict[str, dict] = {}
    for date, _rank, _seq, handle, kind, item in appearances:
        key = handle.lower()
        rec = records.get(key)
        if rec is None:
            rec = records[key] = {
                "handle": handle, "stories": [], "memes": [], "videos": [],
                "newest": date, "_seen": set(),
            }
        bucket = {"story": "stories", "meme": "memes", "video": "videos"}[kind]
        ident = (kind, item["slug"] if kind == "story" else item["slug"])
        if ident in rec["_seen"]:
            continue
        rec["_seen"].add(ident)
        rec[bucket].append(item)
    out = []
    for rec in records.values():
        rec.pop("_seen", None)
        rec["count"] = len(rec["stories"]) + len(rec["memes"]) + len(rec["videos"])
        dates = (
            [str(a.get("date") or "") for a in rec["stories"]]
            + [str(m["date"] or "") for m in rec["memes"]]
            + [str(v["date"] or "") for v in rec["videos"]]
        )
        dates = [d for d in dates if d]
        rec["oldest"] = min(dates) if dates else ""
        out.append(rec)
    out.sort(key=lambda r: r["handle"].lower())
    out.sort(key=lambda r: r["count"], reverse=True)
    out.sort(key=lambda r: r["newest"], reverse=True)
    return out


def quoted_records(articles: list) -> list[dict]:
    """Article-only records in the original most-recently-quoted order, for the featured voice."""
    order = sorted(articles, key=lambda a: str(a.get("date") or ""), reverse=True)
    records: dict[str, dict] = {}
    for index, article in enumerate(order):
        for handle in articles_build.article_voices(article):
            key = handle.lower()
            rec = records.get(key)
            if rec is None:
                rec = records[key] = {"handle": handle, "stories": [], "first": index}
            if article not in rec["stories"]:
                rec["stories"].append(article)
    return sorted(
        records.values(),
        key=lambda r: (r["first"], -len(r["stories"]), r["handle"].lower()),
    )


def fallback_description(rec: dict) -> str:
    if rec["stories"]:
        return FALLBACK
    if rec["memes"] and rec["videos"]:
        return FALLBACK_MEME_VIDEO
    if rec["videos"]:
        return FALLBACK_VIDEO
    return FALLBACK_MEME


def x_link(handle: str, prefix_class: str = "voice-x") -> str:
    e = articles_build.esc
    return (
        '<a class="%s" href="https://x.com/%s" target="_blank" rel="noopener noreferrer" '
        'aria-label="@%s on X" title="@%s on X">X<span aria-hidden="true">&#8599;</span></a>'
        % (prefix_class, e(handle), e(handle), e(handle))
    )


MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def short_date(iso) -> str:
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", str(iso or ""))
    if not m:
        return ""
    return "%d %s %s" % (int(m.group(3)), MONTHS[int(m.group(2)) - 1], m.group(1))


def stories_html(rec: dict) -> str:
    e = articles_build.esc
    stories = []
    for article in rec["stories"]:
        date = str(article.get("date") or "")
        label = articles_build.format_date(date) if date else ""
        stamp = (
            ' <time class="voice-date" datetime="%s">%s</time>' % (e(date), e(label)) if label else ""
        )
        stories.append(
            '              <li><a href="../articles/%s/">%s</a>%s</li>'
            % (e(article["slug"]), e(article.get("title") or ""), stamp)
        )
    latest = rec["stories"][0]
    out = (
        '          <p class="voice-latest"><span class="voice-latest-label">Latest story</span>'
        '<a href="../articles/%s/">%s</a></p>\n'
        % (e(latest["slug"]), e(latest.get("title") or ""))
    )
    count = len(rec["stories"])
    if count > 1:
        out += (
            '          <details class="voice-more"><summary>All %d stories</summary>\n'
            '            <ul class="voice-stories">\n%s\n            </ul>\n'
            '          </details>\n' % (count, "\n".join(stories))
        )
    else:
        # Keep the dated story list in the markup (hidden) so the order stays checkable.
        out += (
            '          <ul class="voice-stories" hidden>\n%s\n          </ul>\n' % "\n".join(stories)
        )
    return out


MEDIA_LABELS = {"meme": ("Featured meme", "memes"), "video": ("Featured video", "videos")}


def media_html(rec: dict, kind: str) -> str:
    """Featured memes or videos on a card: newest first, linking to the detail pages."""
    e = articles_build.esc
    items = rec[kind + "s"]
    if not items:
        return ""
    label, folder = MEDIA_LABELS[kind]
    rows = []
    for item in items:
        date = str(item.get("date") or "")
        stamp_label = articles_build.format_date(date) if date else ""
        stamp = (
            ' <time class="voice-date" datetime="%s">%s</time>' % (e(date), e(stamp_label)) if stamp_label else ""
        )
        rows.append(
            '              <li><a href="../%s/%s/">%s</a>%s</li>'
            % (folder, e(item["slug"]), e(item.get("title") or ""), stamp)
        )
    head_label = label if len(items) == 1 else ("Featured %s" % folder)
    out = (
        '          <p class="voice-latest voice-media"><span class="voice-latest-label">%s</span>'
        '<a href="../%s/%s/">%s</a></p>\n'
        % (head_label, folder, e(items[0]["slug"]), e(items[0].get("title") or ""))
    )
    if len(items) > 1:
        out += (
            '          <details class="voice-more"><summary>All %d %s</summary>\n'
            '            <ul class="voice-stories voice-%s">\n%s\n            </ul>\n'
            '          </details>\n' % (len(items), folder, folder, "\n".join(rows))
        )
    else:
        out += (
            '          <ul class="voice-stories voice-%s" hidden>\n%s\n          </ul>\n' % (folder, "\n".join(rows))
        )
    return out


def entries_html(records: list[dict], descriptions: dict[str, str], shots: set, quotes: dict | None = None) -> str:
    e = articles_build.esc
    out = []
    for index, rec in enumerate(records):
        handle = rec["handle"]
        anchor = voice_anchor(handle)
        desc = descriptions.get(handle.lower()) or fallback_description(rec)
        stories = len(rec["stories"])
        count = rec["count"]
        newest = str(rec["newest"] or "")
        oldest = str(rec["oldest"] or "")
        quote = str(((quotes or {}).get(handle.lower()) or {}).get("quote") or "")
        search = " ".join(
            ["@" + handle, handle, desc, quote]
            + [str(a.get("title") or "") for a in rec["stories"]]
            + [str(m.get("title") or "") for m in rec["memes"]]
            + [str(v.get("title") or "") for v in rec["videos"]]
        )
        search = re.sub(r"\s+", " ", search).strip().lower()
        badge_bits = []
        if stories:
            badge_bits.append("Quoted in 1 story" if stories == 1 else "Quoted in %d stories" % stories)
        if rec["memes"]:
            n = len(rec["memes"])
            badge_bits.append("Featured in 1 meme" if n == 1 else "Featured in %d memes" % n)
        if rec["videos"]:
            n = len(rec["videos"])
            badge_bits.append("Featured in 1 video" if n == 1 else "Featured in %d videos" % n)
        badges = " ".join('<span class="voice-badge">%s</span>' % b for b in badge_bits)
        if short_date(oldest):
            badges += ' <span class="voice-badge voice-badge-soft">%s %s</span>' % (
                "First quoted" if stories else "First featured", e(short_date(oldest))
            )
        body = stories_html(rec) if stories else ""
        body += media_html(rec, "meme") + media_html(rec, "video")
        out.append(
            '        <li class="voice-entry" id="%s" data-newest="%d" data-count="%d" data-name="%s" data-date="%s" data-search="%s">\n'
            '          <div class="voice-top">%s\n'
            '            <h2 class="voice-handle"><a class="voice-self" href="#%s">@%s</a> %s</h2>\n'
            '          </div>\n'
            '          <p class="voice-desc">%s</p>\n'
            '%s'
            '          <p class="voice-badges">%s</p>\n'
            "        </li>"
            % (
                e(anchor),
                index,
                count,
                e(anchor),
                e(newest),
                e(search),
                avatar_html(handle, 64, shots),
                e(anchor),
                e(handle),
                x_link(handle),
                e(desc),
                body,
                badges,
            )
        )
    return "\n".join(out)


def featured_html(records: list[dict], descriptions: dict[str, str], quotes: dict, shots: set) -> str:
    e = articles_build.esc
    for rec in records:
        handle = rec["handle"]
        if handle.lower() not in descriptions:
            continue
        found = verified_quote(rec, quotes)
        if not found:
            if handle.lower() in quotes:
                print("voices: stored quote for @%s is not verbatim in its story; skipped for the featured card" % handle)
            continue
        quote, article = found
        return (
            '      <section class="voice-featured" aria-label="Featured voice">\n'
            '        <p class="ft-tag">Featured voice</p>\n'
            '        <div class="voice-featured-grid">\n'
            '          <div class="voice-featured-who">%s\n'
            '            <h2 class="voice-featured-handle"><a href="#%s">@%s</a> %s</h2>\n'
            '            <p class="voice-desc">%s</p>\n'
            '          </div>\n'
            '          <figure class="voice-featured-quote">\n'
            '            <blockquote><p>&#8220;%s&#8221;</p></blockquote>\n'
            '            <figcaption>From <a href="../articles/%s/">%s</a></figcaption>\n'
            '          </figure>\n'
            '        </div>\n'
            '      </section>\n'
            % (
                avatar_html(handle, 112, shots).replace('loading="lazy"', 'loading="eager"'),
                e(voice_anchor(handle)),
                e(handle),
                x_link(handle),
                e(descriptions[handle.lower()]),
                e(quote),
                e(article["slug"]),
                e(article.get("title") or ""),
            )
        )
    return ""


SORT_HTML = (
    '      <div class="voices-sort" role="group" aria-label="Sort voices" hidden>\n'
    '        <span class="voices-sort-label">Sort by</span>\n'
    '        <button type="button" data-sort="newest" aria-pressed="true">Newest</button>\n'
    '        <button type="button" data-sort="most" aria-pressed="false">Most quoted</button>\n'
    '        <button type="button" data-sort="az" aria-pressed="false">A&#8211;Z</button>\n'
    '      </div>\n'
)

TOOLS_HTML = (
    '      <div class="voices-search" role="search" hidden>\n'
    '        <label class="voices-search-label" for="voices-search">Search voices</label>\n'
    '        <input class="voices-search-input" id="voices-search" type="search" '
    'placeholder="Search voices by handle or topic&#8230;" autocomplete="off" spellcheck="false">\n'
    '      </div>\n'
)

STATUS_HTML = '      <p class="voices-status" role="status" aria-live="polite" hidden></p>\n'

PAGER_HTML = '      <nav class="voices-pager" aria-label="Voices pages" hidden></nav>\n'

SORT_SCRIPT = """  <script>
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
    function norm(s) { return String(s || "").toLowerCase().replace(/\\s+/g, " ").trim(); }
    function matches(el) {
      if (!query) return true;
      var hay = el.getAttribute("data-search") || norm(el.textContent);
      var words = query.split(" ");
      for (var i = 0; i < words.length; i++) {
        if (hay.indexOf(words[i]) === -1) return false;
      }
      return true;
    }
    function plural(n) { return n === 1 ? " voice" : " voices"; }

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
        status.textContent = "No voices match \\u201c" + input.value.trim() + "\\u201d";
      } else if (query && shown.length <= PAGE_SIZE) {
        status.textContent = "Showing " + shown.length + " of " + total + plural(total);
      } else {
        status.textContent = "Showing " + (start + 1) + "\\u2013" + end + " of " + shown.length + plural(shown.length)
          + (query ? " matching \\u201c" + input.value.trim() + "\\u201d" : "");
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

    // A link to /voices/#handle must land on that card, even on a later page, after
    // re-sorting, or while a search hides it.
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
      // Wait for images and late layout so the scroll lands on the card.
      if (document.readyState === "complete") setTimeout(revealHash, 0);
      else window.addEventListener("load", function () { setTimeout(revealHash, 0); });
    }
  })();
  </script>
"""


def page_html(articles: list) -> str:
    e = articles_build.esc
    descriptions = load_descriptions()
    quotes = load_quotes()
    shots = set(headshot_handles())
    records = collect(articles)
    missing = [r["handle"] for r in records if r["handle"].lower() not in descriptions]
    if missing:
        print("voices: no description in data/voices.json (fallback line used): %s" % ", ".join(missing))
    no_shot = [r["handle"] for r in records if r["handle"].lower() not in shots]
    if no_shot:
        print("voices: no headshot in assets/voices (monogram used): %s" % ", ".join(no_shot))
    url = ORIGIN + "/voices/"
    ld = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": "Voices",
        "url": url,
        "description": DESCRIPTION,
        "isPartOf": {"@type": "WebSite", "name": "Flip the Stock", "url": ORIGIN + "/"},
        "inLanguage": "en",
    }
    header = sync_chrome.header("../", "Voices", True)
    promo = sync_chrome.promo("newsletter-email-voices", "voices")
    footer = sync_chrome.footer("../", True)
    total = len(records)
    html = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>%(title)s</title>
  <meta name="description" content="%(desc)s">
  <meta name="theme-color" content="#fff1e5">
  <link rel="canonical" href="%(url)s">
  <meta property="og:site_name" content="Flip the Stock">
  <meta property="og:type" content="website">
  <meta property="og:locale" content="en_US">
  <meta property="og:title" content="%(title)s">
  <meta property="og:description" content="%(desc)s">
  <meta property="og:url" content="%(url)s">
  <meta name="twitter:card" content="summary">
  <meta name="twitter:title" content="%(title)s">
  <meta name="twitter:description" content="%(desc)s">
  <link rel="icon" href="/favicon.svg" type="image/svg+xml">
  <link rel="icon" href="/favicon.ico" sizes="32x32">
  <link rel="apple-touch-icon" href="/apple-touch-icon.png">
  <link rel="stylesheet" href="../site.css">
  <script type="application/ld+json">
%(ld)s
  </script>
  %(rss)s
</head>
<body>
  <a class="skip" href="#main">Skip to content</a>
  %(header)s
  <main id="main" class="page">
    <div class="wrap">
      <!-- generated:voices -->
      <header class="sec-head">
      <p class="ft-tag">Community</p>
      <h1>Voices</h1>
      <p class="dek">%(dek)s</p>
      </header>

%(featured)s%(story)s
      <div class="voices-bar">
      <p class="voices-total">%(total)s</p>
%(sort)s%(tools)s      </div>
%(status)s      <ol class="voices-list voices-grid">
%(entries)s
      </ol>
%(pager)s      <!-- /generated:voices -->
    </div>
  </main>
  %(promo)s

  %(footer)s
  <script src="../edition.js"></script>
  <script src="../ticker.js"></script>
%(script)s  <script data-goatcounter="https://flipthestock.goatcounter.com/count"
          async src="//gc.zgo.at/count.js"></script>
</body>
</html>
""" % {
        "title": e(TITLE),
        "desc": e(DESCRIPTION),
        "url": url,
        "ld": "\n".join("  " + line for line in json.dumps(ld, ensure_ascii=False, indent=2).splitlines()),
        "rss": sync_chrome.RSS_LINK,
        "header": header,
        "dek": e(DEK),
        "total": ("%d voice" % total) if total == 1 else ("%d voices" % total),
        "featured": featured_html(quoted_records(articles), descriptions, quotes, shots),
        "story": ("\n      " + sync_chrome.story_invite("../", panel=True) + "\n") if featured_html(quoted_records(articles), descriptions, quotes, shots) else "",
        "sort": SORT_HTML,
        "entries": entries_html(records, descriptions, shots, quotes),
        "tools": TOOLS_HTML,
        "status": STATUS_HTML,
        "pager": PAGER_HTML,
        "promo": promo,
        "footer": footer,
        "script": SORT_SCRIPT,
    }
    return sync_chrome.bust_asset_urls(html)


LIBRARY = ROOT / "library.js"
LIB_START = "  /* voiceDescriptions: generated from data/voices.json by _tools/build_voices.py. Edit data/voices.json, not here. */\n"
LIB_END = "  /* /voiceDescriptions */\n"


def sync_library_descriptions(check: bool = False) -> bool:
    """Copy data/voices.json into library.js (STACKS.voiceDescriptions) for the homepage strip."""
    text = LIBRARY.read_text()
    desc = load_descriptions()
    body = json.dumps(desc, ensure_ascii=False, indent=2).replace("\n", "\n  ")
    shots = json.dumps(headshot_handles(), ensure_ascii=False)
    block = (
        LIB_START + "  voiceDescriptions: " + body + ",\n"
        + "  /* voiceHeadshots: handles with a file in assets/voices/, generated by _tools/build_voices.py. */\n"
        + "  voiceHeadshots: " + shots + ",\n" + LIB_END
    )
    if LIB_START in text and LIB_END in text:
        start = text.index(LIB_START)
        end = text.index(LIB_END) + len(LIB_END)
        new = text[:start] + block + text[end:]
    else:
        anchor = "window.STACKS = {\n"
        if anchor not in text:
            raise SystemExit("build_voices: library.js has no window.STACKS object")
        new = text.replace(anchor, anchor + block, 1)
    if new == text:
        return False
    if not check:
        LIBRARY.write_text(new)
    return True


def build(check: bool = False, stacks: dict | None = None) -> bool:
    """Write voices/index.html if needed. Returns True if it was (or would be) changed."""
    lib_changed = sync_library_descriptions(check=check)
    stacks = articles_build.load_stacks()
    articles = articles_build.valid_articles(articles_build.load_articles(stacks))
    new = page_html(articles)
    old = PAGE.read_text() if PAGE.exists() else None
    if old == new:
        return lib_changed
    if not check:
        PAGE.parent.mkdir(parents=True, exist_ok=True)
        PAGE.write_text(new)
    return True


def main(argv: list[str]) -> int:
    check = "--check" in argv
    changed = build(check=check)
    if check:
        print("voices page out of date" if changed else "voices page is current")
        return 1 if changed else 0
    print("wrote voices/index.html" if changed else "unchanged voices/index.html")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
