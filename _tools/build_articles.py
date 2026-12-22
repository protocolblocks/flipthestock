#!/usr/bin/env python3
"""Generate a static page for every article in library.js.

Run from the repo root after adding or editing articles:
    python3 _tools/build_articles.py

It writes articles/<slug>/index.html (with the shared chrome from
sync_chrome.py), writes a static page and share image for every video and meme,
refreshes sitemap.xml and /feed.xml, bakes the lists on the homepage and the
Articles, Memes, Videos and Events pages into their HTML (bake_pages.py), and removes
generated pages whose slugs are no longer in library.js. Jekyll skips
folders starting with "_", so this file is not published.
"""
from __future__ import annotations

import html
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import sync_chrome  # noqa: E402
import bake_pages  # noqa: E402
import media_pages  # noqa: E402

ORIGIN = "https://www.flipthestock.com"
SITE = "Flip the Stock"
DEFAULT_OG = ORIGIN + "/assets/og.jpg?v=3"
DEFAULT_OG_ALT = (
    "Flip the Stock on a 1970s drive-in at dusk, with a gold coin on the screen."
)
TZ = ZoneInfo("America/Edmonton")
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SCRIPT_RE = re.compile(r"<script\b[^>]*>[\s\S]*?</script>", re.I)
SAFE_PATH_RE = re.compile(r"^[A-Za-z0-9_./-]+$")
HTTPS_RE = re.compile(r"^https://[A-Za-z0-9.-]+(?:/[^\s]*)?$")


def esc(value) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def load_stacks() -> dict:
    code = r"""
const fs = require("fs");
const vm = require("vm");
const src = fs.readFileSync(process.env.LIBRARY_JS, "utf8");
const ctx = { window: {} };
vm.createContext(ctx);
vm.runInContext(src, ctx, { timeout: 5000 });
const stacks = ctx.window.STACKS || {};
if (!stacks || typeof stacks !== "object") {
  console.error("library.js did not define window.STACKS");
  process.exit(2);
}
process.stdout.write(JSON.stringify(stacks));
"""
    env = os.environ.copy()
    env["LIBRARY_JS"] = str(ROOT / "library.js")
    result = subprocess.run(
        ["node", "-e", code],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        sys.stderr.write(result.stderr or result.stdout or "node failed to parse library.js\n")
        raise SystemExit("build_articles: could not read library.js")
    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError as e:
        raise SystemExit("build_articles: node returned invalid JSON: %s" % e)
    if not isinstance(data, dict):
        raise SystemExit("build_articles: STACKS payload was not an object")
    return data


def load_articles(stacks=None) -> list:
    data = (stacks or load_stacks()).get("articles") or []
    if not isinstance(data, list):
        raise SystemExit("build_articles: window.STACKS.articles is not an array")
    return data


def valid_articles(raw) -> list:
    out = []
    seen = set()
    for item in raw:
        if not isinstance(item, dict):
            print("skipping non-object article entry")
            continue
        slug = str(item.get("slug") or "")
        if not SLUG_RE.fullmatch(slug):
            print("skipping article with invalid slug: %r" % slug)
            continue
        if slug in seen:
            print("skipping duplicate slug: %s" % slug)
            continue
        if not str(item.get("title") or "").strip():
            print("skipping article without a title: %s" % slug)
            continue
        seen.add(slug)
        out.append(item)
    out.sort(key=lambda a: str(a.get("date") or ""), reverse=True)
    return out


def format_date(iso) -> str:
    text = str(iso or "")
    try:
        d = datetime.strptime(text, "%Y-%m-%d")
    except ValueError:
        return esc(text)
    return "%s %s" % (d.day, d.strftime("%B %Y"))


TOPIC_SLUG_RE = re.compile(r"[^a-z0-9]+")
TOPIC_MARKER = "<!-- generated:topic"


def topic_slug(kicker: str) -> str:
    return TOPIC_SLUG_RE.sub("-", str(kicker or "").lower()).strip("-")


def topic_href(kicker: str, articles_prefix: str) -> str:
    slug = topic_slug(kicker)
    if not slug:
        return articles_prefix or "./"
    return "%stopic/%s/" % (articles_prefix, slug)


def topic_groups(articles: list) -> list[tuple[str, str, list]]:
    """Unique kickers with their articles, newest first, in first-appearance order."""
    groups: dict[str, list] = {}
    labels: dict[str, str] = {}
    order: list[str] = []
    for article in articles:
        label = str(article.get("kicker") or "").strip()
        slug = topic_slug(label)
        if not slug:
            continue
        if slug not in groups:
            groups[slug] = []
            labels[slug] = label
            order.append(slug)
        groups[slug].append(article)
    return [(slug, labels[slug], groups[slug]) for slug in order]


def published_time(iso) -> str:
    # Articles only store a calendar date, so publish that rather than a
    # midnight timestamp with a possibly-wrong offset.
    text = str(iso or "")
    return text if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text) else ""


def sanitize_body(raw) -> str:
    if isinstance(raw, list):
        raw = "".join(str(part or "") for part in raw)
    return SCRIPT_RE.sub("", str(raw or ""))


def article_image(article) -> tuple[str, str, bool]:
    for key in ("image", "ogImage", "og", "cover"):
        value = article.get(key)
        if not value:
            continue
        value = str(value).strip()
        if HTTPS_RE.match(value) and " " not in value:
            alt = str(article.get("image_alt") or article.get("og_image_alt") or article.get("title") or "")
            return value, alt or DEFAULT_OG_ALT, False
        path = value.lstrip("/")
        if SAFE_PATH_RE.match(path) and ".." not in path:
            alt = str(article.get("image_alt") or article.get("og_image_alt") or article.get("title") or "")
            return ORIGIN + "/" + path, alt or DEFAULT_OG_ALT, False
    return DEFAULT_OG, DEFAULT_OG_ALT, True



