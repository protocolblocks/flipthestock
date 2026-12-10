#!/usr/bin/env python3
"""Build the gatherings calendar: a subscribable feed and one .ics per gathering.

Run from the repo root:
    python3 _tools/calendar_feed.py          # rewrite the .ics files
    python3 _tools/calendar_feed.py --check  # exit 1 if any .ics file is out of date

bake_pages.py calls this on every run, and build_articles.py calls bake_pages.py,
so the daily routines keep the calendar current whenever library.js changes.

Output:
    events/calendar.ics        the feed (footer "Gatherings calendar", subscribe links)
    events/ics/<event-id>.ics  one file per dated gathering, for "Add to calendar"

Rules:
    * Times are written in UTC (...Z), straight from the UTC start/end in library.js.
    * A gathering with a "when_label" (for example "Times to be announced") becomes
      an all-day entry on its local date, so no made-up time reaches a calendar.
    * Standing "Regulars" have no date, so they get no calendar entry.
    * DTSTAMP comes from the event data (never the build clock), so rebuilding
      with unchanged events produces byte-identical files and no needless commits.
    * Lines end with CRLF and are folded at 75 octets, per RFC 5545.

The "Add to calendar" links on /events/ are drawn by stacks.js (calendarHtml),
which follows the same all-day rule.
"""
from __future__ import annotations

import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import media_pages  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
FEED_PATH = ROOT / "events" / "calendar.ics"
SINGLE_DIR = ROOT / "events" / "ics"
SITE = "https://www.flipthestock.com"
EVENTS_URL = SITE + "/events/"
UID_DOMAIN = "flipthestock.com"
PRODID = "-//Flip the Stock//Gatherings calendar//EN"
ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SPACE_RE = re.compile(r"^https://(?:www\.)?(?:x|twitter)\.com/i/spaces/")


def parse_utc(value) -> datetime | None:
    if not value:
        return None
    text = str(value).strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def is_all_day(event: dict) -> bool:
    """A when_label means the time has not been announced."""
    return bool(str(event.get("when_label") or "").strip())


def calendar_events(stacks: dict) -> list[dict]:
    out = []
    for event in stacks.get("events") or []:
        if not isinstance(event, dict) or event.get("standing"):
            continue
        if not ID_RE.fullmatch(str(event.get("id") or "")):
            continue
        if parse_utc(event.get("start")) is None:
            continue
        out.append(event)
    out.sort(key=lambda e: (parse_utc(e.get("start")), str(e.get("id"))))
    return out


def local_date(dt: datetime, tz_name) -> date:
    try:
        tz = ZoneInfo(str(tz_name)) if tz_name else timezone.utc
    except Exception:
        tz = timezone.utc
    return dt.astimezone(tz).date()


def stamp(dt: datetime) -> str:
    return dt.strftime("%Y%m%dT%H%M%SZ")


def https(value) -> str:
    text = str(value or "").strip()
    if not text.startswith("https://") or re.search(r"\s", text):
        return ""
    if re.search(r"/(?:FlipTheStock|flipthestock)(?:/|$|\?)", text):
        return ""
    return text


def space_link(event: dict) -> str:
    for key in ("url", "source"):
        url = https(event.get(key))
        if SPACE_RE.match(url):
            return url
    return ""


def links_for(event: dict) -> list[str]:
    lines = []
    url = https(event.get("url"))
    source = https(event.get("source"))
    online = event.get("type") == "online"
    if online:
        if space_link(event):
            lines.append("X Space: " + space_link(event))
    elif url:
        lines.append("Tickets or details: " + url)
    if source and (source != url or online):
        lines.append("Announced here: " + source)
    slug = str(event.get("article") or "")
    if ID_RE.fullmatch(slug):
        lines.append("Read the story: %s/articles/%s/" % (SITE, slug))
    lines.append("All gatherings: " + EVENTS_URL)
    return lines


def description_for(event: dict) -> str:
    parts = []
    note = str(event.get("note") or "").strip()
    if note:
        parts.append(note)
    if is_all_day(event):
        label = str(event.get("when_label") or "").strip()
        parts.append(label if label.endswith(".") else label + ".")
    elif event.get("inferred"):
        parts.append("Expected: this date follows the usual pattern and has not been confirmed yet.")
    host = str(event.get("host") or "").strip()
    if host:
        parts.append("Hosted by " + host)
    parts.extend(links_for(event))
    return "\n".join(p for p in parts if p)


