#!/usr/bin/env python3
"""Single source for the site chrome (FT-style header, story invite, footer with newsletter signup).

Run from the repo root after editing the templates below:
    python3 _tools/sync_chrome.py
It rewrites the <header class="mast">, the homepage story invite, any old newsletter promo and the <footer>
on every page so they never drift. Jekyll skips folders starting with "_",
so this file is not published.
"""
import hashlib, re, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent

# Static article pages stamped by _tools/build_articles.py so sync can
# keep their header, footer and font link in step with the rest of the site.
ARTICLE_MARKER = "<!-- generated:article"
VIDEO_MARKER = "<!-- generated:video"
MEME_MARKER = "<!-- generated:meme"

# file, link prefix, current nav label, newsletter input id, newsletter tag
PAGES = [
    ("index.html", "", "Home", "newsletter-email-home", "homepage"),
    ("archive/index.html", "../", "Archive", "newsletter-email-archive", "archive"),
    ("articles/index.html", "../", "Articles", "newsletter-email-articles", "articles"),
    ("articles/piece.html", "../", "Articles", "newsletter-email-article", "article"),
    ("memes/index.html", "../", "Memes", "newsletter-email-memes", "memes"),
    ("videos/index.html", "../", "Videos", "newsletter-email-videos", "videos"),
    ("events/index.html", "../", "Events", "newsletter-email-events", "events"),
    ("explained/index.html", "../", "Explained", "newsletter-email-explained", "learn"),
    ("market-data/index.html", "../", "Market Data", "newsletter-email-market-data", "market-data"),
    ("diamond-hands/index.html", "../", "Diamond Hands", "newsletter-email-diamond-hands", "diamond-hands"),
    ("sources/index.html", "../", None, "newsletter-email-sources", "sources"),
    ("voices/index.html", "../", "Voices", "newsletter-email-voices", "voices"),
    ("contact/index.html", "../", None, "newsletter-email-contact", "contact"),
    ("thanks/index.html", "../", None, None, None),
    ("404.html", "/", None, None, None),
]

# Newsletter subscribe feature (masthead Subscribe button, footer signup form,
# footer Newsletter link, and the side-rail "The monthly letter" Sign up block in
# stacks.js, which reads data-newsletter on <html>). John paused it on
# December 16, 2026 and will say when to bring it back. To restore: set True here,
# then run sync_chrome.py, build_articles.py and bake_pages.py and update tests.
NEWSLETTER_ENABLED = False

NAV = [("Home", ""), ("Archive", "archive/"), ("Articles", "articles/"), ("Voices", "voices/"), ("Events", "events/"),
       ("Memes", "memes/"), ("Videos", "videos/"), ("Diamond Hands", "diamond-hands/"),
       ("Market Data", "market-data/"), ("Explained", "explained/")]


def header(p, current, has_form, is_home=False):
    nav = "\n".join(
        '          <a href="%s"%s>%s</a>' % ((p + href) or "./", ' aria-current="page"' if label == current else "", label)
        for label, href in NAV)
    sub = "#newsletter" if has_form else ("/" if p == "/" else p) + "#newsletter"
    cta = '\n      <a class="brand-cta" href="%s">Subscribe</a>' % sub if NEWSLETTER_ENABLED else ""
    # The homepage has no other page title, so the wordmark is its h1, as the
    # site name heads the front page. Other pages keep it a plain link.
    logo = '<a class="logo" href="%s">Flip the Stock</a>' % (p or "./")
    if is_home:
        logo = '<h1 class="logo-h1">%s</h1>' % logo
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


DM_URL = "https://x.com/BankerHQ"


def story_invite(p, panel=False):
    """'Share your SPX6900 story' invite. Full-width tan band on the homepage
    (in the old newsletter promo's spot); a contained tan panel on Voices."""
    voices = p + "voices/"
    body = '''<div class="promo-copy">
        <p class="ft-tag">Community</p>
        <h2 id="story-invite-heading">Share your SPX6900 story</h2>
        <p class="dek">SPX6900 grows through what believers give back: the memes, art, meetups and stories they share. If you’d like to add yours, send your story by DM to <a class="text-link" href="%s" target="_blank" rel="noopener noreferrer">@BankerHQ</a> on X. We review every story before it’s published, and yours may be featured on Voices.</p>
      </div>
      <p class="story-invite-actions">
        <a class="btn" href="%s" target="_blank" rel="noopener noreferrer">Share your story</a>
        <a class="text-link" href="%s">Read community voices</a>
      </p>''' % (DM_URL, DM_URL, voices)
    if panel:
        return '''<aside class="promo story-invite story-invite-panel" aria-labelledby="story-invite-heading">
        <div class="promo-inner">
      %s
        </div>
      </aside>''' % body
    return '''<!-- chrome:newsletter -->
  <section class="promo story-invite" aria-labelledby="story-invite-heading">
    <div class="wrap promo-inner">
      %s
    </div>
  </section>
  <!-- /chrome:newsletter -->''' % body


def promo(input_id=None, tag=None):
    """The old newsletter promo above the footer is gone (December 16, 2026);
    the signup now lives in the footer. Builders still call this and get nothing."""
    return ""


