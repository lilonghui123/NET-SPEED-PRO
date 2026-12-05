# NET SPEED PRO

A network speed test tool for three platforms: **Windows desktop · Android app · iOS app** — one algorithm, one unit convention, one data format.

[中文](README.md) | **English**

> Every number comes from real HTTP traffic: downloads issue real ranged requests against a real file, uploads send real request bodies, latency is measured with real TCP handshakes. There is no simulated data and no fake progress bar anywhere in this project.

![Windows main window](screenshots/windows/01_speed.png)

## Platforms at a glance

| | Windows | Android | iOS |
| --- | --- | --- | --- |
| Stack | Python 3 + PySide6 | Kotlin + Jetpack Compose | Swift + SwiftUI |
| Minimum OS | Windows 10 | Android 10 (API 29) | iOS 16 |
| Deliverable | `NET_SPEED_PRO_V1.0_Setup.exe` (custom installer wizard, installs to `D:\NET SPEED PRO V1.0`) | `NET_SPEED_PRO.apk` (signed, installs directly) | Full Xcode project + unsigned-IPA build script (requires macOS to build) |
| Verified | Packaged, installed, tested on the installed build | Tested on emulator and on a real phone | Code complete, never compiled, never run on device |
| UI | Dashboard / Threads / History / Servers / Settings | Four tabs, portrait-first mobile layout | Four-tab TabView, iPhone and iPad |

## Features

- **Multi-threaded testing**: 1 / 2 / 4 / 8 / 16 / 32 / 64 threads, plus a custom thread count and automatic thread tuning.
- **Download and upload**: live download speed, live upload speed, progress, bytes transferred.
- **Network quality**: ping, jitter and packet loss from 10 TCP handshake samples.
- **History**: local SQLite (same schema on Android and iOS as on Windows), with CSV / Excel / HTML report export.
- **Live charts**: one sparkline each for download and upload, sampled every 200 ms.
- **Control**: start / pause / resume / stop, with paused time excluded from the average.
- **Multiple servers**: several built-in test endpoints with automatic selection, and a custom URL in settings.
- **Units**: Mbps / MB/s / KB/s, computed identically on all three platforms.

## How the measurement works (same on all three)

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

![Windows in progress](screenshots/windows/06_live_download.png)

![Android on a real phone](screenshots/android/p05_result.png)

## Download

Grab the built binaries from [Releases](../../releases/latest):

- `NET_SPEED_PRO_V1.0_Setup.exe` — Windows installer (~115 MB)
- `NET_SPEED_PRO.apk` — Android package (~40 MB, signed with the author's key)

There is no prebuilt iOS IPA: Apple's signing model requires your own developer signature. The repository ships the complete Xcode project plus `ios/scripts/build_unsigned_ipa.sh` and `.github/workflows/build-unsigned-ipa.yml`, which produce an unsigned IPA on any Mac or on GitHub Actions; sign it with Sideloadly or Xcode to install.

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

**iOS** (macOS + Xcode 15 or newer)

```bash
cd ios
bash scripts/build_unsigned_ipa.sh      # produces the unsigned IPA
open NET_SPEED_PRO.xcodeproj            # or open in Xcode, set your Team, run on device
```

## Layout

```
windows/      desktop source (core engine / five UI pages / installer wizard)
android/      Android project (core / foreground service / Compose UI)
ios/          Xcode project (Core / UI / scripts / .github workflow)
docs/         cross-platform delivery notes, per-platform install and signing guides
screenshots/  captured from real runs on Windows and Android
CHANGELOG.md  version history
```

## Known limitations

- The iOS target is **complete but has never been compiled or run on a device**: the author's environment has no macOS, so it could not be built or measured. The project targets iOS 16 with SwiftUI and follows Apple's rules for signing and background execution (continuous testing in background is not allowed; the test pauses automatically when the app is backgrounded).
- On Chinese OEM Android ROMs, background restrictions can kill the foreground service; allow autostart and background running for long runs.
- Defaults are 10 s per phase and a 200 MB download cap; a gigabit link finishes in about 20 s. Both are configurable (up to 2048 MB / 60 s).
- Testing depends on public endpoints (NetEase CDN, Cloudflare); when they change, update the URL in settings.
- Upload throughput on emulators is noticeably lower than on real devices because of NAT networking — that is expected.

## License

MIT, see [LICENSE](LICENSE). The test endpoints are third-party public services; do not use this to load-test services you do not own.