def local_image_path(article) -> Path | None:
    value = str(article.get("image") or "").strip().lstrip("/")
    if not value or not SAFE_PATH_RE.match(value) or ".." in value:
        return None
    path = ROOT / value
    return path if path.is_file() else None


def image_dimensions(article) -> tuple[int, int] | None:
    width = article.get("image_width")
    height = article.get("image_height")
    try:
        if int(width) > 0 and int(height) > 0:
            return int(width), int(height)
    except (TypeError, ValueError):
        pass
    path = local_image_path(article)
    if not path:
        return None
    try:
        from PIL import Image
        with Image.open(path) as im:
            return im.size
    except Exception:
        return None


def article_figure(article) -> str:
    path = local_image_path(article)
    if not path:
        return ""
    src = "/" + str(article.get("image") or "").strip().lstrip("/")
    alt = str(article.get("image_alt") or article.get("title") or "")
    dims = image_dimensions(article) or (16, 9)
    return (
        '<figure class="article-pic"><img src="%s" alt="%s" width="%s" height="%s" decoding="async" fetchpriority="high"></figure>'
        % (esc(src), esc(alt), dims[0], dims[1])
    )


def article_figure_block(article) -> str:
    figure = article_figure(article)
    return "          %s\n" % figure if figure else ""


def sources_html(article) -> str:
    sources = article.get("sources")
    if not sources:
        return ""
    if isinstance(sources, str):
        sources = [sources]
    if not isinstance(sources, list):
        return ""
    items = []
    for src in sources:
        href = ""
        label = ""
        if isinstance(src, str):
            href = src.strip()
            label = href
        elif isinstance(src, dict):
            href = str(src.get("href") or src.get("url") or "").strip()
            label = str(src.get("label") or src.get("title") or href).strip()
        if not HTTPS_RE.match(href):
            continue
        if not label:
            label = href
        items.append(
            '<li><a href="%s" target="_blank" rel="noopener noreferrer">%s</a></li>'
            % (esc(href), esc(label))
        )
    if not items:
        return ""
    return (
        '<aside class="article-sources"><h2>Sources</h2><ul>\n'
        + "\n".join(items)
        + "\n</ul></aside>"
    )


RELATED_COUNT = 4
# Relatedness points. A story counts as related at RELATED_MIN, and a past
# event or meetup is only kept when it is strongly related (STRONG_RELATED).
LINK_POINTS = 4          # one article links to the other in its text
KICKER_POINTS = 2        # same kicker (topic tag), except the broad "Community"
HEADLINE_POINTS = 3      # a shared word in title, dek or slug
HEADLINE_NAME_POINTS = 3 # a named person or group that one side puts in its headline
BODY_NAME_POINTS = 1     # a named person or group mentioned only in both texts
RELATED_MIN = 3
STRONG_RELATED = 6
GENERIC_KICKERS = {"community"}

RELATED_STOP = set("""a an the and or but of to in on at by for from with as is are was were be been being it its this that
these those they them their there here he she his her we our us you your i my me not no nor so than then
about into over after before up down out off more most some any all each every one two three new now still
what which who whom whose why how when where while if because can could would should will just also only
very own same such too do does did done has have had having said says say other another
monday tuesday wednesday thursday friday saturday sunday january february march april may june july august
september october november december jan feb mar apr jun jul aug sep sept oct nov dec
spx6900 spx aeon aeons crypto community token tokens holder holders site muststopmurad later account asked
believe day days during free group held little market markets people posted posting sell sold something spent
week weeks year years""".split())
RELATED_WORD_RE = re.compile(r"[a-z0-9]+")
RELATED_NAME_RE = re.compile(r"^[\"“‘'(\[]*(@?)([A-Za-z][A-Za-z0-9_]*)")
RELATED_SENTENCE_RE = re.compile(r"(?<=[.!?])\s+|\n+")
RELATED_LINK_RE = re.compile(r'href="([^"]+)"')
RELATED_ARTICLE_PATH_RE = re.compile(r"^(?:\.\./|\./|/)*articles/([a-z0-9-]+)/?(?:[#?].*)?$")


def _related_body(article) -> str:
    raw = article.get("html")
    if isinstance(raw, list):
        return "\n".join(str(part) for part in raw)
    return str(raw or "")


