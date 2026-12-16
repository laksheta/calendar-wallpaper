# Validation plan and results

[Project overview](../README.md)

## First milestone

Display a read-only Monday–Sunday week with example events in WIB. The sample should run from a single local HTML file.

| Check | Expected result | Actual result |
| --- | --- | --- |
| Open `app/index.html` in Edge. | Seven days, 15 sample events, and separate calendar colors. The view fits a laptop viewport without scrolling. | Passed on Windows in Microsoft Edge with Playwright at 1440×900, 1366×768, 1280×720, and 1024×576. The README shows the 1440×900 render. |
| Advance the clock across Sunday midnight in Jakarta. | Today moves from Sunday to Monday and the calendar shows the new week. The WIB clock ignores the browser's local time zone. | Passed in Edge with a Los Angeles browser time zone and a simulated WIB week boundary on 21 December 2026. |
| [Import the HTML into Lively](../docs/setup.md) and press **Win+D**. Open and minimize a normal window. | Calendar sits behind desktop icons and normal windows. It remains visible when showing the desktop. | Pending on a Windows desktop with Lively installed. |

Browser checks ran on 17 December 2026.
