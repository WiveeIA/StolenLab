#!/usr/bin/env bash
# SDK uses the layout produced by tools/sdk.sh. Production material never enters git.
set -euo pipefail
mode=${1:-trial}; [[ "$mode" == trial || "$mode" == reference || "$mode" == release ]] || exit 2
: "${SDK:?Set SDK to the verified SDK layout}" "${KEYSTORE:?Set keystore path outside repository}" "${PASSFILE:?Set protected password-file path}"
ROOT=$(cd "$(dirname "$0")/.." && pwd)
A="$SDK/android-35/android.jar"; B="$SDK/android-15"; OUT=$(mktemp -d)
trap 'rm -rf "$OUT"' EXIT
mkdir -p "$OUT/classes" "$OUT/dex" "$OUT/assets" "$ROOT/dist"
manifest="$ROOT/AndroidManifest.xml"; apk="$ROOT/dist/StolenLab.apk"
if [[ $mode == reference ]]; then apk="$ROOT/dist/StolenLab-Reference-NOT-FOR-INSTALL.apk"; fi
if [[ $mode == trial ]]; then
 sed 's/ia.wivee.stolenlab.app"/ia.wivee.stolenlab.trial"/g' "$manifest" > "$OUT/AndroidManifest.xml"
 if [[ "${TRIAL_BASELINE:-0}" == 1 ]]; then
   sed -i -e 's/android:versionCode="[0-9]*"/android:versionCode="9999"/' -e 's/android:versionName="[^"]*"/android:versionName="0.9.9-smokefixture"/' "$OUT/AndroidManifest.xml"
 fi
 manifest="$OUT/AndroidManifest.xml"; apk="$ROOT/dist/StolenLab-Trial.apk"
fi
for x in index.html style.css app.js model.js logo.svg site.webmanifest sw.js; do cp "$ROOT/web/$x" "$OUT/assets/$x"; done
java -m jdk.compiler/com.sun.tools.javac.Main -source 8 -target 8 -classpath "$A:$B/core-lambda-stubs.jar" -d "$OUT/classes" "$ROOT"/src/*.java
"$B/aapt2" compile --dir "$ROOT/res" -o "$OUT/res.zip"
"$B/aapt2" link -I "$A" --manifest "$manifest" -A "$OUT/assets" -o "$OUT/base.apk" "$OUT/res.zip"
mapfile -t CLASSES < <(find "$OUT/classes" -name '*.class' -print | sort)
"$B/d8" --lib "$A" --min-api 26 --output "$OUT/dex" "${CLASSES[@]}"
(cd "$OUT/dex" && zip -q "$OUT/base.apk" classes*.dex)
"$B/zipalign" -f 4 "$OUT/base.apk" "$OUT/aligned.apk"
"$B/apksigner" sign --v1-signing-enabled false --v2-signing-enabled true --v3-signing-enabled true --v4-signing-enabled false --ks "$KEYSTORE" --ks-pass "file:$PASSFILE" --out "$OUT/signed.apk" "$OUT/aligned.apk"
"$B/apksigner" verify --verbose --print-certs "$OUT/signed.apk" > "$OUT/cert"
cat "$OUT/cert"
if [[ "$mode" == release ]]; then
 CERT_SHA256=7221d37c430f6dcfd16c1b5709dd8ebd7bf2bddc38ffbb28a3a4ba5200efa704
 actual=$(sed -n 's/^Signer #1 certificate SHA-256 digest: //p' "$OUT/cert")
 [[ "$actual" == "$CERT_SHA256" ]] || { echo "unexpected release certificate" >&2; exit 1; }
fi
"$B/zipalign" -c 4 "$OUT/signed.apk"
"$B/aapt2" dump badging "$OUT/signed.apk" > "$OUT/badging"
if grep -q '^uses-permission:' "$OUT/badging"; then echo 'unexpected permission' >&2; exit 1; fi
grep -E '^(package:|application-label:|launchable-activity:)' "$OUT/badging"
cp "$OUT/signed.apk" "$apk"; (cd "$ROOT/dist" && sha256sum "$(basename "$apk")" > "$(basename "$apk").sha256")

