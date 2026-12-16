# Calendar Wallpaper

A free, read-only Lively Wallpaper agenda for your Windows 11 desktop. The wallpaper shows Monday through Sunday in WIB (`Asia/Jakarta`), highlights today, and shows Google Calendar events from Personal and `c-l` in distinct colors.

![Calendar Wallpaper in Edge with seven days, a highlighted Thursday, and sample events](visuals/week-view.png)

[Download Lively Wallpaper for Windows](https://github.com/lively-community/lively#download)

## Status

The standalone sample and the local iCal sync are ready to use. Edge checks covered the layout, WIB week rollover, and refresh and recovery with two test feeds. The final Lively desktop and Windows sign-in checks need a Windows session with Lively installed. Your private feeds can be connected using the local configuration.

## Project files

- [Sample preview, Google Calendar sync, and Windows sign-in setup](docs/setup.md)
- [Wallpaper HTML](app/index.html)
- [Local sync program](app/sync.py)
- [Validation plan and results](tests/README.md)
