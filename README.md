# Calendar Wallpaper

A free, read-only Lively Wallpaper agenda for your Windows 11 desktop. It shows Monday through Sunday in WIB (`Asia/Jakarta`), with a rolling six-hour timeline for today and distinct colors for Personal and `c-l`.

![Calendar Wallpaper in Edge with a six-hour timeline for Thursday, overlapping sample events, and the next event later that day](visuals/week-view.png)

[Download the free Lively Wallpaper Windows installer](https://github.com/lively-community/lively/releases/download/v2.2.1.0/lively_setup_x86_full_v2210.exe)

## Tutorial

1. **Preview the sample.** Clone or download this repository. In Lively, choose **Add Wallpaper → Browse**, select `app/index.html`, and press **Win+D** to see the sample week on your desktop.
2. **Connect your calendars.** Copy `app/calendars.example.json` to `app/calendars.local.json`. In Google Calendar, find your main calendar under **Settings for my calendars**. It may be listed under your name or email. Open **Integrate calendar** and paste its **Secret address in iCal format** into `personal` in the local file. Repeat for `c-l`. Git ignores this file.
3. **Start the sync.** With Python 3.14 installed, run these commands in PowerShell from the repository folder.

   ```powershell
   py -3.14 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r app\requirements.txt
   .\.venv\Scripts\python.exe app\sync.py
   ```

4. **Apply the live wallpaper.** Leave PowerShell open. In Lively, choose **Add Wallpaper**, enter `http://127.0.0.1:8765/`, and click the arrow beside the URL field. Name the wallpaper and click **OK**. Keep editing events in Google Calendar. To launch both the sync and Lively automatically, follow the [Windows sign-in setup](docs/setup.md#start-at-windows-sign-in).

## Project files

- [Sample preview, Google Calendar sync, and Windows sign-in setup](docs/setup.md)
- [Wallpaper HTML](app/index.html)
- [Local sync program](app/sync.py)
- [Validation plan and results](tests/README.md)