def _related_plain(text: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", " ", text)).replace("’", "'")


def _related_norm(word: str) -> str:
    w = word.lower()
    if w.endswith("'s") and len(w) > 5:
        w = w[:-2]
    if w.endswith("s") and not w.endswith("ss") and len(w) >= 5:
        w = w[:-1]
    if len(w) < 3 or w in RELATED_STOP or w.isdigit():
        return ""
    return w


def _related_words(text: str) -> set:
    return {n for n in (_related_norm(w) for w in RELATED_WORD_RE.findall(_related_plain(text).lower())) if n}


def _headline_terms(article) -> set:
    return _related_words(" ".join([
        str(article.get("title") or ""),
        str(article.get("dek") or ""),
        str(article.get("slug") or "").replace("-", " "),
    ]))


def _named_terms(article) -> set:
    """Named people, groups and places: @handles and words capitalised mid-sentence."""
    out = set()
    texts = [
        _related_plain(_related_body(article)),
        _related_plain(str(article.get("title") or "")),
        _related_plain(str(article.get("dek") or "")),
    ]
    for text in texts:
        for sentence in RELATED_SENTENCE_RE.split(text):
            for i, tok in enumerate(sentence.split()):
                m = RELATED_NAME_RE.match(tok)
                if not m:
                    continue
                handle, word = m.group(1), m.group(2)
                if not word[0].isupper():
                    continue
                if i == 0 and not handle:
                    continue
                n = _related_norm(word)
                if n:
                    out.add(n)
    return out


def _article_links(article, slugs: set) -> set:
    out = set()
    for href in RELATED_LINK_RE.findall(_related_body(article)):
        m = RELATED_ARTICLE_PATH_RE.match(href.strip())
        if m and m.group(1) in slugs:
            out.add(m.group(1))
    return out


class RelatedIndex:
    """Pre-computed terms for scoring how related two articles are."""

    def __init__(self, articles: list, events=None):
        self.articles = list(articles)
        self.slugs = {str(a.get("slug") or "") for a in self.articles}
        self.headline = {a["slug"]: _headline_terms(a) for a in self.articles}
        self.names = {a["slug"]: _named_terms(a) for a in self.articles}
        self.links = {a["slug"]: _article_links(a, self.slugs) for a in self.articles}
        self.as_of = newest_date(iso_date(a.get("date")) for a in self.articles)
        self.past_events = self._past_event_slugs(events or [])

    def _past_event_slugs(self, events) -> set:
        linked = {}
        for event in events:
            if not isinstance(event, dict) or event.get("standing"):
                continue
            slug = str(event.get("article") or "")
            stamp = str(event.get("end") or event.get("start") or "")
            if not slug or not stamp:
                continue
            try:
                when = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
            except ValueError:
                continue
            if when.tzinfo is None:
                when = when.replace(tzinfo=timezone.utc)
            linked.setdefault(slug, []).append(when.astimezone(TZ).date().isoformat())
        out = set()
        for article in self.articles:
            slug = article["slug"]
            if slug in linked:
                if max(linked[slug]) < self.as_of:
                    out.add(slug)
            elif str(article.get("kicker") or "").strip().lower() == "event":
                if iso_date(article.get("date")) and iso_date(article.get("date")) < self.as_of:
                    out.add(slug)
        return out

    def score(self, current, other) -> int:
        cs, os_ = current["slug"], other["slug"]
        score = 0
        if os_ in self.links[cs] or cs in self.links[os_]:
            score += LINK_POINTS
        ck = str(current.get("kicker") or "").strip().lower()
        ok = str(other.get("kicker") or "").strip().lower()
        if ck and ck == ok and ck not in GENERIC_KICKERS:
            score += KICKER_POINTS
        head_c, head_o = self.headline[cs], self.headline[os_]
        score += HEADLINE_POINTS * len(head_c & head_o)
        for term in sorted((self.names[cs] & self.names[os_]) - (head_c & head_o)):
            score += HEADLINE_NAME_POINTS if (term in head_c or term in head_o) else BODY_NAME_POINTS
        return score


def related_articles(article, articles, events=None, index=None, count: int = RELATED_COUNT) -> list:
    """Pick the stories for the "More from Flip the Stock" block.

    Related stories come first (highest score, then newest, then slug). Past
    events and meetups are left out unless strongly related. Any empty slots
    are filled with the newest remaining stories, so there are always `count`
    when enough articles exist. Everything is derived from library.js, so the
    output does not change from one day to the next.
    """
    index = index or RelatedIndex(articles, events)
    slug = article.get("slug")
    scored = []
    for position, other in enumerate(articles):
        if other.get("slug") == slug:
            continue
        score = index.score(article, other)
        if other.get("slug") in index.past_events and score < STRONG_RELATED:
            continue
        scored.append((score, position, str(other.get("slug") or ""), other))
    related = sorted((row for row in scored if row[0] >= RELATED_MIN), key=lambda r: (-r[0], r[1], r[2]))
    picks = [row[3] for row in related[:count]]
    chosen = {item.get("slug") for item in picks}
    for row in sorted(scored, key=lambda r: (r[1], r[2])):
        if len(picks) >= count:
            break
        if row[3].get("slug") in chosen:
            continue
        picks.append(row[3])
        chosen.add(row[3].get("slug"))
    return picks


def related_html(article, articles, events=None, index=None) -> str:
    more = related_articles(article, articles, events, index)
    if not more:
        return ""
    teasers = []
    for item in more:
        href = "../%s/" % item["slug"]
        stamp = format_date(item.get("date")) if item.get("date") else ""
        stamp_html = ('<p class="ft-stamp">%s</p>' % stamp) if stamp else ""
        teasers.append(
            '<article class="ft-teaser"><a href="%s">'
            '<p class="ft-tag">%s</p><h3>%s</h3>'
            '<p class="ft-dek">%s</p></a>'
            '%s</article>'
            % (
                esc(href),
                esc(item.get("kicker") or "Latest"),
                esc(item.get("title") or ""),
                esc(item.get("dek") or ""),
                stamp_html,
            )
        )
    return (
        '<section class="ft-slice related-slice" aria-label="More from Flip the Stock">'
        '<h2 class="ft-slice-head"><a href="../">More from Flip the Stock</a></h2>'
        '<div class="ft-row">' + "".join(teasers) + "</div></section>"
    )


def json_ld(article, url, description, image) -> str:
    data = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": article.get("title") or "",
        "description": description,
        "inLanguage": "en",
        "mainEntityOfPage": url,
        "url": url,
        "image": image,
        "author": {"@type": "Organization", "name": SITE, "url": ORIGIN + "/"},
        "publisher": {"@type": "Organization", "name": SITE, "url": ORIGIN + "/"},
        "isPartOf": {"@type": "WebSite", "name": SITE, "url": ORIGIN + "/"},
    }
    published = published_time(article.get("date"))
    if published:
        data["datePublished"] = published
    elif article.get("date"):
        data["datePublished"] = article["date"]
    raw = json.dumps(data, ensure_ascii=True, indent=2)
    return raw.replace("<", "\\u003c")


