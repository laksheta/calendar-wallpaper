"""Serve a loopback-only week view backed by two Google Calendar iCal feeds."""

import argparse
import json
import logging
import subprocess
from datetime import date, datetime, time, timedelta
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from logging.handlers import RotatingFileHandler
from pathlib import Path
from threading import Event, Lock, Thread
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import recurring_ical_events
from icalendar import Calendar


APP = Path(__file__).resolve().parent
HOST = "127.0.0.1"
PORT = 8765
WIB = ZoneInfo("Asia/Jakarta")
WEEK = timedelta(days=7)
DAY = timedelta(days=1)
CALENDARS = {"personal": "Personal", "c-l": "c-l"}
SYNC_SECONDS = 300
MAX_FEED_BYTES = 20 * 1024 * 1024


def load_config(path):
    if not path.exists():
        return {}
    try:
        config = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        raise ValueError("Read two calendar URLs from app/calendars.local.json.") from None
    if not isinstance(config, dict) or config.keys() != CALENDARS.keys():
        raise ValueError("Set both 'personal' and 'c-l' in app/calendars.local.json.")
    for key, value in config.items():
        try:
            url = urlsplit(value.strip())
            valid = (url.scheme == "https" and url.hostname in {"calendar.google.com", "www.google.com"}
                     and url.port in {None, 443} and url.username is None and url.password is None
                     and url.path.startswith("/calendar/ical/") and url.path.endswith(".ics"))
        except (AttributeError, ValueError):
            valid = False
        if not valid:
            raise ValueError(f"Use a Google Calendar secret iCal URL for {CALENDARS[key]}.")
        config[key] = value.strip()
    return config


def week_start(now):
    today = now.astimezone(WIB).date()
    return today - timedelta(days=today.weekday())


def download_feed(url):
    request = Request(url, headers={"Accept": "text/calendar"})
    with urlopen(request, timeout=15) as response:
        data = response.read(MAX_FEED_BYTES + 1)
    if len(data) > MAX_FEED_BYTES:
        raise ValueError("Feed is too large.")
    return data


def in_jakarta(value, calendar_zone):
    if not isinstance(value, datetime):
        return datetime.combine(value, time.min, WIB)
    if value.tzinfo is None:
        value = value.replace(tzinfo=calendar_zone)
    return value.astimezone(WIB)


def project_events(data, key, start_day, end_day):
    calendar = Calendar.from_ical(data)
    try:
        calendar_zone = ZoneInfo(str(calendar.get("X-WR-TIMEZONE", WIB.key)))
    except (ValueError, ZoneInfoNotFoundError):
        calendar_zone = WIB

    # Include adjacent dates while expanding recurrence in the source time zone.
    occurrences = recurring_ical_events.of(calendar, skip_bad_series=True).between(start_day - DAY, end_day + DAY)
    cards = []
    for occurrence in occurrences:
        if occurrence.get("STATUS") == "CANCELLED":
            continue
        start = occurrence.decoded("DTSTART")
        all_day = not isinstance(start, datetime)
        duration = occurrence.decoded("DURATION", DAY if all_day else timedelta())
        end = occurrence.decoded("DTEND", start + duration)
        starts = in_jakarta(start, calendar_zone)
        ends = max(in_jakarta(end, calendar_zone), starts)
        last_day = (ends - timedelta(microseconds=1)).date() if ends > starts else starts.date()
        day = max(starts.date(), start_day)
        title = str(occurrence.get("SUMMARY", "")).strip() or "Untitled event"
        timing = {} if all_day else {"start": starts.isoformat(), "end": ends.isoformat()}
        while day < end_day and day <= last_day:
            card_time = ""
            if not all_day:
                card_time = starts.strftime("%H:%M") if day == starts.date() else "Continues"
            cards.append({"day": day.isoformat(), "calendar": key, "title": title, "time": card_time, **timing})
            day += DAY
    return cards