def footer(p, has_form):
    r = p or "./"
    nl = "#newsletter" if has_form else ("/" if p == "/" else p) + "#newsletter"
    def col(title, links):
        items = "\n".join('            <li>%s</li>' % l for l in links)
        return '''        <div class="foot-col">
          <h2>%s</h2>
          <ul>
%s
          </ul>
        </div>''' % (title, items)
    a = lambda href, text: '<a href="%s">%s</a>' % (href, text)
    ext = lambda href, text: '<a href="%s" target="_blank" rel="noopener noreferrer">%s</a>' % (href, text)
    cols = "\n".join([
        col("Sections", [a(r, "Home"), a(p + "archive/", "Archive"), a(p + "articles/", "Articles"), a(p + "market-data/", "Market Data"),
                         a(p + "diamond-hands/", "Diamond Hands"), a(p + "events/", "Events"), a(p + "videos/", "Videos"), a(p + "memes/", "Memes"),
                         a(p + "explained/", "Explained")]),
        col("Community", [a(p + "contact/", "Contact"), a(p + "voices/", "Voices"), a(p + "sources/", "Sources and method"),
                           *( [a(nl, "Newsletter")] if NEWSLETTER_ENABLED else [] ), a(p + "events/calendar.ics", "Gatherings calendar"),
                           a(p + "feed.xml", "RSS")]),
        col("SPX6900", [ext("https://spx6900.com", "Official site: spx6900.com"),
                        a(p + "explained/#addresses", "Contract addresses"),
                        ext("https://www.coingecko.com/en/coins/spx6900", "Live price on CoinGecko")]),
    ])
    signup = ""
    if has_form and NEWSLETTER_ENABLED:
        signup = '''<div class="foot-signup" id="newsletter">
        <p class="foot-signup-label"><strong>Monthly letter</strong> <span>The writing, the memes and the videos, once a month.</span></p>
        <form class="foot-signup-form embeddable-buttondown-form" action="https://buttondown.com/api/emails/embed-subscribe/flipthestock" method="post">
          <label for="newsletter-email-footer">Email address</label>
          <input id="newsletter-email-footer" type="email" name="email" placeholder="you@example.com" autocomplete="email" required>
          <input type="hidden" name="embed" value="1">
          <input type="hidden" name="tag" value="footer">
          <button class="btn" type="submit">Subscribe</button>
        </form>
      </div>
      '''
    return '''<!-- chrome:footer -->
  <footer class="site-foot">
    <div class="wrap">
      %s<nav class="foot-cols" aria-label="Footer">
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
  <!-- /chrome:footer -->''' % (signup, cols, r)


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


# Homepage preloads the wordmark and headline fonts. Other pages pick them
# up from site.css. Google Fonts <link> tags are no longer used.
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

RSS_LINK = ('<link rel="alternate" type="application/rss+xml" title="Flip the Stock" '
            'href="https://www.flipthestock.com/feed.xml">')


def ensure_rss_link(html):
    pattern = re.compile(r'<link\s+rel="alternate"\s+type="application/rss\+xml"[^>]*>')
    if pattern.search(html):
        return pattern.sub(RSS_LINK, html, count=1)
    return html.replace("</head>", "  %s\n</head>" % RSS_LINK, 1)

def article_pages():
    extra = []
    root = ROOT / "articles"
    if not root.is_dir():
        return extra
    for path in sorted(root.iterdir()):
        index = path / "index.html"
        if not path.is_dir() or not index.is_file():
            continue
        try:
            text = index.read_text()
        except OSError:
            continue
        if ARTICLE_MARKER not in text:
            continue
        slug = path.name
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
            continue
        extra.append((
            "articles/%s/index.html" % slug,
            "../../",
            "Articles",
            "newsletter-email-article-%s" % slug,
            "article",
        ))
    return extra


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


def topic_pages():
    extra = []
    root = ROOT / "articles" / "topic"
    if not root.is_dir():
        return extra
    for path in sorted(root.iterdir()):
        index = path / "index.html"
        if not path.is_dir() or not index.is_file():
            continue
        try:
            text = index.read_text()
        except OSError:
            continue
        if "<!-- generated:topic" not in text:
            continue
        slug = path.name
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
            continue
        extra.append((
            "articles/topic/%s/index.html" % slug,
            "../../../",
            "Articles",
            "newsletter-email-topic-%s" % slug,
            "articles",
        ))
    return extra


def all_pages():
    return (
        list(PAGES)
        + article_pages()
        + topic_pages()
        + generated_section_pages("videos", VIDEO_MARKER, "Videos", "video")
        + generated_section_pages("memes", MEME_MARKER, "Memes", "meme")
    )



ASSET_FILES = (
    "site.css",
    "library.js",
    "stacks.js",
    "ticker.js",
    "edition.js",
    "learn-hero.js",
    "market-data/market-data.js",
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
            # e.g. voices/index.html before its first build; build_articles.py creates it.
            print("skipped (missing)", path)
            continue
        html = f.read_text()
        html = strip_google_fonts(html)
        html = apply_font_preloads(html, path == "index.html")
        html = ensure_rss_link(html)
        has_form = input_id is not None
        html = replace(html, r'<header class="mast">.*?</header>', "header", header(p, current, has_form, path == "index.html"))
        html = replace(html, r'<footer>.*?</footer>', "footer", footer(p, has_form))
        marked = re.compile(r"<!-- chrome:newsletter -->.*?<!-- /chrome:newsletter -->\n*", re.S)
        if path == "index.html":
            invite = story_invite(p)
            if marked.search(html):
                html = marked.sub(lambda m: invite + "\n\n", html, count=1)
            else:
                html = html.replace("<!-- chrome:footer -->", invite + "\n\n  <!-- chrome:footer -->", 1)
        elif marked.search(html):
            # Other pages no longer carry the newsletter promo; the footer signup replaces it.
            html = marked.sub("", html, count=1)
        if "<!-- chrome:footer -->" in html and '<body class="home">' not in html and path == "index.html":
            pass
        html = apply_newsletter_flag(html)
        html = bust_asset_urls(html)
        f.write_text(html)
        print("synced", path)


if __name__ == "__main__":
    sync()
