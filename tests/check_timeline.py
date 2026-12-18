"""Check the timeline and full-day agendas in Edge with synthetic events."""

import argparse
from datetime import datetime, timedelta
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
    expect(page.locator(".day").nth(4).locator(".events .event:visible")).to_have_count(14)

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

    calendar_url = "https://calendar.google.com/"
    page.context.route(calendar_url, lambda route: route.fulfill(body="Google Calendar"))
    with page.expect_popup() as opened:
        page.get_by_role("link", name="Open Google Calendar").click()
    expect(opened.value).to_have_url(calendar_url)
    expect(page).to_have_url(HTML.as_uri())
    expect(page.locator(".day")).to_have_count(7)
    opened.value.close()


def check_full_agenda(page):
    page.clock.install(time=datetime.fromisoformat("2026-12-17T14:26:00+07:00"))
    first = datetime.fromisoformat("2026-12-18T06:00:00+07:00")
    events = []
    for index in range(40):
        start = first + timedelta(minutes=25 * index)
        events.append({"day": "2026-12-18", "time": start.strftime("%H:%M"), "start": start.isoformat(),
                       "end": (start + timedelta(minutes=20)).isoformat(),
                       "calendar": "personal" if index % 2 else "c-l", "title": f"Task {index + 1:02}"})

    def serve(route):
        if route.request.url.endswith("/api/week"):
            route.fulfill(json={"mode": "live", "weekStart": "2026-12-14", "events": events,
                                "sources": {"personal": {"state": "synced", "updated": first.isoformat()}}})
        else:
            route.fulfill(path=HTML, content_type="text/html")

    page.route("http://127.0.0.1:6876/**", serve)
    page.goto("http://127.0.0.1:6876/")
    agenda = page.locator(".day").nth(4).locator(".events")
    cards = agenda.locator(".event")
    expect(cards).to_have_count(40)
    expect(cards.last).to_have_attribute("title", "22:15 · Task 40")
    first_card = cards.first.element_handle()
    set_time(page, "2026-12-17T14:27:00+07:00")
    expect(page.locator(".timeline-range")).to_have_text("14:27–20:27")
    assert first_card.evaluate("card => card.isConnected")

    for width, height in ((1440, 900), (1280, 720), (1024, 576)):
        page.set_viewport_size({"width": width, "height": height})
        expect(agenda.locator(".event:visible")).to_have_count(40)
        page.wait_for_function("""() => {
          const agenda = document.querySelectorAll('.day')[4].querySelector('.events');
          const list = agenda.getBoundingClientRect();
          const boxes = [...agenda.querySelectorAll('.event')].map(card => card.getBoundingClientRect());
          return boxes.every(box => box.top >= list.top && box.bottom <= list.bottom + 1 && box.height >= 8)
            && boxes.every(box => Math.abs(box.height - boxes[0].height) < 0.1)
            && new Set(boxes.map(box => box.left)).size === 2;
        }""")
        assert page.evaluate("document.documentElement.scrollHeight === innerHeight && document.documentElement.scrollWidth === innerWidth")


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
                "mode": "live", "weekStart": "2026-12-18" if new_week else "2026-12-17",
                "sources": {"personal": {"state": "synced", "updated": midnight["start"]},
                            "c-l": {"state": "synced", "updated": midnight["start"]}},
                "events": [midnight, continued, early],
                "nextDayEvents": [],
            })
        else:
            route.fulfill(path=HTML, content_type="text/html")

    page.route("http://127.0.0.1:6876/**", serve)
    page.goto("http://127.0.0.1:6876/")
    expect(page.locator(".day-label")).to_have_text(["Thu", "Fri", "Sat", "Sun", "Mon", "Tue", "Wed"])
    expect(page.locator(".day").nth(3)).to_have_attribute("aria-current", "date")
    expect(page.locator(".timeline-range")).to_have_text("23:40–05:40")
    expect(page.locator(".timeline-event", has_text="Overnight event")).to_have_count(1)
    expect(page.locator(".timeline-event", has_text="Monday event")).to_have_count(1)

    set_time(page, "2026-12-21T00:05:00+07:00")
    expect(page.locator(".day-label")).to_have_text(["Fri", "Sat", "Sun", "Mon", "Tue", "Wed", "Thu"])
    expect(page.locator(".day").nth(3)).to_have_attribute("aria-current", "date")
    expect(page.locator(".timeline-event", has_text="Overnight event")).to_have_count(1)
    expect(page.locator(".timeline-event", has_text="Monday event")).to_have_count(1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--screenshot", action="store_true", help="update the sample screenshot")
    args = parser.parse_args()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="msedge")
        errors = []
        for check in (lambda page: check_sample(page, args.screenshot), check_full_agenda, check_midnight):
            page = browser.new_page(viewport={"width": 1440, "height": 900}, timezone_id="America/Los_Angeles")
            page.on("pageerror", lambda error: errors.append(str(error)))
            check(page)
            page.close()
        assert not errors, errors
    print("Edge timeline and full-day agenda checks passed.")


if __name__ == "__main__":
    main()
