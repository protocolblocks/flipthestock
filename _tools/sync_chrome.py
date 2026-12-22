#!/usr/bin/env python3
"""Single source for the site chrome (FT-style header and footer).

Run from the repo root after editing the templates below:
    python3 _tools/sync_chrome.py
It rewrites the <header class="mast"> and <footer> on every page so they never
drift. Jekyll skips folders starting with "_", so this file is not published.
"""
import hashlib
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent

VIDEO_MARKER = "<!-- generated:video"
MEME_MARKER = "<!-- generated:meme"

# file, link prefix, current nav label, newsletter input id, newsletter tag
PAGES = [
    ("index.html", "", None, "newsletter-email-home", "homepage"),
    ("memes/index.html", "../", "Memes", "newsletter-email-memes", "memes"),
    ("videos/index.html", "../", "Videos", "newsletter-email-videos", "videos"),
    ("events/index.html", "../", "Events", "newsletter-email-events", "events"),
    ("voices/index.html", "../", "Voices", "newsletter-email-voices", "voices"),
    ("explained/index.html", "../", "Explained", "newsletter-email-explained", "learn"),
    ("contact/index.html", "../", None, "newsletter-email-contact", "contact"),
    ("thanks/index.html", "../", None, None, None),
    ("404.html", "/", None, None, None),
]

NEWSLETTER_ENABLED = False

# Five clean top-level sections for the SPX6900 Art & Culture Archive.
# Clicking FLIP THE STOCK returns to the homepage.
NAV = [
    ("Memes", "memes/"),
    ("Videos", "videos/"),
    ("Events", "events/"),
    ("Voices", "voices/"),
    ("Explained", "explained/"),
]


def header(p, current, has_form, is_home=False):
    nav = "\n".join(
        '          <a href="%s"%s>%s</a>'
        % ((p + href) or "./", ' aria-current="page"' if label == current else "", label)
        for label, href in NAV
    )
    sub = "#newsletter" if has_form else ("/" if p == "/" else p) + "#newsletter"
    cta = '\n      <a class="brand-cta" href="%s">Subscribe</a>' % sub if NEWSLETTER_ENABLED else ""
    logo = '<a class="logo" href="%s">Flip the Stock</a>' % (p or "./")
    if is_home:
        logo = '<h1 class="logo-h1">%s</h1>' % logo
    logo += '\n      <p class="mast-tagline">The art &amp; culture archive of the SPX6900 community</p>'
    return '''<!-- chrome:header -->
  <header class="mast">
    <div class="markets">
      <div class="wrap markets-bar">
        <p class="edition"></p>
        <a class="ticker" href="https://www.coingecko.com/en/coins/spx6900" target="_blank" rel="noopener noreferrer" aria-label="SPX6900 price">
          <span class="ticker-live" hidden>Live</span>
          <span class="ticker-name">SPX6900</span>
          <span class="ticker-price">—</span>
          <span class="ticker-change" hidden></span>
          <span class="ticker-source" hidden></span>
        </a>
      </div>
    </div>
    <div class="wrap brand">
      %s%s
    </div>
    <div class="nav-bar">
      <div class="wrap">
        <nav class="nav-links" aria-label="Site">
%s
        </nav>
      </div>
    </div>
  </header>
  <!-- /chrome:header -->''' % (logo, cta, nav)


def promo(input_id=None, tag=None):
    return ""


def footer(p, has_form):
    r = p or "./"

    def col(title, links):
        items = "\n".join("            <li>%s</li>" % l for l in links)
        return '''        <div class="foot-col">
          <h2>%s</h2>
          <ul>
%s
          </ul>
        </div>''' % (title, items)

    a = lambda href, text: '<a href="%s">%s</a>' % (href, text)
    ext = lambda href, text: '<a href="%s" target="_blank" rel="noopener noreferrer">%s</a>' % (href, text)
    cols = "\n".join([
        col("Archive", [
            a(r, "Home"),
            a(p + "memes/", "Memes"),
            a(p + "videos/", "Videos"),
            a(p + "events/", "Events"),
            a(p + "voices/", "Voices"),
            a(p + "explained/", "Explained"),
        ]),
        col("Community", [
            a(p + "contact/", "Contact"),
            a(p + "events/calendar.ics", "Gatherings calendar"),
        ]),
        col("SPX6900", [
            ext("https://spx6900.com", "Official site: spx6900.com"),
            a(p + "explained/#addresses", "Contract addresses"),
            ext("https://www.coingecko.com/en/coins/spx6900", "Live price on CoinGecko"),
        ]),
    ])
    return '''<!-- chrome:footer -->
  <footer class="site-foot">
    <div class="wrap">
      <nav class="foot-cols" aria-label="Footer">
%s
      </nav>
      <div class="foot-print">
        <p>Nothing here is an offer or financial advice. The token can go to zero. Prices in the top bar come from CoinGecko or DexScreener and may be delayed.</p>
        <p>© 2026 Flip the Stock. A user community site for SPX6900.</p>
      </div>
    </div>
    <div class="foot-strip">
      <div class="wrap foot-strip-inner">
        <a class="logo foot-logo" href="%s">Flip the Stock</a>
      </div>
    </div>
  </footer>
  <!-- /chrome:footer -->''' % (cols, r)


