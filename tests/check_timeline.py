"""Check the rolling timeline in Microsoft Edge with synthetic events."""

import argparse
from datetime import datetime
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parents[1]
HTML = ROOT / "app" / "index.html"


def set_time(page, value):
    page.clock.set_system_time(datetime.fromisoformat(value))
    page.clock.run_for(5_000)


def check_sample(page, screenshot):
    page.clock.install(time=datetime.fromisoformat("2026-12-17T14:26:00+07:00"))
    page.goto(HTML.as_uri())
    expect(page.locator(".day")).to_have_count(7)
    expect(page.locator(".timeline-range")).to_have_text("14:26–20:26")
    expect(page.locator(".today-all-day")).to_contain_text("Renew library card")
    expect(page.locator(".today-later")).to_contain_text("Later today · 21:00")
    expect(page.locator(".today-later")).to_contain_text("Read")

    handoff = page.locator(".timeline-event", has_text="Design handoff")
    check_in = page.locator(".timeline-event", has_text="Team check-in")
    gym = page.locator(".timeline-event", has_text="Gym")
    handoff_box, check_in_box, gym_box = (card.bounding_box() for card in (handoff, check_in, gym))
    assert abs(gym_box["height"] / handoff_box["height"] - 1.5) < 0.02
    assert handoff_box["x"] + handoff_box["width"] <= check_in_box["x"]

    if screenshot:
        page.screenshot(path=ROOT / "visuals" / "week-view.png")
    for width, height in ((1366, 768), (1280, 720), (1024, 576)):
        page.set_viewport_size({"width": width, "height": height})
        assert page.evaluate("document.documentElement.scrollHeight === innerHeight && document.documentElement.scrollWidth === innerWidth")
        expect(handoff).to_be_visible()

    set_time(page, "2026-12-17T15:01:00+07:00")
    expect(page.locator(".timeline-range")).to_have_text("15:01–21:01")
    expect(page.locator(".timeline-event", has_text="Read")).to_have_count(1)
    set_time(page, "2026-12-17T18:15:00+07:00")
    expect(handoff).to_have_count(0)
    expect(gym).to_have_css("top", "0px")
    remaining = gym.evaluate("card => parseFloat(card.style.getPropertyValue('--event-height'))")
    assert abs(remaining - 100 * 75 / 360) < 0.01


def check_midnight(page):
    page.clock.install(time=datetime.fromisoformat("2026-12-20T23:40:00+07:00"))
    sunday = "2026-12-20"
    monday = "2026-12-21"
    midnight = {"title": "Overnight event", "calendar": "c-l", "day": sunday, "time": "23:00",
                "start": f"{sunday}T23:00:00+07:00", "end": f"{monday}T00:30:00+07:00"}
    continued = {**midnight, "day": monday, "time": "Continues"}
    early = {"title": "Monday event", "calendar": "personal", "day": monday, "time": "02:00",
             "start": f"{monday}T02:00:00+07:00", "end": f"{monday}T03:00:00+07:00"}

    def serve(route):
        if route.request.url.endswith("/api/week"):
            new_week = page.evaluate("new Date().toISOString()") >= "2026-12-20T17:00:00.000Z"
            route.fulfill(json={
                "mode": "live", "weekStart": monday if new_week else "2026-12-14",
                "sources": {"personal": {"state": "synced", "updated": midnight["start"]},
                            "c-l": {"state": "synced", "updated": midnight["start"]}},
                "events": [continued, early] if new_week else [midnight],
                "nextDayEvents": [] if new_week else [continued, early],
            })
        else:
            route.fulfill(path=HTML, content_type="text/html")

    page.route("http://127.0.0.1:6876/**", serve)
    page.goto("http://127.0.0.1:6876/")
    expect(page.locator(".today .day-label")).to_have_text("Sun")
    expect(page.locator(".timeline-range")).to_have_text("23:40–05:40")
    expect(page.locator(".timeline-event", has_text="Overnight event")).to_have_count(1)
    expect(page.locator(".timeline-event", has_text="Monday event")).to_have_count(1)

    set_time(page, "2026-12-21T00:05:00+07:00")
    expect(page.locator(".today .day-label")).to_have_text("Mon")
    expect(page.locator(".timeline-event", has_text="Overnight event")).to_have_count(1)
    expect(page.locator(".timeline-event", has_text="Monday event")).to_have_count(1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--screenshot", action="store_true", help="update the sample screenshot")
    args = parser.parse_args()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="msedge")
        errors = []
        for check in (lambda page: check_sample(page, args.screenshot), check_midnight):
            page = browser.new_page(viewport={"width": 1440, "height": 900}, timezone_id="America/Los_Angeles")
            page.on("pageerror", lambda error: errors.append(str(error)))
            check(page)
            page.close()
        assert not errors, errors
    print("Edge timeline checks passed.")


if __name__ == "__main__":
    main()
