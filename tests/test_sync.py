import http.client
import json
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path
from threading import Thread
from unittest.mock import patch

from app import sync


def feed(*events, zone="Asia/Jakarta"):
    lines = ["BEGIN:VCALENDAR", "PRODID:-//Calendar Wallpaper Tests//EN", "VERSION:2.0", f"X-WR-TIMEZONE:{zone}"]
    for event in events:
        lines.extend(["BEGIN:VEVENT", "DTSTAMP:20261201T000000Z", *event.strip().splitlines(), "END:VEVENT"])
    return "\r\n".join([*lines, "END:VCALENDAR", ""]).encode()


class CalendarTests(unittest.TestCase):
    def project(self, *events, zone="Asia/Jakarta"):
        result = sync.project_events(feed(*events, zone=zone), "personal", date(2026, 12, 14), date(2026, 12, 21))
        return {(card["title"], card["day"], card["time"]) for card in result}

    def test_converts_to_wib_and_uses_exclusive_end(self):
        cards = self.project(
            """UID:cross-midnight
DTSTART:20261214T160000Z
DTEND:20261215T170000Z
SUMMARY:Cross-midnight event""",
            """UID:one-day
DTSTART;VALUE=DATE:20261214
SUMMARY:One all-day event""",
            """UID:prior-week
DTSTART;VALUE=DATE:20261211
DTEND;VALUE=DATE:20261216
SUMMARY:Trip""",
            """UID:next-week
DTSTART:20261220T170000Z
SUMMARY:Next week""",
        )
        self.assertEqual(cards, {
            ("Cross-midnight event", "2026-12-14", "23:00"),
            ("Cross-midnight event", "2026-12-15", "Continues"),
            ("One all-day event", "2026-12-14", ""),
            ("Trip", "2026-12-14", ""),
            ("Trip", "2026-12-15", ""),
        })

    def test_uses_calendar_timezone_for_floating_times(self):
        cards = self.project(
            """UID:floating
DTSTART:20261214T093000
SUMMARY:Floating time""",
            """UID:tzid
DTSTART;TZID=America/Los_Angeles:20261214T093000
SUMMARY:Explicit time zone""",
            zone="America/Los_Angeles",
        )
        self.assertEqual(cards, {
            ("Floating time", "2026-12-15", "00:30"),
            ("Explicit time zone", "2026-12-15", "00:30"),
        })

    def test_timeline_retains_duration_across_midnight(self):
        data = feed("""UID:late
DTSTART:20261214T160000Z
DURATION:PT90M
SUMMARY:Late event""")
        cards = sync.project_events(data, "c-l", date(2026, 12, 14), date(2026, 12, 21))
        self.assertEqual([card["time"] for card in cards], ["23:00", "Continues"])
        for card in cards:
            self.assertEqual(card["start"], "2026-12-14T23:00:00+07:00")
            self.assertEqual(card["end"], "2026-12-15T00:30:00+07:00")

    def test_recurring_excluded_moved_and_cancelled_instances(self):
        cards = self.project(
            """UID:recurring
DTSTART;TZID=Asia/Jakarta:20261214T090000
DURATION:PT30M
RRULE:FREQ=DAILY;COUNT=5
EXDATE;TZID=Asia/Jakarta:20261215T090000
SUMMARY:Stand-up""",
            """UID:recurring
RECURRENCE-ID;TZID=Asia/Jakarta:20261216T090000
DTSTART;TZID=Asia/Jakarta:20261216T110000
SUMMARY:Moved stand-up""",
            """UID:recurring
RECURRENCE-ID;TZID=Asia/Jakarta:20261217T090000
DTSTART;TZID=Asia/Jakarta:20261217T090000
STATUS:CANCELLED""",
        )
        self.assertEqual(cards, {
            ("Stand-up", "2026-12-14", "09:00"),
            ("Moved stand-up", "2026-12-16", "11:00"),
            ("Stand-up", "2026-12-18", "09:00"),
        })

    def test_wib_range_rolls_at_midnight_on_any_day(self):
        before = datetime.fromisoformat("2026-12-31T16:59:59+00:00")
        after = datetime.fromisoformat("2026-12-31T17:00:00+00:00")
        self.assertEqual(sync.range_start(before), date(2026, 12, 28))
        self.assertEqual(sync.range_start(after), date(2026, 12, 29))