# Voices in this story: X handles quoted or credited in an article.
# library.js stores them without the @ (a leading @ is tolerated).
HANDLE_RE = re.compile(r"^[A-Za-z0-9_]{1,15}$")
EXCLUDED_VOICES = {"flipthestock"}
SHARE_LIMIT = 280   # X counts every link as 23 characters
SHARE_URL_WEIGHT = 23
MAX_SHARE_VOICES = 5


def article_voices(article) -> list[str]:
    """Clean, de-duplicated X handles from article["voices"], never FlipTheStock."""
    raw = article.get("voices") if isinstance(article, dict) else None
    if isinstance(raw, str):
        raw = [raw]
    if not isinstance(raw, list):
        return []
    out: list[str] = []
    seen: set[str] = set()
    for item in raw:
        if not isinstance(item, str):
            continue
        handle = item.strip().lstrip("@").strip()
        key = handle.lower()
        if not HANDLE_RE.fullmatch(handle) or key in EXCLUDED_VOICES or key in seen:
            continue
        seen.add(key)
        out.append(handle)
    return out


def _x_len(text: str) -> int:
    # X counts code points; emoji and CJK count as 2, which this covers conservatively.
    return sum(2 if ord(ch) > 0x10FF else 1 for ch in text)


def share_text(title: str, voices: list[str]) -> str:
    """Share on X text: the headline, plus " — with @a @b" when there are voices.

    Keeps headline + " " + link within X's 280 characters, adding handles in
    order and stopping before any that would not fit or pass MAX_SHARE_VOICES.
    """
    title = str(title or "")
    budget = SHARE_LIMIT - SHARE_URL_WEIGHT - 1
    chosen: list[str] = []
    for handle in voices[:MAX_SHARE_VOICES]:
        candidate = title + " — with " + " ".join("@" + h for h in chosen + [handle])
        if _x_len(candidate) > budget:
            break
        chosen.append(handle)
    if not chosen:
        return title
    return title + " — with " + " ".join("@" + h for h in chosen)


def voices_html(voices: list[str], prefix: str = "../../") -> str:
    """Each handle links to its entry on /voices/; a small X link beside it opens the profile."""
    if not voices:
        return ""
    links = ", ".join(
        '<a href="%svoices/#%s">@%s</a> '
        '<a class="voice-x" href="https://x.com/%s" target="_blank" rel="noopener noreferrer" '
        'aria-label="@%s on X" title="@%s on X">X<span aria-hidden="true">&#8599;</span></a>'
        % (esc(prefix), esc(h.lower()), esc(h), esc(h), esc(h), esc(h))
        for h in voices
    )
    return '          <p class="article-voices">Voices in this story: %s</p>\n' % links



def _discussion_text(value) -> str:
    return value.strip() if isinstance(value, str) else ""


def _discussion_https(value) -> str:
    url = _discussion_text(value)
    return url if HTTPS_RE.match(url) else ""


def known_voice_anchors(articles) -> set[str]:
    """Lowercase handles that have an entry (id) on /voices/."""
    known: set[str] = set()
    for other in articles or []:
        for handle in article_voices(other):
            known.add(handle.lower())
    return known


def reader_replies(article) -> list[dict]:
    """Clean reader_replies: [{"handle", "quote", "url"}], never FlipTheStock."""
    raw = article.get("reader_replies") if isinstance(article, dict) else None
    if not isinstance(raw, list):
        return []
    out: list[dict] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        handle = _discussion_text(item.get("handle")).lstrip("@").strip()
        quote = _discussion_text(item.get("quote"))
        if not HANDLE_RE.fullmatch(handle) or handle.lower() in EXCLUDED_VOICES or not quote:
            continue
        out.append({"handle": handle, "quote": quote, "url": _discussion_https(item.get("url"))})
    return out


def discussion_reply_intent(slug: str) -> str:
    """X composer pre-filled with @BankerHQ and the article's canonical URL."""
    prefill = "@BankerHQ %s/articles/%s/ " % (ORIGIN, slug)
    return "https://x.com/intent/tweet?text=" + _q(prefill)


def discussion_html(article, known_voices=None, prefix: str = "../../") -> str:
    """"Join the discussion" box, only for articles with discussion_question or discussion_url.

    Returns "" when neither field is set, so older articles stay unchanged.
    """
    if not isinstance(article, dict):
        return ""
    question = _discussion_text(article.get("discussion_question"))
    thread = _discussion_https(article.get("discussion_url"))
    if not question and not thread:
        return ""
    slug = article["slug"]
    lines = [
        '          <section class="article-discussion" aria-labelledby="discussion-heading">',
        '            <h2 id="discussion-heading">Join the discussion</h2>',
    ]
    if question:
        lines.append('            <p class="article-discussion-question">%s</p>' % esc(question))
    actions = []
    if thread:
        actions.append(
            '<a class="article-discussion-link" href="%s" target="_blank" rel="noopener noreferrer">'
            'See the conversation on X<span aria-hidden="true">&#8599;</span></a>' % esc(thread)
        )
    actions.append(
        '<a class="btn article-discussion-reply" href="%s" target="_blank" rel="noopener noreferrer">'
        "Reply with your view</a>" % esc(discussion_reply_intent(slug))
    )
    lines.append('            <p class="article-discussion-actions">%s</p>' % " ".join(actions))
    replies = reader_replies(article)
    if replies:
        known = known_voices if known_voices is not None else set()
        items = []
        for reply in replies:
            key = reply["handle"].lower()
            href = "%svoices/#%s" % (prefix, key) if key in known else "%svoices/" % prefix
            quote = reply["quote"]
            if not quote.startswith(("\u201c", '"')):
                quote = "\u201c" + quote
            if not quote.endswith(("\u201d", '"')):
                quote = quote + "\u201d"
            items.append(
                '<li><span class="article-discussion-quote">%s</span> '
                '<a href="%s">@%s</a></li>' % (esc(quote), esc(href), esc(reply["handle"]))
            )
        lines.append('            <div class="article-discussion-replies">')
        lines.append('              <h3>What readers said</h3>')
        lines.append("              <ul>\n                %s\n              </ul>" % "\n                ".join(items))
        lines.append("            </div>")
    lines.append("          </section>")
    return "\n".join(lines) + "\n"


