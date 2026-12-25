# NET SPEED PRO

A network speed test tool for two platforms: **Windows desktop · Android app** — one algorithm, one unit convention, one data format, plus **light / dark / follow-system** theming and a standalone **GB-scale stress test** on both.

[中文](README.md) | **English**

> Every number comes from real HTTP traffic: downloads issue real ranged requests against a real file, uploads send real request bodies, latency is measured with real TCP handshakes. There is no simulated data and no fake progress bar anywhere in this project.

![Windows main window](screenshots/windows/01_speed.png)

## Platforms at a glance

| | Windows | Android |
| --- | --- | --- |
| Stack | Python 3 + PySide6 | Kotlin + Jetpack Compose |
| Minimum OS | Windows 10 | Android 10 (API 29) |
| Deliverable | `NET_SPEED_PRO_V1.0_Setup.exe` (custom installer wizard, installs to `D:\NET SPEED PRO V1.0`) | `NET_SPEED_PRO.apk` (signed, installs directly) |
| Verified | Packaged, installed, tested on the installed build | Tested on emulator and on a real phone |
| UI | Dashboard / Stress test / Threads / History / Servers / Settings, light or dark | Five tabs (including stress test), portrait-first, light or dark |

## Features

- **Multi-threaded testing**: 1 / 2 / 4 / 8 / 16 / 32 / 64 threads, plus a custom thread count and automatic thread tuning.
- **Download and upload**: live download speed, live upload speed, progress, bytes transferred.
- **Network quality**: ping, jitter and packet loss from 10 TCP handshake samples.
- **History**: local SQLite, with CSV / Excel / HTML report export.
- **Live charts**: one sparkline each for download and upload, sampled every 200 ms.
- **Control**: start / pause / resume / stop, with paused time excluded from the average.
- **Multiple servers**: several built-in test endpoints with automatic selection, and a custom URL in settings.
- **Units**: Mbps / MB/s / KB/s, computed identically on both platforms.
- **Light mode**: follow system / light / dark, switches instantly, the choice persists; dark keeps the original v1.0 colours.
- **Stress test**: a dedicated page where the data cap is set in **GB** (1 / 2 / 5 / 10 GB, custom 0.5–12 GB) and the duration cap in **seconds** (60 / 300 / 600 / 1800 s, custom 30–7200 s), ending on whichever limit hits first while pushing real traffic.

## Theming

Both apps offer three modes: **follow system** (default), **light** and **dark**. Manual switching applies immediately with no restart; in follow-system mode the app tracks the OS setting — Windows polls the `AppsUseLightTheme` registry value every 5 seconds, Android follows the system night mode and recreates the UI.

The palettes are more than an inversion: gauge ticks, track, progress-arc gradient, the big value, the mini metric tiles, the window title bar (Windows) and the status/navigation bar icons (Android) all follow the theme. Dark mode is byte-for-byte the v1.0 look.

Windows, light (speed / settings / history):

![Windows light speed page](screenshots/windows/theme_light_speed.png)
![Windows light settings page](screenshots/windows/theme_light_settings.png)
![Windows light history page](screenshots/windows/theme_light_history.png)

Android, light and dark (Redmi K20 Pro, Android 13):

<img src="screenshots/android/n01_theme_light_home.png" width="260" alt="Android light speed page" /> <img src="screenshots/android/n03_theme_light_result.png" width="260" alt="Android light test result" /> <img src="screenshots/android/n06_theme_dark_home.png" width="260" alt="Android dark speed page" />

## Stress test (v1.2)

A normal speed test runs for a fixed time and reports speed. The stress test inverts that: **give it a byte cap or a duration cap and it keeps the link saturated until that cap is reached**, so you can see the average, peak and stability under sustained full load.

Identical parameters on both platforms:

| Parameter | Presets | Custom range | Default |
| --- | --- | --- | --- |
| Direction | download / upload (one direction per run) | — | download |
| Data cap | 1 / 2 / 5 / 10 GB | 0.5–12 GB (step 0.5) | 5 GB |
| Duration cap | 60 / 300 / 600 / 1800 s | 30–7200 s | 300 s |
| Threads | 4 / 8 / 16 / 32 / 64 (Android keeps 1–64) | same | 16 |

- **First limit wins**: the run ends when the byte cap is reached, the time cap is reached, or you press stop. Two progress bars — bytes and time — advance together.
- **Can exceed the source file size**: stress downloads wrap the segment queue around, returning to the start of the test file and taking the next segment, so a 12 GB target is genuinely filled instead of idling.
- **Stored separately**: results go into the same history database and are tagged with `kind`; stress rows carry an amber “压测” badge and also show the bytes uploaded, and CSV export gains a type column.
- **Android foreground service**: the notification shows “direction speed · sent/cap · elapsed/limit” live and ends with “压测结束”.

Windows stress page (light idle / dark running / dark finished):

![Windows stress page](screenshots/windows/theme_light_stress.png)
![Windows stress running](screenshots/windows/14_stress_running.png)
![Windows stress finished](screenshots/windows/15_stress_result.png)

Android stress page (Redmi K20 Pro, 1 GB / 60 s / 8 threads):