def replace(html, pattern, marker, new):
    marked = re.compile(r"<!-- chrome:%s -->.*?<!-- /chrome:%s -->" % (marker, marker), re.S)
    if marked.search(html):
        return marked.sub(lambda m: new, html, count=1)
    if pattern is None:
        return html
    out, n = re.subn(pattern, lambda m: new, html, count=1, flags=re.S)
    if not n:
        raise SystemExit("no %s found" % marker)
    return out


FONT_PRELOADS = (
    '  <link rel="preload" href="/assets/fonts/frank-ruhl-libre-500-latin.woff2" as="font" type="font/woff2" crossorigin>\n'
    '  <link rel="preload" href="/assets/fonts/newsreader-500-600-latin.woff2" as="font" type="font/woff2" crossorigin>'
)
GOOGLE_FONTS_RE = re.compile(
    r'[ \t]*<link rel="preconnect" href="https://fonts\.googleapis\.com">\n?'
    r'|[ \t]*<link rel="preconnect" href="https://fonts\.gstatic\.com" crossorigin>\n?'
    r'|[ \t]*<link href="https://fonts\.googleapis\.com/css2\?[^"]*" rel="stylesheet">\n?'
)
FONT_PRELOAD_RE = re.compile(
    r'(?:[ \t]*<link rel="preload" href="/assets/fonts/[^"]+" as="font" type="font/woff2" crossorigin>\s*)+'
)
RSS_LINK = ""
RSS_LINK_RE = re.compile(r'[ \t]*<link\s+rel="alternate"\s+type="application/rss\+xml"[^>]*>\n?')
EDITION_JS_RE = re.compile(r'[ \t]*<script\s+src="[^"]*edition\.js[^"]*"[^>]*></script>\n?')


def strip_rss_link(html):
    return RSS_LINK_RE.sub("", html)


def generated_section_pages(folder, marker, current, tag):
    extra = []
    root = ROOT / folder
    if not root.is_dir():
        return extra
    reserved = {"posters", "share", "wall"}
    for path in sorted(root.iterdir()):
        index = path / "index.html"
        if not path.is_dir() or path.name in reserved or not index.is_file():
            continue
        try:
            text = index.read_text()
        except OSError:
            continue
        if marker not in text:
            continue
        slug = path.name
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
            continue
        extra.append((
            "%s/%s/index.html" % (folder, slug),
            "../../",
            current,
            "newsletter-email-%s-%s" % (tag, slug),
            tag,
        ))
    return extra


def all_pages():
    return (
        list(PAGES)
        + generated_section_pages("videos", VIDEO_MARKER, "Videos", "video")
        + generated_section_pages("memes", MEME_MARKER, "Memes", "meme")
    )


ASSET_FILES = (
    "site.css",
    "library.js",
    "stacks.js",
    "ticker.js",
    "learn-hero.js",
)


def file_version(name: str) -> str:
    path = ROOT / name
    if not path.is_file():
        return "0"
    return hashlib.sha1(path.read_bytes()).hexdigest()[:8]


def bust_asset_urls(html: str) -> str:
    """Append a content-hash query to local CSS and JS so browsers pick up changes."""
    html = apply_newsletter_flag(html)
    for name in ASSET_FILES:
        ver = file_version(name)
        basename = name.split("/")[-1]
        pattern = re.compile(
            r'((?:href|src)=")(/?(?:\.\./)*)%s(?:\?[^"]*)?(")' % re.escape(basename)
        )
        html = pattern.sub(
            lambda m, n=basename, v=ver: "%s%s%s?v=%s%s" % (m.group(1), m.group(2), n, v, m.group(3)),
            html,
        )
    return html


def strip_google_fonts(html: str) -> str:
    return GOOGLE_FONTS_RE.sub("", html)


def apply_font_preloads(html: str, is_home: bool) -> str:
    html = FONT_PRELOAD_RE.sub("", html)
    if not is_home:
        return html
    return re.sub(
        r'([ \t]*<link rel="stylesheet" href="(?:\./)?site\.css)',
        FONT_PRELOADS + r"\n\1",
        html,
        count=1,
    )


def apply_newsletter_flag(html: str) -> str:
    """Stamp data-newsletter="off" on <html> while the newsletter is paused."""
    html = re.sub(r'<html lang="en"(?: data-newsletter="off")?>', '<html lang="en">', html, count=1)
    if not NEWSLETTER_ENABLED:
        html = html.replace('<html lang="en">', '<html lang="en" data-newsletter="off">', 1)
    return html


def sync():
    for path, p, current, input_id, tag in all_pages():
        f = ROOT / path
        if not f.exists():
            print("skipped (missing)", path)
            continue
        html = f.read_text()
        html = strip_google_fonts(html)
        html = apply_font_preloads(html, path == "index.html")
        html = strip_rss_link(html)
        html = EDITION_JS_RE.sub('', html)
        has_form = input_id is not None
        html = replace(html, r'<header class="mast">.*?</header>', "header", header(p, current, has_form, path == "index.html"))
        html = replace(html, r'<footer.*?</footer>', "footer", footer(p, has_form))
        marked = re.compile(r"<!-- chrome:newsletter -->.*?<!-- /chrome:newsletter -->\n*", re.S)
        if marked.search(html):
            html = marked.sub("", html, count=1)
        html = apply_newsletter_flag(html)
        html = bust_asset_urls(html)
        f.write_text(html)
        print("synced", path)


if __name__ == "__main__":
    sync()