def page_html(article, articles, related_index=None) -> str:
    slug = article["slug"]
    title = str(article.get("title") or "")
    dek = str(article.get("dek") or "")
    kicker = str(article.get("kicker") or "Articles")
    page_title = "%s — %s" % (title, SITE)
    description = dek or (
        "A written piece on SPX6900, filed on Flip the Stock. "
        "A community site. Not financial advice."
    )
    url = "%s/articles/%s/" % (ORIGIN, slug)
    image, image_alt, is_default_image = article_image(article)
    published = published_time(article.get("date"))
    date_label = format_date(article.get("date")) if article.get("date") else ""
    body = sanitize_body(article.get("html"))
    sources = sources_html(article)
    gatherings_link = (
        '<a class="back" href="../../events/">See all gatherings</a> '
        if kicker.strip().lower() == "event"
        else ""
    )
    article_foot = (
        '<p class="article-foot">Nothing here is an offer or financial advice. '
        '%s<a class="back" href="../">All articles</a></p>' % gatherings_link
    )
    voices = article_voices(article)
    share_x = (
        "https://x.com/intent/post?text="
        + _q(share_text(title, voices))
        + "&url="
        + _q(url)
    )
    prefix = "../../"
    chrome_header = sync_chrome.header(prefix, "Articles", True)
    chrome_promo = sync_chrome.promo("newsletter-email-article-%s" % slug, "article")
    chrome_footer = sync_chrome.footer(prefix, True)

    og_image_extras = ""
    if is_default_image:
        og_image_extras = """
  <meta property="og:image:type" content="image/jpeg">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">"""
    else:
        dims = image_dimensions(article)
        extras = ['  <meta property="og:image:type" content="image/jpeg">']
        if dims:
            extras.append('  <meta property="og:image:width" content="%s">' % dims[0])
            extras.append('  <meta property="og:image:height" content="%s">' % dims[1])
        og_image_extras = "\n" + "\n".join(extras)

    published_meta = ""
    if published:
        published_meta = (
            '\n  <meta property="article:published_time" content="%s">' % esc(published)
        )

    byline_date = (
        '<span class="byline-date">%s</span>' % date_label if date_label else ""
    )

    html = """%s
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>%s</title>
  <meta name="description" content="%s">
  <meta name="robots" content="index, follow">
  <meta name="theme-color" content="#fff1e5">
  <link rel="canonical" href="%s">
  %s
  <meta property="og:site_name" content="%s">
  <meta property="og:type" content="article">
  <meta property="og:locale" content="en_US">
  <meta property="og:title" content="%s">
  <meta property="og:description" content="%s">
  <meta property="og:url" content="%s">
  <meta property="og:image" content="%s">%s
  <meta property="og:image:alt" content="%s">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="%s">
  <meta name="twitter:description" content="%s">
  <meta name="twitter:image" content="%s">
  <meta name="twitter:image:alt" content="%s">%s
  <link rel="icon" href="/favicon.svg" type="image/svg+xml">
  <link rel="icon" href="/favicon.ico" sizes="32x32">
  <link rel="apple-touch-icon" href="/apple-touch-icon.png">
  <link rel="stylesheet" href="../../site.css">
  <script type="application/ld+json">
  %s
  </script>
</head>
<body>
  <a class="skip" href="#main">Skip to content</a>
  %s
  <main id="main" class="page">
    <div class="wrap">
      <div class="article-layout">
        <article class="article">
          <p class="article-tag"><a class="ft-tag" href="%s">%s</a></p>
          <h1>%s</h1>
          <p class="article-dek">%s</p>
          <div class="byline">
            <p><b>Flip the Stock</b>%s</p>
            <p class="share">
              <a href="%s" target="_blank" rel="noopener noreferrer">Share on X</a>
              <button type="button" class="share-copy" data-url="%s">Copy link</button>
            </p>
          </div>
%s%s          <div class="article-body">
            %s
          </div>
          %s
          %s
          <p class="article-correction">Spotted an error? <a href="../../contact/">Send a correction</a></p>
%s        </article>
        <aside class="rail" id="article-rail" aria-label="More on this site"></aside>
      </div>
      %s
    </div>
  </main>
  %s

  %s
  <script src="../../library.js"></script>
  <script src="../../stacks.js"></script>
  <script src="../../edition.js"></script>
  <script src="../../ticker.js"></script>
  <script>
    if (typeof renderRail === "function") {
      renderRail(document.getElementById("article-rail"), "../../");
    }
    (function () {
      var copy = document.querySelector(".share-copy");
      if (!copy) return;
      copy.addEventListener("click", function () {
        var shareUrl = copy.getAttribute("data-url");
        if (navigator.clipboard) {
          navigator.clipboard.writeText(shareUrl).then(function () {
            copy.textContent = "Link copied";
          });
        }
      });
    })();
  </script>
  <script data-goatcounter="https://flipthestock.goatcounter.com/count"
          async src="//gc.zgo.at/count.js"></script>
</body>
</html>
""" % (
        "%s slug=\"%s\" -->" % (sync_chrome.ARTICLE_MARKER, slug),
        esc(page_title),
        esc(description),
        esc(url),
        sync_chrome.RSS_LINK,
        esc(SITE),
        esc(page_title),
        esc(description),
        esc(url),
        esc(image),
        og_image_extras,
        esc(image_alt),
        esc(page_title),
        esc(description),
        esc(image),
        esc(image_alt),
        published_meta,
        json_ld(article, url, description, image),
        chrome_header,
        esc(topic_href(kicker, "../")),
        esc(kicker),
        esc(title),
        esc(dek),
        byline_date,
        esc(share_x),
        esc(url),
        voices_html(voices),
        article_figure_block(article),
        body,
        sources,
        article_foot,
        discussion_html(article, known_voice_anchors(articles)),
        related_html(article, articles, index=related_index),
        chrome_promo,
        chrome_footer,
    )
    return sync_chrome.bust_asset_urls(html)



