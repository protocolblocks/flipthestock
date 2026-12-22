#!/usr/bin/env python3
"""Checks the gatherings calendar: the feed, the per-gathering .ics files and the page links.

Run from the repo root:
    python3 _tools/test_calendar.py
"""
from __future__ import annotations

import html
import re
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import calendar_feed  # noqa: E402
import media_pages  # noqa: E402

ROOT = calendar_feed.ROOT


def unfold(data: bytes) -> list[str]:
    text = data.decode("utf-8")
    text = text.replace("\r\n ", "").replace("\r\n\t", "")
    return [line for line in text.split("\r\n") if line]


def vevents(lines: list[str]) -> list[list[str]]:
    out, current = [], None
    for line in lines:
        if line == "BEGIN:VEVENT":
            current = []
        elif line == "END:VEVENT":
            out.append(current)
            current = None
        elif current is not None:
            current.append(line)
    return out


def prop(block: list[str], name: str) -> str | None:
    for line in block:
        key = line.split(":", 1)[0]
        if key == name or key.startswith(name + ";"):
            return line
    return None


def value(line: str | None) -> str:
    return "" if line is None else line.split(":", 1)[1]


def unescape(text: str) -> str:
    return text.replace("\\n", "\n").replace("\\,", ",").replace("\\;", ";").replace("\\\\", "\\")


