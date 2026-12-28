#!/usr/bin/env bash
set -euo pipefail
: "${SDK:?Set destination SDK directory}"
mkdir -p "$SDK"; cd "$SDK"
for name in platform tools; do
 if [[ "$name" == platform ]]; then url=platform-35_r02.zip; hash=0988cacad01b38a18a47bac14a0695f246bc76c1b06c0eeb8eb0dc825ab0c8e0; else url=build-tools_r35_linux.zip; hash=bd3a4966912eb8b30ed0d00b0cda6b6543b949d5ffe00bea54c04c81e1561d88; fi
 if ! echo "$hash  $name.zip" | sha256sum -c - >/dev/null 2>&1; then curl --proto '=https' -fLsS "https://dl.google.com/android/repository/$url" -o "$name.zip"; fi
 echo "$hash  $name.zip" | sha256sum -c -; unzip -oq "$name.zip"
done
chmod +x android-15/{aapt2,d8,zipalign,apksigner}