def _q(value: str) -> str:
    # application/x-www-form-urlencoded, matching encodeURIComponent for share links
    from urllib.parse import quote
    return quote(value, safe="-_.!~*'()")


def write_if_changed(path: Path, text: str) -> bool:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_text() == text:
        return False
    path.write_text(text)
    return True


def remove_stale(keep: set[str]) -> list[str]:
    removed = []
    root = ROOT / "articles"
    if not root.is_dir():
        return removed
    for path in sorted(root.iterdir()):
        index = path / "index.html"
        if not path.is_dir() or not index.is_file():
            continue
        if path.name in keep:
            continue
        try:
            text = index.read_text()
        except OSError:
            continue
        if sync_chrome.ARTICLE_MARKER not in text:
            continue
        index.unlink()
        try:
            path.rmdir()
        except OSError:
            pass
        removed.append(path.name)
    return removed


def topic_page_html(slug: str, label: str, group: list) -> str:
    title = "%s — %s" % (label, SITE)
    description = (
        "Articles tagged %s, filed newest first. A community site. Not financial advice."
        % label
    )
    url = "%s/articles/topic/%s/" % (ORIGIN, slug)
    prefix = "../../../"
    chrome_header = sync_chrome.header(prefix, "Articles", True)
    chrome_promo = sync_chrome.promo("newsletter-email-topic-%s" % slug, "articles")
    chrome_footer = sync_chrome.footer(prefix, True)
    og_image = ORIGIN + "/assets/card-articles.jpg"
    og_alt = "Flip the Stock Articles, with a newspaper page of headline and columns."
    ld = json.dumps(
        {
            "@context": "https://schema.org",
            "@type": "CollectionPage",
            "name": label,
            "url": url,
            "description": description,
            "isPartOf": {"@type": "WebSite", "name": SITE, "url": ORIGIN + "/"},
            "inLanguage": "en",
        },
        ensure_ascii=True,
        indent=2,
    ).replace("<", "\\u003c")
    html = """%s slug="%s" -->
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>%s</title>
  <meta name="description" content="%s">
  <meta name="robots" content="index, follow">
  <meta name="theme-color" content="#fff1e5">
  <link rel="canonical" href="%s">
  %s
  <meta property="og:site_name" content="%s">
  <meta property="og:type" content="website">
  <meta property="og:locale" content="en_US">
  <meta property="og:title" content="%s">
  <meta property="og:description" content="%s">
  <meta property="og:url" content="%s">
  <meta property="og:image" content="%s">
  <meta property="og:image:type" content="image/jpeg">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta property="og:image:alt" content="%s">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="%s">
  <meta name="twitter:description" content="%s">
  <meta name="twitter:image" content="%s">
  <meta name="twitter:image:alt" content="%s">
  <link rel="icon" href="/favicon.svg" type="image/svg+xml">
  <link rel="icon" href="/favicon.ico" sizes="32x32">
  <link rel="apple-touch-icon" href="/apple-touch-icon.png">
  <link rel="stylesheet" href="../../../site.css">
  <script type="application/ld+json">
  %s
  </script>
</head>
<body>
  <a class="skip" href="#main">Skip to content</a>
  %s
  <main id="main" class="page">
    <div class="wrap">
      <header class="sec-head">
      <p class="ft-tag"><a href="../../">Articles</a></p>
      <h1>%s</h1>
      <p class="dek">Filed newest first.</p>
      </header>
      <div class="sec-layout">
        <div class="sec-main">
          <div class="shelf" id="stack"></div>
        </div>
        <aside class="rail" id="rail" aria-label="More on this site"></aside>
      </div>
    </div>
  </main>
  %s

  %s
  <script src="../../../library.js"></script>
  <script src="../../../stacks.js"></script>
  <script>renderArticles(document.getElementById("stack"), { topic: "%s", hrefPrefix: "../../" }); renderRail(document.getElementById("rail"), "../../../");</script>
  <script src="../../../edition.js"></script>
  <script src="../../../ticker.js"></script>
  <script data-goatcounter="https://flipthestock.goatcounter.com/count"
          async src="//gc.zgo.at/count.js"></script>
</body>
</html>
""" % (
        TOPIC_MARKER,
        esc(slug),
        esc(title),
        esc(description),
        esc(url),
        sync_chrome.RSS_LINK,
        esc(SITE),
        esc(title),
        esc(description),
        esc(url),
        esc(og_image),
        esc(og_alt),
        esc(title),
        esc(description),
        esc(og_image),
        esc(og_alt),
        ld,
        chrome_header,
        esc(label),
        chrome_promo,
        chrome_footer,
        esc(slug),
    )
    return sync_chrome.bust_asset_urls(html)