def location_for(event: dict) -> str:
    if event.get("type") == "online":
        return space_link(event) or "Online on X"
    return str(event.get("location") or "").strip()


def escape_text(value: str) -> str:
    return (
        str(value)
        .replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\r\n", "\\n")
        .replace("\r", "\\n")
        .replace("\n", "\\n")
    )


def fold(line: str) -> list[str]:
    """Fold a content line so each physical line is at most 75 octets."""
    out: list[bytes] = []
    current = b""
    for ch in line:
        b = ch.encode("utf-8")
        if len(current) + len(b) > 75:
            out.append(current)
            current = b" "
        current += b
    out.append(current)
    return [c.decode("utf-8") for c in out]


def vevent_lines(event: dict) -> list[str]:
    start = parse_utc(event.get("start"))
    end = parse_utc(event.get("end"))
    lines = ["BEGIN:VEVENT", "UID:%s@%s" % (event["id"], UID_DOMAIN)]
    dtstamp = max(d for d in (start, end) if d is not None)
    lines.append("DTSTAMP:" + stamp(dtstamp))
    if is_all_day(event):
        day = local_date(start, event.get("timezone"))
        lines.append("DTSTART;VALUE=DATE:" + day.strftime("%Y%m%d"))
        lines.append("DTEND;VALUE=DATE:" + (day + timedelta(days=1)).strftime("%Y%m%d"))
    else:
        lines.append("DTSTART:" + stamp(start))
        if end is not None and end > start:
            lines.append("DTEND:" + stamp(end))
    lines.append("SUMMARY:" + escape_text(str(event.get("title") or "Gathering")))
    location = location_for(event)
    if location:
        lines.append("LOCATION:" + escape_text(location))
    description = description_for(event)
    if description:
        lines.append("DESCRIPTION:" + escape_text(description))
    lines.append("URL:" + EVENTS_URL)
    lines.append("END:VEVENT")
    return lines


def calendar_lines(events: list[dict], name: str) -> list[str]:
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:" + PRODID,
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "X-WR-CALNAME:" + escape_text(name),
        "X-WR-CALDESC:" + escape_text(
            "X Spaces and in-person meetups for the SPX6900 community, from Flip the Stock."
        ),
    ]
    for event in events:
        lines.extend(vevent_lines(event))
    lines.append("END:VCALENDAR")
    return lines


def serialize(lines: list[str]) -> bytes:
    physical: list[str] = []
    for line in lines:
        physical.extend(fold(line))
    return ("\r\n".join(physical) + "\r\n").encode("utf-8")


def build_outputs(stacks: dict | None = None) -> dict[Path, bytes]:
    stacks = stacks if stacks is not None else media_pages.load_stacks()
    events = calendar_events(stacks)
    outputs = {FEED_PATH: serialize(calendar_lines(events, "Flip the Stock gatherings"))}
    for event in events:
        outputs[SINGLE_DIR / ("%s.ics" % event["id"])] = serialize(
            calendar_lines([event], str(event.get("title") or "Flip the Stock gathering"))
        )
    return outputs


def stale_files(outputs: dict[Path, bytes]) -> list[Path]:
    if not SINGLE_DIR.is_dir():
        return []
    return sorted(p for p in SINGLE_DIR.glob("*.ics") if p not in outputs)


def publish(stacks: dict | None = None, check: bool = False) -> list[str]:
    outputs = build_outputs(stacks)
    changed = []
    for path, data in outputs.items():
        if not path.exists() or path.read_bytes() != data:
            changed.append(str(path.relative_to(ROOT)))
            if not check:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
    for path in stale_files(outputs):
        changed.append(str(path.relative_to(ROOT)) + " (stale)")
        if not check:
            path.unlink()
    return changed


def main(argv: list[str]) -> int:
    check = "--check" in argv
    changed = publish(check=check)
    if check:
        if changed:
            print("calendar out of date: %s" % ", ".join(changed))
            return 1
        print("calendar is current")
        return 0
    print("calendar: %s" % (", ".join(changed) if changed else "unchanged"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
