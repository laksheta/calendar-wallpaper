# Set up Calendar Wallpaper on Windows 11

## Preview sample events

1. Download and run the [free GitHub installer for Lively Wallpaper v2.2.1.0](https://github.com/lively-community/lively/releases/download/v2.2.1.0/lively_setup_x86_full_v2210.exe), then open Lively. This open-source release requires no subscription. The Microsoft Store edition may show an offer for its premium wallpaper gallery. [Lively's explanation of the Store offer](https://github.com/lively-community/lively/issues/3332)
2. In Lively, choose **Add Wallpaper** (**+**), then **Browse**, and select [app/index.html](../app/index.html). Name it **Calendar Wallpaper – Sample** if prompted, then select it in the Library.
3. Press **Win+D** to show the desktop. Check that the week fills the screen, desktop icons stay visible, and any normal app window opens in front of the wallpaper. Today should be highlighted and the clock should show WIB.

You can also open `app/index.html` directly in Edge. The sample uses the current date in Jakarta and runs offline without Python or calendar configuration. Lively's Windows 11 web player uses WebView2. [Lively Web Player documentation](https://github.com/lively-community/lively/wiki/Web-Player)

Today stays in the center, flanked by the previous three days and the next three days. The date range advances at midnight WIB. Today shows a rolling six-hour timeline. Finished events drop out and upcoming events slide into view as the clock advances. Blocks are sized by the portion of each event inside the window, and overlapping events sit side by side. All-day events sit above the timeline. The row below the timeline shows the next event outside the window when one is available. Each other day shows its full agenda in chronological order on the same screen. Its equal-height cards get smaller on busy days and can flow into side-by-side lists. Long titles may be shortened in compact cards.

Click **Open Google Calendar** at the bottom right to open the site in your default browser. If clicks do not reach the wallpaper, check **Lively → Settings → Wallpaper → Interaction → Wallpaper Input** and enable mouse input. The link uses Lively's WebView2 browser engine to open the site. [Lively mouse input settings](https://github.com/lively-community/lively/wiki/Web-Guide-IV-:-Interaction#mouse--keyboard)

## Connect Google Calendar

1. Open PowerShell in the downloaded `calendar-wallpaper` folder. Run these commands to create `calendars.local.json` inside its `app` folder and open it in Notepad. The first command keeps any links you already saved.

   ```powershell
   if (-not (Test-Path app\calendars.local.json)) {
       Copy-Item app\calendars.example.json app\calendars.local.json
   }
   notepad app\calendars.local.json
   ```

2. In Google Calendar on the web, click **⚙️ → Settings**. Under **Settings for my calendars**, select your main calendar, which may be listed under your name or email address. Open **Integrate calendar** and copy the **Secret address in iCal format**. Google Workspace administrators can restrict this setting. [Google Calendar instructions](https://support.google.com/calendar/answer/37648)
3. Return to Notepad and replace `PASTE_PERSONAL_SECRET_ICAL_URL_HERE` with that copied link. Repeat step 2 for `c-l`, then replace `PASTE_C_L_SECRET_ICAL_URL_HERE` with its link. Keep the quotation marks around both values and save with **Ctrl+S**. The sync reads this file from `app/calendars.local.json`, which Git ignores.
4. Use Python 3.14 and run these commands from the repository root. If `.venv` already exists, start with the second command. [Python for Windows](https://www.python.org/downloads/windows/)

   ```powershell
   py -3.14 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r app\requirements.txt
   .\.venv\Scripts\python.exe app\sync.py
   ```

5. Leave that PowerShell window open and visit [the local wallpaper](http://127.0.0.1:8765/) in Edge. Look for **Synced at … WIB** in the footer. Without a local configuration file, the server displays the sample.
6. In Lively, choose **Add Wallpaper** (**+**), enter `http://127.0.0.1:8765/`, and click the arrow immediately to the right of the URL field. Name the entry **Calendar Wallpaper – Live** and click **OK** in the wallpaper details window. Press **Win+D** to see the live agenda. [Lively Web Player documentation](https://github.com/lively-community/lively/wiki/Web-Player)

Continue editing events in Google Calendar. The sync process fetches both feeds on launch and every five minutes. The wallpaper checks the local service every 30 seconds. If a feed fails after a successful refresh, its events remain visible with a **cached** label while the process retries. If Google has yet to update the iCal feed, the next refresh can still return the previous version.

## Start at Windows sign-in

1. Apply **Calendar Wallpaper – Live** in Lively first. In **Lively → Settings → General**, turn off **Start with Windows**. The project shortcut will start the sync before it opens Lively. Stop the manually launched Python process with **Ctrl+C**.
2. From the repository root in PowerShell, run this once to create a shortcut in your user Startup folder. It uses the quiet Python launcher and starts Lively from the Start menu registration.

   ```powershell
   $repo = (Get-Location).Path
   $startup = [Environment]::GetFolderPath('Startup')
   $shortcut = (New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $startup 'Calendar Wallpaper.lnk'))
   $shortcut.TargetPath = Join-Path $repo '.venv\Scripts\pythonw.exe'
   $shortcut.Arguments = '"' + (Join-Path $repo 'app\sync.py') + '" --start-lively'
   $shortcut.WorkingDirectory = $repo
   $shortcut.Save()
   ```

3. Sign out and back in, then press **Win+D**. If the wallpaper is missing, check `app/.local/sync.log` and confirm the local page opens in Edge. If the log says Lively was not found, open Lively from Start and check that its Start menu entry is named **Lively Wallpaper**.

To remove automatic startup, open **Win+R → `shell:startup`** and delete **Calendar Wallpaper**. For the standalone sample, use the **Lively Wallpaper** toggle under **Windows Settings → Apps → Startup**. [Microsoft's guide to startup apps](https://support.microsoft.com/en-us/windows/experience/startup-boot/configure-startup-applications-in-windows)

## Fix wallpaper flicker

If the calendar briefly disappears, Windows shows the next background picture, and the calendar comes back, check whether Windows is running a desktop slideshow. On the laptop where this was observed, Lively's logs showed its desktop layer being recreated every 30 minutes, matching the Windows slideshow interval. Updating calendar events only redraws the page inside that layer.

Open **Windows Settings → Personalization → Background**. Under **Personalize your background**, switch from **Slideshow** to **Picture** or **Solid color** to stop Windows from rotating the background underneath Lively. A dark picture or solid color close to the calendar's background can make brief transitions less noticeable when Lively starts. [Microsoft's background settings guide](https://support.microsoft.com/en-us/windows/experience/personalization/change-the-desktop-background-in-windows)