<img src="screenshots/android/s01_stress_page.png" width="260" alt="Android stress page" /> <img src="screenshots/android/s04_stress_live.png" width="260" alt="Android stress running" /> <img src="screenshots/android/s05_stress_done.png" width="260" alt="Android stress finished" />

## How the measurement works (same on both)

1. Probe the test URL with HEAD/GET to read the file size and `Accept-Ranges`, confirming 206 support.
2. Split the file into byte ranges by thread count; each request carries `Range: bytes=start-end`. The segment queue is **work-stealing**: whichever thread finishes first takes the next segment, so one slow connection cannot stall the run.
3. Each segment starts at a **random offset** to bypass CDN caching, which would otherwise inflate the result.
4. Speed = bytes actually accumulated / elapsed time. Paused time is excluded from the divisor; only 2xx-confirmed bytes count for uploads.
5. Uploads use a **fixed-length body** (256 KB–8 MB, adaptive) rather than chunked encoding, because some endpoints drop long chunked connections outright.
6. Latency: 10 independent TCP handshakes — mean for ping, mean of adjacent deltas for jitter, failure ratio for loss.

Unit conversion:

- `Mbps = bytes/s × 8 / 1e6`
- `MB/s = bytes/s / 1048576`
- `KB/s = bytes/s / 1024`

Default download source `https://url.163.com/MN2` (302 to a 13.63 GB NetEase CDN mirror, Range 206 supported); default upload endpoint `https://speed.cloudflare.com/__up`.

## Measured results

Windows (installed build, gigabit wired, 16 threads):

| Download avg/peak | Upload avg/peak | Ping | Jitter | Loss | Transferred | Duration |
| --- | --- | --- | --- | --- | --- | --- |
| 661.6 / 970.1 Mbps | 45.44 / 61.28 Mbps | 19 ms | 4.6 ms | 0% | 796.14 MB | 24.8 s |

Android (MuMu emulator, 18.2 s run): 467.7 / 601.1 Mbps down, 37.05 / 60.22 Mbps up, 25 ms ping, 14.1 ms jitter, 0% loss.

Android (Redmi K90 Pro Max, WiFi, 16 threads): 97.70 MB/s (~782 Mbps) down, 8.76 MB/s up, 55 ms ping, 0% loss.

Android (Redmi K20 Pro, Android 13, WiFi 5 GHz, 16 threads, light theme): 385.4 Mbps down (peak 416.3), 58.91 Mbps up (peak 88.47), 34 ms ping, 1.6 ms jitter, 0% loss, 18.8 s per run.

Stress test (v1.2, real traffic throughout):

| Platform / settings | Stopped by | Transferred | Avg / peak | Duration |
| --- | --- | --- | --- | --- |
| Windows download 0.5 GB / 30 s / 16 threads | byte cap | 512.01 MB | 98.08 MB/s (~785 Mbps) / 113.4 MB/s | 5.2 s |
| Windows upload 0.5 GB / 30 s / 8 threads | time cap | 184.5 MB | 6.45 MB/s (~51.6 Mbps) / — | 33.7 s |
| K20 Pro download 1 GB / 60 s / 8 threads | time cap | 588.7 MB | 82.31 / 109.0 Mbps | 61.4 s |

![Windows in progress](screenshots/windows/06_live_download.png)

![Android on a real phone](screenshots/android/p05_result.png)

## Download

Grab the built binaries from [Releases](../../releases/latest):

- `NET_SPEED_PRO_V1.0_Setup.exe` — Windows installer (~115 MB)
- `NET_SPEED_PRO.apk` — Android package (~40 MB, signed with the author's key)

## Building from source

**Windows**

```bash
cd windows
pip install -r requirements.txt
python src/main.py                      # run directly
pyinstaller NET_SPEED_PRO.spec          # build the EXE
```

**Android** (JDK 17 + Android SDK 34)

```bash
cd android
gradle :app:assembleRelease
```

Signing material is not committed. Pass it through environment variables:

```bash
export NSP_KEYSTORE=/path/to/your.jks
export NSP_STORE_PASS=******
export NSP_KEY_ALIAS=youralias
export NSP_KEY_PASS=******
```

Without them the build still succeeds and produces an unsigned APK.

## Layout

```
windows/      desktop source (core engine / six UI pages / installer wizard)
android/      Android project (core / foreground service / Compose UI)
docs/         delivery notes and per-platform install guides
screenshots/  captured from real runs on Windows and Android
CHANGELOG.md  version history
```

## Known limitations

- On Chinese OEM Android ROMs, background restrictions can kill the foreground service; allow autostart and background running for long runs.
- Defaults are 10 s per phase and a 200 MB download cap; a gigabit link finishes in about 20 s. Both are configurable (up to 2048 MB / 60 s).
- The stress test is one-directional: one run saturates either download or upload. It holds the link busy for the whole cap, and 1 GB of data means about 8 Gb of traffic — watch your mobile plan.
- Testing depends on public endpoints (NetEase CDN, Cloudflare); when they change, update the URL in settings.
- Upload throughput on emulators is noticeably lower than on real devices because of NAT networking — that is expected.

## License

MIT, see [LICENSE](LICENSE). The test endpoints are third-party public services; do not use this to load-test services you do not own.
