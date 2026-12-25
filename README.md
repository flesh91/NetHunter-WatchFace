# NetHunter WatchFace

**English** | [Українська](README.ua.md)

A Kali NetHunter watch face for round Wear OS watches. It is made with Watch Face Format v1
(resources only, no code) and was built for and tested on the Mobvoi **TicWatch Pro 5** (466×466).

![Watch face and its always-on mode](docs/screenshots/hero.png)

## Features

- An ASCII Kali dragon, generated from a frame of the NetHunter boot animation.
- A 5×7 dot-matrix clock with dim "unlit" pixels, like an LCD.
- The date and a Kali prompt block: heart rate, steps, weather and battery
  (from the system data providers; on TicWatch the heart rate is Mobvoi Health's last reading, about one
  every 10 minutes).
- A ring of minute ticks and short edge hands (can be turned off).
- Always-on mode: a large centred clock and date only, so the screen stays dark.
- Settings (long-press the watch face, then the settings button):
  - **Colour theme**: Kali, Matrix, Amber, Dracula, Cyber, Mono.
  - **Hands**: on or off.
  - **Dragon**: Standard, Brighter or Bright bold. The last two are easier to see in daylight.

![Colour themes](docs/screenshots/themes.png)

![Dragon styles: Standard, Brighter, Bright bold](docs/screenshots/dragon.png)

The watch face images are renders from the generator, which draws the same layout as the watch
(sample data instead of real readings). The always-on screenshot is from the watch.

## Install

1. Download `NetHunter-WatchFace-*.apk` from [Releases](../../releases).
2. Install it over adb: `adb install NetHunter-WatchFace-1.1.apk`.
3. On the watch: long-press the current watch face, scroll to **NetHunter Term** and select it.

Requires Wear OS 4 or newer (Watch Face Format v1).

## Build

Needs Python 3 with Pillow and fontTools, and the Android SDK (build-tools and a platform 33+).

```bash
pip install pillow fonttools
./build.sh            # -> dist/nethunter-watchface.apk
```

`build.sh` generates the fonts, `watchface.xml` and the previews (`tools/`), then packages and signs
the APK with `aapt2`, `zipalign` and `apksigner`. It signs with `~/.android/debug.keystore` unless
`KEYSTORE` and `KEYSTORE_PASS` are set. The SDK is taken from `ANDROID_HOME`.

The layout, themes and dragon styles live in `tools/gen_watchface.py`.

## Related

- [ticwatch-pro5-nethunter](https://github.com/flesh91/ticwatch-pro5-nethunter): Kali NetHunter on the
  TicWatch Pro 5 (Wi-Fi monitor mode and injection, Bluetooth, the Kali chroot).
- [NetHunter-Terminal-Wear](https://github.com/flesh91/NetHunter-Terminal-Wear): the NetHunter terminal
  adapted for the round screen.
- [NetHunter-App-Wear](https://github.com/flesh91/NetHunter-App-Wear): the NetHunter app adapted for the
  round screen.

## License

MIT, see [LICENSE](LICENSE). Fira Code is under the SIL Open Font License 1.1
([fonts-src/OFL.txt](fonts-src/OFL.txt)). Kali Linux, Kali NetHunter and the Kali dragon are
trademarks of OffSec; this is an unofficial community project.