class CalendarFiles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stacks = media_pages.load_stacks()
        cls.events = cls.stacks.get("events") or []
        cls.dated = calendar_feed.calendar_events(cls.stacks)
        cls.feed = calendar_feed.FEED_PATH.read_bytes()

    def all_files(self) -> list[Path]:
        return [calendar_feed.FEED_PATH] + sorted(calendar_feed.SINGLE_DIR.glob("*.ics"))

    def test_files_are_current(self):
        self.assertEqual(calendar_feed.publish(check=True), [], "run bake_pages.py to refresh the calendar")

    def test_crlf_line_endings(self):
        for path in self.all_files():
            data = path.read_bytes()
            self.assertTrue(data.endswith(b"\r\n"), path.name)
            self.assertIsNone(re.search(rb"(?<!\r)\n", data), "%s has a bare LF" % path.name)
            self.assertNotIn(b"\r\r", data, path.name)

    def test_lines_folded_at_75_octets(self):
        folded_any = False
        for path in self.all_files():
            for raw in path.read_bytes().split(b"\r\n")[:-1]:
                self.assertLessEqual(len(raw), 75, "%s: %r" % (path.name, raw))
                folded_any = folded_any or raw.startswith(b" ")
        self.assertTrue(folded_any, "expected at least one folded line")

    def test_calendar_envelope(self):
        lines = unfold(self.feed)
        self.assertEqual(lines[0], "BEGIN:VCALENDAR")
        self.assertEqual(lines[-1], "END:VCALENDAR")
        for required in ("VERSION:2.0", "PRODID:"):
            self.assertTrue(any(l.startswith(required) for l in lines), required)

    def test_every_dated_event_in_feed_once_with_stable_uid(self):
        blocks = vevents(unfold(self.feed))
        uids = [value(prop(b, "UID")) for b in blocks]
        expected = ["%s@flipthestock.com" % e["id"] for e in self.dated]
        self.assertEqual(sorted(uids), sorted(expected))
        self.assertEqual(len(uids), len(set(uids)))
        # Every library.js event is either in the feed or an undated standing Regular.
        for e in self.events:
            uid = "%s@flipthestock.com" % e.get("id")
            if e.get("standing") or not e.get("start"):
                self.assertNotIn(uid, uids, "standing regular %s has no date" % e.get("id"))
            else:
                self.assertIn(uid, uids)

    def test_required_vevent_fields(self):
        for block in vevents(unfold(self.feed)):
            for name in ("UID", "DTSTAMP", "DTSTART", "SUMMARY"):
                self.assertIsNotNone(prop(block, name), "%s missing in %s" % (name, value(prop(block, "UID"))))
            self.assertRegex(value(prop(block, "DTSTAMP")), r"^\d{8}T\d{6}Z$")

    def test_timed_events_use_utc(self):
        by_uid = {value(prop(b, "UID")).split("@")[0]: b for b in vevents(unfold(self.feed))}
        for e in self.dated:
            if calendar_feed.is_all_day(e):
                continue
            block = by_uid[e["id"]]
            start = calendar_feed.parse_utc(e["start"])
            self.assertEqual(prop(block, "DTSTART"), "DTSTART:" + start.strftime("%Y%m%dT%H%M%SZ"), e["id"])
            end = calendar_feed.parse_utc(e.get("end"))
            if end:
                self.assertEqual(prop(block, "DTEND"), "DTEND:" + end.strftime("%Y%m%dT%H%M%SZ"), e["id"])
            else:
                self.assertIsNone(prop(block, "DTEND"), "%s: no end announced, so none written" % e["id"])

    def test_when_label_events_are_all_day(self):
        by_uid = {value(prop(b, "UID")).split("@")[0]: b for b in vevents(unfold(self.feed))}
        tba = [e for e in self.dated if calendar_feed.is_all_day(e)]
        self.assertTrue(tba, "expected at least one when_label event (Barcelona)")
        for e in tba:
            block = by_uid[e["id"]]
            start_line = prop(block, "DTSTART")
            self.assertTrue(start_line.startswith("DTSTART;VALUE=DATE:"), e["id"])
            day = calendar_feed.parse_utc(e["start"]).astimezone(ZoneInfo(e["timezone"])).date()
            self.assertEqual(value(start_line), day.strftime("%Y%m%d"))
            self.assertEqual(prop(block, "DTEND"), "DTEND;VALUE=DATE:" + (day + timedelta(days=1)).strftime("%Y%m%d"))
            self.assertIn(e["when_label"].rstrip("."), unescape(value(prop(block, "DESCRIPTION"))))

    def test_online_events_carry_a_link(self):
        by_uid = {value(prop(b, "UID")).split("@")[0]: b for b in vevents(unfold(self.feed))}
        for e in self.dated:
            if e.get("type") != "online":
                continue
            block = by_uid[e["id"]]
            text = value(prop(block, "LOCATION")) + " " + unescape(value(prop(block, "DESCRIPTION")))
            link = e.get("url") or e.get("source")
            self.assertTrue(link, e["id"])
            self.assertIn(link, text, e["id"])

    def test_single_files_match_feed(self):
        feed_blocks = {value(prop(b, "UID")): b for b in vevents(unfold(self.feed))}
        for e in self.dated:
            path = calendar_feed.SINGLE_DIR / ("%s.ics" % e["id"])
            self.assertTrue(path.exists(), path.name)
            blocks = vevents(unfold(path.read_bytes()))
            self.assertEqual(len(blocks), 1)
            self.assertEqual(blocks[0], feed_blocks["%s@flipthestock.com" % e["id"]])

    def test_dtstamp_does_not_depend_on_build_time(self):
        first = calendar_feed.build_outputs(self.stacks)
        second = calendar_feed.build_outputs(self.stacks)
        self.assertEqual(first, second)


