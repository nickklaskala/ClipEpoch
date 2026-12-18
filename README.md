# ClipEpoch

**A Windows system tray clipboard tool for converting Unix epoch timestamps and dates.**
Copy a timestamp, open the tray icon, and select the format you need. No browser
or repeated pasting required.

## Features

- Detects 10-digit Unix timestamps in seconds and 13-digit timestamps in milliseconds.
- Converts supported date and time strings back to epoch seconds and milliseconds.
- Copies ISO 8601, local date and time, US, European, and other formats from the tray menu.
- Copies the current epoch time in milliseconds on demand.
- Adapts the tray icon and menu to the Windows system light/dark theme.
- Monitors the clipboard locally; no account or web service is needed.

## Requirements

- Windows (the tray click handler uses the Windows backend).
- Python 3.10 or newer, with `pip`.

## Installation

Open PowerShell in the repository directory:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

The virtual environment is local to this checkout and is not committed to Git.
You do not need to activate it; using its Python executable directly also avoids
PowerShell execution-policy changes.

## Run

```powershell
.\.venv\Scripts\python.exe clip_epoch.py
```

1. Copy an epoch timestamp such as `1700000000` or `1700000000123`, or a
   supported date such as `2023-11-14 22:13:20`.
2. Left-click or right-click the ClipEpoch icon in the Windows notification
   area. It may be under the hidden-icons arrow.
3. Select a conversion to copy it. Use **Copy current epoch (ms)** for the
   current time, **Check Clipboard Now** to refresh, or **Exit** to stop.

Keep the terminal open while the app runs. It checks the clipboard every half
second and does not start automatically with Windows. The tray icon and menu
update automatically when you change Windows' system theme.

## Supported inputs and time zones

Epoch inputs must be exactly 10 or 13 digits and resolve to a local year from
1970 through 2100. Date inputs include `YYYY-MM-DD`, `YYYY-MM-DD HH:MM:SS`,
`YYYY-MM-DDTHH:MM:SS`, and `YYYY-MM-DDTHH:MM:SSZ`, as well as common US,
European, and English month-name formats. Slash-separated 24-hour dates are
tried day-first before month-first, so `01/02/2026 10:30` means 1 February.

Dates without a timezone are interpreted in the computer's local timezone.
An ISO input ending in `Z` is interpreted as UTC. Output is local time except
for **ISO 8601 + Z**, which is UTC; the `ms+tz` format includes the local UTC
offset. Date-only inputs use midnight. The parser does not accept arbitrary
timezone offsets or fractional seconds in date strings.

## Privacy

While running, ClipEpoch reads clipboard text to detect timestamps and
holds the latest detected source and conversions in memory. Selecting an item
replaces the clipboard contents. It does not intentionally save clipboard
contents to disk or send them over the network. Exit the app to stop monitoring.

## Development

Run the standard-library test suite on Windows after installing the requirements:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The app's dependencies are listed in [requirements.txt](requirements.txt).
