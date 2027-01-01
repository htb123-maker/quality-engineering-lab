#!/usr/bin/env bash
set -euo pipefail

SERIAL="${1:-emulator-5554}"
APK_PATH="${2:?Tasks.org APK path is required}"

adb wait-for-device
for attempt in $(seq 1 120); do
  booted="$(adb -s "$SERIAL" shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')"
  if [ "$booted" = "1" ]; then
    break
  fi
  if [ "$attempt" -eq 120 ]; then
    echo "Android emulator did not finish booting within 240 seconds" >&2
    exit 1
  fi
  sleep 2
done

adb -s "$SERIAL" shell svc power stayon true
adb -s "$SERIAL" shell input keyevent KEYCODE_WAKEUP
adb -s "$SERIAL" shell wm dismiss-keyguard
adb -s "$SERIAL" shell settings put global window_animation_scale 0
adb -s "$SERIAL" shell settings put global transition_animation_scale 0
adb -s "$SERIAL" shell settings put global animator_duration_scale 0

mkdir -p artifacts/community-app artifacts/allure-community-app
nohup appium \
  --address 127.0.0.1 \
  --port 4723 \
  --allow-insecure uiautomator2:chromedriver_autodownload \
  > artifacts/community-app/appium.log 2>&1 &
appium_pid="$!"

cleanup() {
  kill "$appium_pid" 2>/dev/null || true
}
trap cleanup EXIT

for attempt in $(seq 1 60); do
  if curl --fail --silent http://127.0.0.1:4723/status >/dev/null; then
    break
  fi
  if [ "$attempt" -eq 60 ]; then
    cat artifacts/community-app/appium.log
    exit 1
  fi
  sleep 2
done

QA_REQUIRE_COMMUNITY_APP=1 \
QA_ANDROID_UDID="$SERIAL" \
QA_ANDROID_DEVICE_NAME=Pixel_6_API_35 \
QA_COMMUNITY_APP_APK="$APK_PATH" \
uv run --no-sync pytest tests/community_app -q \
  --alluredir=artifacts/allure-community-app \
  --junitxml=artifacts/community-app/junit.xml
