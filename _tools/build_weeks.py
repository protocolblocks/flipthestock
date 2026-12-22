#!/usr/bin/env python3
"""Sync data/weeks.json into library.js (STACKS.weeks) and validate weekly editions.

Run from the repo root:
    python3 _tools/build_weeks.py          # validate and sync into library.js
    python3 _tools/build_weeks.py --check  # exit 1 if library.js is out of date

bake_pages.py calls sync() on every run so data/weeks.json and library.js stay
in step. To publish a new Sunday-evening weekly edition, add the edition to
data/weeks.json (updating defaultEdition) and run:
    python3 _tools/sync_chrome.py
    python3 _tools/build_articles.py
    python3 _tools/bake_pages.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEEKS_JSON = ROOT / "data" / "weeks.json"
LIBRARY = ROOT / "library.js"
START = "  /* weeks: generated from data/weeks.json by _tools/build_weeks.py. Edit data/weeks.json, not here. */\n"
END = "  /* /weeks */\n"
ANCHOR = "  /* /heroSnapshot */\n"

EXCLUDED_SLUGS = {"selling-to-survive"}
FORBIDDEN_HANDLES = ("@flipthestock", "flipthestock")


def load_weeks() -> dict:
    return json.loads(WEEKS_JSON.read_text())


def validate(data: dict) -> list[str]:
    errors: list[str] = []
    editions = data.get("editions") or []
    if not editions:
        return ["data/weeks.json has no editions"]
    ids = [e.get("id") for e in editions]
    default_id = data.get("defaultEdition")
    if default_id not in ids:
        errors.append("defaultEdition %r not in editions" % (default_id,))
    seen = set()
    for e in editions:
        eid = e.get("id", "")
        if not re.fullmatch(r"\d{4}-W\d{2}", eid):
            errors.append("invalid edition id: %r" % (eid,))
        if eid in seen:
            errors.append("duplicate edition id: %r" % (eid,))
        seen.add(eid)
        slugs = ([e.get("leadStory")] if e.get("leadStory") else []) + list(e.get("stories") or [])
        for s in slugs:
            if s in EXCLUDED_SLUGS:
                errors.append("%s includes excluded slug %r" % (eid, s))
        blob = json.dumps(e).lower()
        for bad in FORBIDDEN_HANDLES:
            if bad in blob:
                errors.append("%s references forbidden handle %r" % (eid, bad))
    return errors


def sync(check: bool = False) -> bool:
    """Validate data/weeks.json and copy it into library.js. Returns True if changed."""
    data = load_weeks()
    errs = validate(data)
    if errs:
        raise SystemExit("build_weeks validation failed: " + "; ".join(errs))
    text = LIBRARY.read_text()
    body = json.dumps(data, ensure_ascii=False, indent=2).replace("\n", "\n  ")
    block = START + "  weeks: " + body + ",\n" + END
    if START in text and END in text:
        start = text.index(START)
        end = text.index(END) + len(END)
        new = text[:start] + block + text[end:]
    else:
        if ANCHOR not in text:
            raise SystemExit("build_weeks: library.js has no heroSnapshot end marker")
        new = text.replace(ANCHOR, ANCHOR + block, 1)
    if new == text:
        return False
    if not check:
        LIBRARY.write_text(new)
    return True


if __name__ == "__main__":
    changed = sync(check="--check" in sys.argv)
    print(
        "library.js weeks %s"
        % ("out of date" if changed and "--check" in sys.argv else "updated" if changed else "current")
    )
    raise SystemExit(1 if changed and "--check" in sys.argv else 0)
