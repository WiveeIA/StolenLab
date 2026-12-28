#!/usr/bin/env bash
# Free standard public GitHub-hosted Linux runner only. No user device is accessed.
set -euo pipefail
: "${ANDROID_HOME:?}" "${SDK:?}" "${RUNNER_TEMP:?}"
export JAVA_HOME="$JAVA_HOME_21_X64"
export PATH="$JAVA_HOME/bin:$PATH"
export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$ANDROID_HOME/cmdline-tools/latest/bin:$PATH"
test -c /dev/kvm
# Limit device access to this runner’s user instead of chmod 666.
sudo chgrp "$(id -gn)" /dev/kvm
sudo chmod g+rw /dev/kvm
sudo apt-get update -qq
sudo apt-get install -y --no-install-recommends libpulse0
sdkmanager --install 'emulator' 'platform-tools' 'system-images;android-35;google_apis;x86_64'
# Give both current SDK tools and legacy AVD lookup the same isolated home.
# ANDROID_SDK_HOME is the legacy PARENT of .android, not ANDROID_HOME (SDK).
export ANDROID_SDK_HOME="$RUNNER_TEMP/fieldkit-home"
export ANDROID_USER_HOME="$ANDROID_SDK_HOME/.android"
export ANDROID_EMULATOR_HOME="$ANDROID_USER_HOME"
export ANDROID_AVD_HOME="$ANDROID_USER_HOME/avd"
mkdir -p "$ANDROID_AVD_HOME"
printf 'no\n' | avdmanager create avd --force --name fieldkit --package 'system-images;android-35;google_apis;x86_64' --device pixel_5 --path "$ANDROID_AVD_HOME/fieldkit.avd"
# Fail before launching QEMU if the AVD registration is missing or disagrees.
if [[ ! -s "$ANDROID_AVD_HOME/fieldkit.ini" || ! -s "$ANDROID_AVD_HOME/fieldkit.avd/config.ini" ]] || ! grep -Fx "path=$ANDROID_AVD_HOME/fieldkit.avd" "$ANDROID_AVD_HOME/fieldkit.ini"; then
  echo "AVD registration missing or inconsistent in configured home" >&2
  ls -la "$ANDROID_AVD_HOME" >&2
  avdmanager list avd >&2 || true
  exit 1
fi
emulator -list-avds | grep -Fx fieldkit
# Current official docs recommend the software GPU selector; the old
# swiftshader_indirect backend is deprecated from emulator 36.4.9.
# WebView does not need Vulkan. Use explicit serial and bounded boot phases.
emulator -version
emulator -accel-check
export ANDROID_SERIAL=emulator-5554
LOG="$RUNNER_TEMP/fieldkit-emulator.log"
emu=; T=
cleanup(){
 local rc=$?
 trap - EXIT
 if ((rc!=0)); then
   echo "Device smoke failed (exit $rc)" >&2
   timeout 5 adb devices -l >&2 || true
   if [[ -f "$LOG" ]]; then tail -n 100 "$LOG" >&2; fi
 fi
 if [[ -n "$emu" ]]; then kill "$emu" 2>/dev/null || true; fi
 if [[ -n "$T" ]]; then rm -rf "$T"; fi
 exit "$rc"
}
trap cleanup EXIT
adb start-server
emulator -avd fieldkit -port 5554 -no-window -no-audio -no-snapshot -no-boot-anim \
  -gpu software -feature -Vulkan -accel on -cores 2 -memory 2048 > "$LOG" 2>&1 &
emu=$!
alive(){
 if ! kill -0 "$emu" 2>/dev/null; then
   local rc=0; wait "$emu" || rc=$?
   echo "Emulator exited before readiness (exit $rc)" >&2
   return 1
 fi
}
wait_for_phase(){
 local phase=$1 deadline=$((SECONDS+$2)) value=
 echo "Waiting for emulator $phase (up to $2 s)"
 while ((SECONDS < deadline)); do
   alive || return 1
   if [[ "$phase" == connection ]]; then
     value=$(timeout 5 adb get-state 2>/dev/null || true)
     if [[ "$value" == device ]]; then alive; return; fi
   else
     value=$(timeout 5 adb shell getprop sys.boot_completed 2>/dev/null || true)
     if [[ "${value//$'\r'/}" == 1 ]]; then alive; return; fi
   fi
   sleep 2
 done
 echo "Timed out waiting for $phase" >&2
 return 124
}
wait_for_phase connection 180
wait_for_phase boot 300
# Confirm actual connected target before tests.
adb shell getprop ro.build.version.sdk | tr -d '\r' | grep -qx 35
adb shell input keyevent 82
bash tools/sdk.sh
umask 077; T=$(mktemp -d)
python3 -c 'import secrets; print(secrets.token_hex(32))' > "$T/ephemeral.pass"
keytool -genkeypair -storetype PKCS12 -keystore "$T/ephemeral.p12" -storepass:file "$T/ephemeral.pass" -alias ci -keyalg RSA -keysize 2048 -validity 365 -dname 'CN=Trial'
export KEYSTORE="$T/ephemeral.p12" PASSFILE="$T/ephemeral.pass"
TRIAL_BASELINE=1 bash tools/build.sh trial
mv dist/StolenLab-Trial.apk dist/StolenLab-Baseline.apk
bash tools/build.sh trial
python3 tests/device.py "$RUNNER_TEMP/device-report"

