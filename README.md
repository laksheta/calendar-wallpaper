# Calendar Wallpaper

A free, read-only Lively Wallpaper agenda for your Windows 11 desktop. Today stays in the center, with the previous three days on the left and the next three on the right. Today's six-hour timeline runs in WIB (`Asia/Jakarta`), with distinct colors for Personal and `c-l`.

![Calendar Wallpaper in Edge with Thursday’s six-hour timeline and all 14 Friday events visible](visuals/week-view.png)

[Download the free Lively Wallpaper Windows installer](https://github.com/lively-community/lively/releases/download/v2.2.1.0/lively_setup_x86_full_v2210.exe)

## Tutorial

1. **Preview the sample.** Clone or download this repository. In Lively, choose **Add Wallpaper → Browse**, select `app/index.html`, and press **Win+D** to see the sample week on your desktop.
2. **Create the local calendar file.** Open PowerShell in the downloaded `calendar-wallpaper` folder. Run these commands to make and open `app/calendars.local.json`.

   ```powershell
   if (-not (Test-Path app\calendars.local.json)) {
       Copy-Item app\calendars.example.json app\calendars.local.json
   }
   notepad app\calendars.local.json
   ```

3. **Copy your two Google Calendar links into that file.** On the Google Calendar website, go to **⚙️ → Settings → Settings for my calendars**. Select your main calendar, which may appear under your name or email. Under **Integrate calendar**, copy the **Secret address in iCal format**. In Notepad, replace the placeholder next to `personal` with the link, keeping the quotation marks. Repeat for `c-l` and press **Ctrl+S**. Keep the links in this Git-ignored local file. [Google Calendar setup details](docs/setup.md#connect-google-calendar)
4. **Start the sync.** With Python 3.14 installed, run these commands in PowerShell from the repository folder.

   ```powershell
   py -3.14 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r app\requirements.txt
   .\.venv\Scripts\python.exe app\sync.py
   ```

5. **Apply the live wallpaper.** Leave PowerShell open. In Lively, choose **Add Wallpaper**, enter `http://127.0.0.1:8765/`, and click the arrow beside the URL field. Name the wallpaper and click **OK**. Press **Win+D** and look for **Synced at … WIB**. Use **Open Google Calendar** at the bottom right to open the calendar in your browser. [Windows sign-in setup](docs/setup.md#start-at-windows-sign-in)

## Project files

- [Sample preview, Google Calendar sync, and Windows sign-in setup](docs/setup.md)
- [Troubleshoot wallpaper flicker](docs/setup.md#fix-wallpaper-flicker)
- [Wallpaper HTML](app/index.html)
- [Local sync program](app/sync.py)
- [Validation plan and results](tests/README.md)

---

**Created by** kl · [krishnalaksheta@gmail.com](mailto:krishnalaksheta@gmail.com)  
**Generated with** AI: Codex (OpenAI), Gemini (Google)