def write_topic_pages(articles: list) -> tuple[int, int]:
    written = 0
    groups = topic_groups(articles)
    keep = {slug for slug, _label, _group in groups}
    for slug, label, group in groups:
        dest = ROOT / "articles" / "topic" / slug / "index.html"
        if write_if_changed(dest, topic_page_html(slug, label, group)):
            written += 1
            print("wrote articles/topic/%s/index.html" % slug)
        else:
            print("unchanged articles/topic/%s/index.html" % slug)
    return written, len(groups)


def remove_stale_topics(keep: set[str]) -> list[str]:
    removed = []
    root = ROOT / "articles" / "topic"
    if not root.is_dir():
        return removed
    for path in sorted(root.iterdir()):
        index = path / "index.html"
        if not path.is_dir() or not index.is_file():
            continue
        if path.name in keep:
            continue
        try:
            text = index.read_text()
        except OSError:
            continue
        if TOPIC_MARKER not in text:
            continue
        index.unlink()
        try:
            path.rmdir()
        except OSError:
            pass
        removed.append(path.name)
    return removed


DATE_RE = re.compile(r"(\d{4}-\d{2}-\d{2})")

# Section pages that should always appear in the sitemap. lastmod is kept
# from the existing file when we cannot derive a newer date from library.js.
STATIC_SITEMAP = [
    ("/archive/", "2026-12-21"),
    ("/explained/", "2026-11-25"),
    ("/market-data/", "2026-11-26"),
    ("/diamond-hands/", "2026-12-09"),
    ("/sources/", "2026-12-09"),
    ("/voices/", "2026-12-15"),
    ("/contact/", "2026-11-24"),
]


def iso_date(value) -> str:
    text = str(value or "")
    m = DATE_RE.search(text)
    return m.group(1) if m else ""


def article_date(article) -> str:
    date = iso_date(article.get("date"))
    return date or datetime.now(timezone.utc).date().isoformat()


def newest_date(values) -> str:
    dates = [d for d in values if d]
    return max(dates) if dates else ""


def existing_lastmods() -> dict:
    path = ROOT / "sitemap.xml"
    if not path.exists():
        return {}
    return dict(re.findall(
        r"<loc>https://www\.flipthestock\.com([^<]*)</loc>\s*<lastmod>([^<]+)</lastmod>",
        path.read_text(),
    ))


def lastmod_for(path: str, derived: str, previous: dict, fallback: str = "") -> str:
    candidates = [derived, previous.get(path, ""), fallback]
    return newest_date(candidates) or datetime.now(timezone.utc).date().isoformat()


def sitemap_url(path: str, lastmod: str) -> str:
    return (
        "  <url>\n    <loc>%s%s</loc>\n    <lastmod>%s</lastmod>\n  </url>\n"
        % (ORIGIN, path, lastmod)
    )


def data_pages_date() -> str:
    """Newest figure date behind the Diamond Hands Report, for its sitemap lastmod."""
    dates = []
    for name in ("diamond-hands.json", "holding-periods.json"):
        try:
            data = json.loads((ROOT / "data" / name).read_text())
        except (OSError, ValueError):
            continue
        dates.append(iso_date(data.get("as_of")))
        for coin in data.get("coins", []) if isinstance(data.get("coins"), list) else []:
            dates.append(iso_date(coin.get("as_of")))
    return newest_date(dates)


def update_sitemap(articles: list, stacks: dict) -> bool:
    previous = existing_lastmods()
    memes = stacks.get("memes") or []
    videos = stacks.get("videos") or []
    meme_dates = [iso_date(m.get("src") or "") for m in memes if isinstance(m, dict)]
    video_dates = [
        iso_date(v.get("poster") or v.get("note") or "")
        for v in videos if isinstance(v, dict)
    ]
    article_dates = [article_date(a) for a in articles]
    newest_article = newest_date(article_dates)
    home_date = lastmod_for(
        "/",
        newest_date(article_dates + meme_dates + video_dates),
        previous,
        "2026-11-25",
    )
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>\n',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n',
        sitemap_url("/", home_date),
        sitemap_url("/articles/", lastmod_for("/articles/", newest_article, previous, newest_article)),
    ]
    for article in articles:
        lines.append(sitemap_url("/articles/%s/" % article["slug"], article_date(article)))
    for slug, _label, group in topic_groups(articles):
        path = "/articles/topic/%s/" % slug
        newest = newest_date(article_date(a) for a in group)
        lines.append(sitemap_url(path, lastmod_for(path, newest, previous, newest)))
    meme_items = media_pages.valid_memes(stacks if isinstance(stacks, dict) else {})
    video_items = media_pages.valid_videos(stacks if isinstance(stacks, dict) else {})
    mslugs = media_pages.meme_slugs(meme_items)
    vslugs = media_pages.video_slugs(video_items)
    lines.append(sitemap_url("/memes/", lastmod_for("/memes/", newest_date(meme_dates), previous, "2026-11-23")))
    for path, lastmod in media_pages.sitemap_entries([], meme_items, {}, mslugs):
        lines.append(sitemap_url(path, lastmod_for(path, lastmod, previous, lastmod)))
    lines.append(sitemap_url("/videos/", lastmod_for("/videos/", newest_date(video_dates), previous, "2026-11-23")))
    for path, lastmod in media_pages.sitemap_entries(video_items, [], vslugs, {}):
        lines.append(sitemap_url(path, lastmod_for(path, lastmod, previous, lastmod)))
    # Event dates are occurrence times, not page-edit dates, so keep the
    # existing lastmod unless the sitemap was missing this URL.
    lines.append(sitemap_url("/events/", lastmod_for("/events/", "", previous, "2026-11-24")))
    data_date = data_pages_date()
    for path, fallback in STATIC_SITEMAP:
        derived = data_date if path in ("/diamond-hands/", "/sources/") else ""
        lines.append(sitemap_url(path, lastmod_for(path, derived, previous, fallback)))
    lines.append(sitemap_url("/feed.xml", lastmod_for("/feed.xml", newest_article, previous, newest_article)))
    lines.append("</urlset>\n")
    return write_if_changed(ROOT / "sitemap.xml", "".join(lines))


