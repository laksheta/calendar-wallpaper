# Validation plan and results

[Project overview](../README.md)

## First milestone

Display a read-only Monday–Sunday week with example events in WIB. The sample should run from a single local HTML file.

| Check | Expected result | Actual result |
| --- | --- | --- |
| Open `app/index.html` in Edge. | Seven days, a timeline for today, and separate calendar colors. The view fits a laptop viewport without scrolling. | Passed on Windows in Microsoft Edge with Playwright at 1440×900, 1366×768, 1280×720, and 1024×576. The README shows the 1440×900 render. |
| Advance the clock across Sunday midnight in Jakarta. | Today moves from Sunday to Monday and the calendar shows the new week. The WIB clock ignores the browser's local time zone. | Passed in Edge with a Los Angeles browser time zone and a simulated WIB week boundary on 21 December 2026. |
| [Import the HTML into Lively](../docs/setup.md) and press **Win+D**. Open and minimize a normal window. | Calendar sits behind desktop icons and normal windows. It remains visible when showing the desktop. | Pending on a Windows desktop with Lively installed. |

Browser checks ran on 17 December 2026.

## Six-hour timeline and full-day agendas

Run the Edge check with synthetic events from the repository root. Playwright is only needed for this browser check.

```powershell
.\.venv\Scripts\python.exe -m pip install playwright
.\.venv\Scripts\python.exe tests\check_timeline.py
```

Passed on 17 December 2026. Event heights matched their durations, overlapping events sat side by side, and all-day events stayed above the scale. Moving the simulated clock brought a later event onto the timeline, removed a finished event, and clipped an ongoing event to the remaining time. The timeline showed Monday events on Sunday night and highlighted Monday when the Jakarta week changed.

The same check fit all 40 events in a synthetic Friday into equal-height cards at 1440×900, 1280×720, and 1024×576 without scrolling. The last event remained inside its day column. Advancing the clock on Thursday left Friday's cards in place.

The Edge check also clicks **Open Google Calendar** and verifies that Google Calendar opens in a new tab while the wallpaper page stays open. The test intercepts the Google Calendar URL, so it runs without a Google account.

## Live sync and sign-in

From the repository root after installing the dependencies, run the repeatable iCal and local server checks.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

| Check | Expected result | Actual result |
| --- | --- | --- |
| Run the Python suite above. | Correct WIB conversion and week bounds, event durations across midnight, recurring instances with edits and cancellations, cached events on feed failure, and loopback routes. | All nine passed with Python 3.14 on Windows on 17 December 2026. |
| Open the loopback wallpaper in Edge with two fixture iCal feeds. Edit a title, make the other feed fail, then restore it. Interrupt and restore the browser's connection to the local server. | Two colors and WIB times render, the edit appears without a reload, the failing calendar stays visible as cached, and polling recovers. | Passed in Edge with two local HTTP fixture feeds on 17 December 2026. |
| [Connect both private Google feeds](../docs/setup.md#connect-google-calendar). | Both feeds report synced, and Lively applies the local website wallpaper. | Passed on 17 December 2026. The local service reported both feeds as synced, and Lively's active wallpaper and WebView2 process used the loopback URL. |
| [Add the Startup shortcut](../docs/setup.md#start-at-windows-sign-in), sign out and back in, and press **Win+D**. | The loopback server starts first and Lively restores the wallpaper. Icons remain visible and normal windows open in front. | Installed the shortcut in the Windows Startup folder. With Lively and the sync stopped, launching that shortcut started both processes, synced both feeds, and restored the live WebView2 wallpaper. The next actual Windows sign-in remains to be observed. |