class CalendarSync:
    def __init__(self, urls):
        self.urls = urls
        self.sources = {key: {"state": "waiting", "updated": None, "events": []} for key in urls}
        self.lock = Lock()

    def refresh(self):
        start = week_start(datetime.now(WIB))
        end = start + 2 * WEEK
        for key, url in self.urls.items():
            try:
                events = project_events(download_feed(url), key, start, end)
            except Exception as error:
                # HTTP and parser errors can contain feed URLs or event text.
                detail = f"HTTP {error.code}" if isinstance(error, HTTPError) else type(error).__name__
                logging.warning("%s calendar refresh failed (%s)", CALENDARS[key], detail)
                with self.lock:
                    source = self.sources[key]
                    source["state"] = "stale" if source["updated"] else "unavailable"
                continue

            with self.lock:
                self.sources[key] = {"state": "synced", "updated": datetime.now(WIB).isoformat(),
                                     "events": events, "until": end}

    def run(self, stop):
        while not stop.is_set():
            self.refresh()
            stop.wait(SYNC_SECONDS)

    def snapshot(self, now):
        start = week_start(now)
        first_day, next_week = start.isoformat(), (start + WEEK).isoformat()
        with self.lock:
            states = {}
            for key, value in self.sources.items():
                state = value["state"] if start < value.get("until", date.max) else "unavailable"
                states[key] = {"state": state, "updated": value["updated"]}
            events = [event for source in self.sources.values() for event in source["events"]
                      if first_day <= event["day"] <= next_week]
        events.sort(key=lambda event: (event["day"], event["time"] != "", event["time"] != "Continues",
                                       event["time"], event["title"].casefold()))
        return {"mode": "live" if self.urls else "sample", "weekStart": first_day, "sources": states,
                "events": [event for event in events if event["day"] < next_week],
                "nextDayEvents": [event for event in events if event["day"] == next_week]}


class WallpaperHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        host = f"{HOST}:{self.server.server_port}"
        if self.headers.get("Host") != host:
            self.send_error(HTTPStatus.FORBIDDEN)
            return

        path = urlsplit(self.path).path
        if path in {"/", "/index.html"}:
            content = self.server.wallpaper
            content_type = "text/html; charset=utf-8"
        elif path == "/api/week":
            content = json.dumps(self.server.feed_sync.snapshot(datetime.now(WIB))).encode("utf-8")
            content_type = "application/json"
        else:
            self.send_error(HTTPStatus.NOT_FOUND)
            return

        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'unsafe-inline'; "
                         "style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(content)

    def log_message(self, format, *args):
        pass


def start_lively():
    command = "(Get-StartApps | Where-Object Name -in 'Lively Wallpaper','Lively' | Select-Object -First 1).AppID"
    try:
        result = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command],
                                capture_output=True, text=True, check=True, timeout=15,
                                creationflags=subprocess.CREATE_NO_WINDOW)
        app_id = result.stdout.strip()
        if not app_id:
            logging.warning("Lively Wallpaper was not found in the Windows Start menu.")
            return
        subprocess.Popen(["explorer.exe", f"shell:AppsFolder\\{app_id}"], creationflags=subprocess.CREATE_NO_WINDOW)
    except (OSError, subprocess.SubprocessError):
        logging.warning("Lively could not be opened. Start it from the Windows Start menu.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=PORT, help=f"loopback port (default {PORT})")
    parser.add_argument("--start-lively", action="store_true", help="start Lively after binding the local server on Windows")
    args = parser.parse_args()
    log_options = {}
    if args.start_lively:
        log_path = APP / ".local" / "sync.log"
        log_path.parent.mkdir(exist_ok=True)
        log_options["handlers"] = [RotatingFileHandler(log_path, maxBytes=256_000, backupCount=1, encoding="utf-8")]
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", **log_options)
    try:
        feeds = CalendarSync(load_config(APP / "calendars.local.json"))
        with ThreadingHTTPServer((HOST, args.port), WallpaperHandler) as server:
            server.wallpaper = (APP / "index.html").read_bytes()
            server.feed_sync = feeds
            stop = Event()
            if feeds.urls:
                Thread(target=feeds.run, args=(stop,), daemon=True).start()
            logging.info("Calendar wallpaper at http://%s:%s/", HOST, server.server_port)
            if args.start_lively:
                Thread(target=start_lively, daemon=True).start()
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
            finally:
                stop.set()
    except (OSError, ValueError) as error:
        logging.error("Calendar Wallpaper: %s", error)
        parser.exit(1)


if __name__ == "__main__":
    main()