def rfc822(iso_date: str) -> str:
    try:
        d = datetime.strptime(iso_date, "%Y-%m-%d")
    except ValueError:
        d = datetime.now(timezone.utc)
        return format_datetime(d)
    return format_datetime(datetime(d.year, d.month, d.day, tzinfo=timezone.utc))


def cdata(text: str) -> str:
    return "<![CDATA[" + str(text or "").replace("]]>", "]]]]><![CDATA[>") + "]]>"


def feed_item(article) -> str:
    url = "%s/articles/%s/" % (ORIGIN, article["slug"])
    title = str(article.get("title") or "Untitled")
    dek = str(article.get("dek") or "")
    body = sanitize_body(article.get("html"))
    encoded = ""
    if dek:
        encoded += "<p>%s</p>\n" % esc(dek)
    if body:
        encoded += body
    if not encoded:
        encoded = "<p>%s</p>" % esc(title)
    pub = rfc822(article_date(article))
    desc = dek or title
    return (
        "    <item>\n"
        "      <title>%s</title>\n"
        "      <link>%s</link>\n"
        "      <guid isPermaLink=\"true\">%s</guid>\n"
        "      <pubDate>%s</pubDate>\n"
        "      <description>%s</description>\n"
        "      <content:encoded>%s</content:encoded>\n"
        "    </item>\n"
        % (esc(title), esc(url), esc(url), esc(pub), esc(desc), cdata(encoded))
    )


def write_feed(articles: list) -> bool:
    items = articles[:20]
    newest = article_date(items[0]) if items else datetime.now(timezone.utc).date().isoformat()
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0" xmlns:content="http://purl.org/rss/1.0/modules/content/" '
        'xmlns:atom="http://www.w3.org/2005/Atom">\n'
        "  <channel>\n"
        "    <title>%s</title>\n"
        "    <link>%s/</link>\n"
        "    <description>%s</description>\n"
        "    <language>en-us</language>\n"
        "    <lastBuildDate>%s</lastBuildDate>\n"
        '    <atom:link href="%s/feed.xml" rel="self" type="application/rss+xml"/>\n'
        "%s"
        "  </channel>\n"
        "</rss>\n"
        % (
            esc(SITE),
            ORIGIN,
            esc("Written pieces from Flip the Stock, a user community site for SPX6900. Not financial advice."),
            esc(rfc822(newest)),
            ORIGIN,
            "".join(feed_item(a) for a in items),
        )
    )
    return write_if_changed(ROOT / "feed.xml", xml)


def validate_xml(path: Path) -> None:
    import xml.etree.ElementTree as ET
    try:
        ET.parse(path)
    except ET.ParseError as e:
        raise SystemExit("build_articles: %s is not well-formed XML: %s" % (path.name, e))


def main() -> int:
    stacks = load_stacks()
    articles = valid_articles(load_articles(stacks))
    if not articles:
        raise SystemExit("build_articles: no valid articles found in library.js")
    written = 0
    related_index = RelatedIndex(articles, stacks.get("events") or [])
    for article in articles:
        dest = ROOT / "articles" / article["slug"] / "index.html"
        if write_if_changed(dest, page_html(article, articles, related_index)):
            written += 1
            print("wrote articles/%s/index.html" % article["slug"])
        else:
            print("unchanged articles/%s/index.html" % article["slug"])
    removed = remove_stale({a["slug"] for a in articles})
    for slug in removed:
        print("removed stale articles/%s/" % slug)
    import build_voices  # noqa: E402  (imports this module)
    if build_voices.build(stacks=stacks):
        print("wrote voices/index.html")
    else:
        print("unchanged voices/index.html")
    topic_written, topic_total = write_topic_pages(articles)
    topic_removed = remove_stale_topics({slug for slug, _label, _group in topic_groups(articles)})
    for slug in topic_removed:
        print("removed stale articles/topic/%s/" % slug)
    if update_sitemap(articles, stacks):
        print("updated sitemap.xml")
    else:
        print("sitemap.xml already current")
    if write_feed(articles):
        print("updated feed.xml")
    else:
        print("feed.xml already current")
    validate_xml(ROOT / "sitemap.xml")
    validate_xml(ROOT / "feed.xml")
    try:
        baked = bake_pages.bake()
    except bake_pages.BakeError as e:
        raise SystemExit("build_articles: %s" % e)
    for page in bake_pages.all_pages():
        print("%s %s" % ("baked" if page in baked else "unchanged", page))
    print("articles: %s written, %s unchanged, %s removed" % (
        written, len(articles) - written, len(removed)))
    print("topics: %s written, %s unchanged, %s removed" % (
        topic_written, topic_total - topic_written, len(topic_removed)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