class LocalSyncTests(unittest.TestCase):
    def test_snapshot_preserves_events_on_both_sides_of_midnight_rollover(self):
        feeds = sync.CalendarSync({"personal": "one"})
        now = datetime.now(sync.WIB)
        start = sync.range_start(now)
        extra_day = (start + sync.WEEK).strftime("%Y%m%d")
        past_day = start.strftime("%Y%m%d")
        data = feed(f"UID:past\nDTSTART;VALUE=DATE:{past_day}\nSUMMARY:Past event",
                    f"UID:next\nDTSTART:{extra_day}T180000\nDURATION:PT1H\nSUMMARY:Upcoming event")
        with patch.object(sync, "download_feed", return_value=data):
            feeds.refresh()
        snapshot = feeds.snapshot(now)
        self.assertEqual([card["title"] for card in snapshot["events"]], ["Past event"])
        self.assertEqual([card["title"] for card in snapshot["nextDayEvents"]], ["Upcoming event"])
        self.assertEqual([card["title"] for card in feeds.snapshot(now + sync.DAY)["events"]], ["Upcoming event"])

    def test_replaces_events_and_keeps_other_feed_on_failure(self):
        feeds = sync.CalendarSync({"personal": "one", "c-l": "two"})
        now = datetime.now(sync.WIB)
        day = sync.range_start(now).strftime("%Y%m%d")
        personal = feed(f"UID:one\nDTSTART;VALUE=DATE:{day}\nSUMMARY:Personal event")
        work = feed(f"UID:two\nDTSTART;VALUE=DATE:{day}\nSUMMARY:Work event")
        with patch.object(sync, "download_feed", side_effect=[personal, work, feed(), OSError("secret URL")]):
            feeds.refresh()
            self.assertEqual({card["calendar"] for card in feeds.snapshot(now)["events"]}, {"personal", "c-l"})
            with self.assertLogs(level="WARNING") as log:
                feeds.refresh()
        result = feeds.snapshot(now)
        self.assertEqual([card["title"] for card in result["events"]], ["Work event"])
        self.assertEqual(result["sources"]["personal"]["state"], "synced")
        self.assertEqual(result["sources"]["c-l"]["state"], "stale")
        self.assertNotIn("secret URL", str(log.output))
        expired = feeds.snapshot(now + 2 * sync.WEEK)
        self.assertEqual(expired["events"], [])
        self.assertEqual(expired["sources"]["c-l"]["state"], "unavailable")

    def test_config_requires_both_feeds_and_uses_safe_errors(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            self.assertEqual(sync.load_config(path), {})
            config = {key: f"https://calendar.google.com/calendar/ical/{key}/private-token/basic.ics"
                      for key in sync.CALENDARS}
            path.write_text(json.dumps(config), encoding="utf-8")
            self.assertEqual(sync.load_config(path), config)
            config["c-l"] = "https://example.com/private-token"
            path.write_text(json.dumps(config), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, r"^Use a Google Calendar secret iCal URL for c-l\.$"):
                sync.load_config(path)

    def test_loopback_routes_only_serve_wallpaper_and_events(self):
        with sync.ThreadingHTTPServer((sync.HOST, 0), sync.WallpaperHandler) as server:
            server.feed_sync = sync.CalendarSync({})
            server.wallpaper = (sync.APP / "index.html").read_bytes()
            worker = Thread(target=server.serve_forever)
            worker.start()
            try:
                client = http.client.HTTPConnection(sync.HOST, server.server_port, timeout=3)
                self.addCleanup(client.close)
                for path, headers, status in [
                    ("/", {}, 200),
                    ("/api/week", {}, 200),
                    ("/calendars.local.json", {}, 404),
                    ("/api/week", {"Host": "example.com"}, 403),
                ]:
                    client.request("GET", path, headers=headers)
                    response = client.getresponse()
                    body = response.read()
                    self.assertEqual(response.status, status)
                    if path == "/api/week" and status == 200:
                        self.assertEqual(json.loads(body)["mode"], "sample")
                        self.assertEqual(response.getheader("Cache-Control"), "no-store")
                        self.assertEqual(response.getheader("Cross-Origin-Resource-Policy"), "same-origin")
            finally:
                server.shutdown()
                worker.join()


if __name__ == "__main__":
    unittest.main()
