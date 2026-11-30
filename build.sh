#!/bin/bash
# Builds the NetHunter terminal watch face APK (Watch Face Format v1, no code):
#   1) tools/make_pixel_font.py -> res/font/nh_pixel.ttf, make_mono_font.py -> fira_code.ttf without
#      ligatures (needs fontTools)
#   2) tools/gen_watchface.py   -> watchface.xml, strings, previews (needs Pillow)
#   3) aapt2 + zipalign + apksigner -> dist/nethunter-watchface.apk
# Install: adb install -r dist/nethunter-watchface.apk, then pick "NetHunter Term" on the watch.
set -euo pipefail
cd "$(dirname "$0")"
PY="${PYTHON:-python3}"
SDK="${ANDROID_HOME:-$HOME/Library/Android/sdk}"
BT="$(ls -d "$SDK"/build-tools/* | sort -V | tail -1)"
JAR="$(ls "$SDK"/platforms/android-3[3-9]*/android.jar | sort -V | tail -1)"
KS="${KEYSTORE:-$HOME/.android/debug.keystore}"; KS_PASS="${KEYSTORE_PASS:-android}"
"$PY" tools/make_pixel_font.py watchface/res/font/nh_pixel.ttf
"$PY" tools/make_mono_font.py fonts-src/FiraCode.ttf watchface/res/font/fira_code.ttf
"$PY" tools/gen_watchface.py
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
"$BT/aapt2" compile --dir watchface/res -o "$W/res.zip"
"$BT/aapt2" link -o "$W/unsigned.apk" --manifest watchface/AndroidManifest.xml -I "$JAR" "$W/res.zip" \
  --min-sdk-version 33 --target-sdk-version 33
"$BT/zipalign" -f 4 "$W/unsigned.apk" "$W/aligned.apk"
mkdir -p dist
"$BT/apksigner" sign --v4-signing-enabled false --ks "$KS" --ks-pass "pass:$KS_PASS" --out dist/nethunter-watchface.apk "$W/aligned.apk"
echo "built: dist/nethunter-watchface.apk ($(stat -f%z dist/nethunter-watchface.apk 2>/dev/null || stat -c%s dist/nethunter-watchface.apk) bytes)"