class CalendarPageLinks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stacks = media_pages.load_stacks()
        cls.dated = calendar_feed.calendar_events(cls.stacks)
        cls.page = (ROOT / "events" / "index.html").read_text()

    def google_links(self) -> dict[str, dict]:
        out = {}
        # Each gathering's "Add to calendar" paragraph holds its .ics links and its Google link.
        for block in re.findall(r'<p class="event-cal">(.*?)</p>', self.page, re.S):
            ids = set(re.findall(r'href="/events/ics/([a-z0-9-]+)\.ics"', block))
            g = re.search(r'href="(https://calendar\.google\.com/calendar/render\?[^"]+)"', block)
            if len(ids) == 1 and g:
                out[ids.pop()] = parse_qs(urlparse(html.unescape(g.group(1))).query)
        return out

    def listed_ids(self) -> set[str]:
        """Dated gatherings the page shows: upcoming, plus recent in-person ones."""
        return {
            m.group(1)
            for m in re.finditer(r'href="/events/ics/([a-z0-9-]+)\.ics"', self.page)
        }

    def test_each_dated_event_on_page_has_add_to_calendar(self):
        links = self.google_links()
        listed = self.listed_ids()
        self.assertGreaterEqual(len(listed), 4)
        dated_ids = {e["id"] for e in self.dated}
        # Every gathering listed on the page has both options, and nothing else does.
        self.assertEqual(listed, set(links))
        self.assertTrue(listed <= dated_ids)
        for event_id in listed:
            self.assertIn('download="%s.ics"' % event_id, self.page)
        for e in self.stacks["events"]:
            if e.get("standing"):
                self.assertNotIn("/events/ics/%s.ics" % e["id"], self.page)

    def test_google_links_match_ics_times(self):
        links = self.google_links()
        listed = self.listed_ids()
        feed = {value(prop(b, "UID")).split("@")[0]: b for b in vevents(unfold(calendar_feed.FEED_PATH.read_bytes()))}
        for e in self.dated:
            if e["id"] not in listed:
                continue
            dates = links[e["id"]]["dates"][0]
            block = feed[e["id"]]
            start = value(prop(block, "DTSTART"))
            end_line = prop(block, "DTEND")
            end = value(end_line) if end_line else start
            self.assertEqual(dates, "%s/%s" % (start, end), e["id"])
            self.assertEqual(links[e["id"]]["action"], ["TEMPLATE"])

    def test_new_labels_and_no_visible_ics_wording(self):
        blocks = re.findall(r'<p class="event-cal">(.*?)</p>', self.page, re.S)
        self.assertTrue(blocks)
        for block in blocks:
            text = re.sub(r"<[^>]+>", "", block)
            self.assertEqual(
                re.sub(r"\s+", " ", html.unescape(text)).strip(),
                "Add to calendar: Apple Calendar · Google Calendar · Outlook",
            )
            links = re.findall(r'<a class="cal-link" href="([^"]+)"([^>]*)>([^<]+)</a>', block)
            self.assertEqual([l[2] for l in links], ["Apple Calendar", "Google Calendar", "Outlook"])
            self.assertEqual(links[0][0], links[2][0])
            self.assertTrue(links[0][0].startswith("/events/ics/"))
            self.assertTrue(links[1][0].startswith("https://calendar.google.com/calendar/render?"))
            for _href, attrs, label in links:
                m = re.search(r'aria-label="([^"]+)"', attrs)
                self.assertIsNotNone(m, label)
                self.assertIn(label, html.unescape(m.group(1)))
        sub = re.search(r'<p class="cal-subscribe">(.*?)</p>', self.page, re.S).group(1)
        self.assertIn(">Subscribe in Apple Calendar or Outlook</a>", sub)
        self.assertIn(">Copy link for Google Calendar</a>", sub)
        # Nothing a reader sees anywhere on the site says ".ics".
        for path in ROOT.rglob("*.html"):
            if "_tools" in path.parts or ".github" in path.parts:
                continue
            text = path.read_text()
            text = re.sub(r"(?s)<script.*?</script>|<style.*?</style>", "", text)
            for m in re.finditer(r">([^<>]*)<", text):
                self.assertNotIn(".ics", m.group(1), str(path))
            for m in re.finditer(r'(?:aria-label|title|alt)="([^"]*)"', text):
                self.assertNotIn(".ics", m.group(1), str(path))

    def test_subscribe_line_and_footer(self):
        self.assertIn('href="webcal://www.flipthestock.com/events/calendar.ics"', self.page)
        self.assertIn('href="https://www.flipthestock.com/events/calendar.ics"', self.page)
        self.assertIn('class="cal-subscribe"', self.page)
        # December 22, 2026: the single-column footer no longer links the
        # Gatherings calendar; the Events page keeps its subscribe links above.
        for path in ROOT.rglob("*.html"):
            if "_tools" in path.parts:
                continue
            text = path.read_text()
            self.assertNotIn(">Gatherings calendar</a>", text, str(path))
            self.assertIsNone(re.search(r'<a href="[^"]*events/calendar\.ics">', text), str(path))
        # The Events page stays in the top nav.
        self.assertRegex(self.page, r'(?s)<nav class="nav-links"[^>]*>.*?href="\.\./events/"[^>]*>Events</a>')

    def test_homepage_compact_cards_have_no_calendar_links(self):
        self.assertNotIn("event-cal", (ROOT / "index.html").read_text())


if __name__ == "__main__":
    unittest.main(verbosity=2)
