#!/usr/bin/env python3
"""Build /voices/: the community members quoted in Flip the Stock stories.

Run from the repo root:
    python3 _tools/build_voices.py          # rewrite voices/index.html
    python3 _tools/build_voices.py --check  # exit 1 if the page is out of date

The page is built from the "voices" arrays on article entries in library.js
(window.STACKS.articles): one entry per X handle, never FlipTheStock, with a
one-line description from data/voices.json and the stories the handle appears
in, newest first. Entries are ordered by most recent appearance.
build_articles.py calls build() on every run, so the daily article build keeps
the page current without manual work. A handle with no description in
data/voices.json gets the fallback line below, and the build prints a note.
Jekyll skips folders starting with "_", so this file is not published.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import build_articles as articles_build
import sync_chrome

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "voices" / "index.html"
DESCRIPTIONS = ROOT / "data" / "voices.json"
FALLBACK = "Quoted in SPX6900 community stories."
ORIGIN = articles_build.ORIGIN
TITLE = "Voices — Flip the Stock"
DESCRIPTION = (
    "The community members quoted in Flip the Stock stories, with the stories each one appears in. "
    "A community site. Not financial advice."
)
DEK = (
    "These are the community members quoted in Flip the Stock stories. "
    "Each entry links to the stories they appear in, newest first."
)


def voice_anchor(handle: str) -> str:
    return str(handle).lower()


def load_descriptions() -> dict[str, str]:
    if not DESCRIPTIONS.exists():
        return {}
    try:
        raw = json.loads(DESCRIPTIONS.read_text())
    except (OSError, ValueError):
        return {}
    if not isinstance(raw, dict):
        return {}
    out = {}
    for key, value in raw.items():
        if str(key) == "_note" or not isinstance(value, str) or not value.strip():
            continue
        out[str(key).strip().lstrip("@").lower()] = value.strip()
    return out


def collect(articles: list) -> list[dict]:
    """One record per handle: {handle, stories: [article...]}, newest story first.

    Records are ordered by most recent appearance, then by number of stories,
    then alphabetically. Handles are matched case-insensitively; the spelling
    from the newest appearance is shown.
    """
    order = sorted(
        articles,
        key=lambda a: str(a.get("date") or ""),
        reverse=True,
    )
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


def x_link(handle: str, prefix_class: str = "voice-x") -> str:
    e = articles_build.esc
    return (
        '<a class="%s" href="https://x.com/%s" target="_blank" rel="noopener noreferrer" '
        'aria-label="@%s on X" title="@%s on X">X<span aria-hidden="true">&#8599;</span></a>'
        % (prefix_class, e(handle), e(handle), e(handle))
    )


def entries_html(records: list[dict], descriptions: dict[str, str]) -> str:
    e = articles_build.esc
    out = []
    for rec in records:
        handle = rec["handle"]
        anchor = voice_anchor(handle)
        desc = descriptions.get(handle.lower(), FALLBACK)
        stories = []
        for article in rec["stories"]:
            date = str(article.get("date") or "")
            label = articles_build.format_date(date) if date else ""
            stamp = (
                ' <time class="voice-date" datetime="%s">%s</time>' % (e(date), e(label)) if label else ""
            )
            stories.append(
                '            <li><a href="../articles/%s/">%s</a>%s</li>'
                % (e(article["slug"]), e(article.get("title") or ""), stamp)
            )
        count = len(rec["stories"])
        out.append(
            '        <li class="voice-entry" id="%s">\n'
            '          <h2 class="voice-handle"><a class="voice-self" href="#%s">@%s</a> %s</h2>\n'
            '          <p class="voice-desc">%s</p>\n'
            '          <p class="voice-count">%s</p>\n'
            '          <ul class="voice-stories">\n%s\n          </ul>\n'
            "        </li>"
            % (
                e(anchor),
                e(anchor),
                e(handle),
                x_link(handle),
                e(desc),
                "1 story" if count == 1 else "%d stories" % count,
                "\n".join(stories),
            )
        )
    return "\n".join(out)


def page_html(articles: list) -> str:
    e = articles_build.esc
    descriptions = load_descriptions()
    records = collect(articles)
    missing = [r["handle"] for r in records if r["handle"].lower() not in descriptions]
    if missing:
        print("voices: no description in data/voices.json (fallback line used): %s" % ", ".join(missing))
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

      <p class="voices-total">%(total)s</p>
      <ol class="voices-list">
%(entries)s
      </ol>
      <!-- /generated:voices -->
    </div>
  </main>
  %(promo)s

  %(footer)s
  <script src="../edition.js"></script>
  <script src="../ticker.js"></script>
  <script data-goatcounter="https://flipthestock.goatcounter.com/count"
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
        "entries": entries_html(records, descriptions),
        "promo": promo,
        "footer": footer,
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
    block = LIB_START + "  voiceDescriptions: " + body + ",\n" + LIB_END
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
