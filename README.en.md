# 🍄 Stolen Lab · Field Kit

**Unofficial fan-made companion for Probably Stolen.** Not affiliated with Questing Goose Studio. [Русский](README.md)

[Open web app](https://wiveeia.github.io/StolenLab/) · [Download APK](https://github.com/WiveeIA/StolenLab/releases/latest/download/StolenLab.apk) · [Feedback](https://github.com/WiveeIA/StolenLab/issues)

Track your in-game inventory, current batch, manual milestones and history. Supports Russian and English, local storage, backups and reduced motion. Item names are sourced; no guessed yields or operational chemistry, and no integration with the game itself.

## Installation
Download the signed `StolenLab.apk` from Releases and compare its SHA-256 with the provided checksum. Open the APK and grant install permission only to a trusted source; keep Android's security checks enabled. Android 8.0+ (API 26). V1 has a permanent new package (`ia.wivee.stolenlab.app`) and installs separately from earlier experiments. Legacy data migration is not guaranteed.

The web edition needs an initial successful online load before offline caching. It needs no account. Data is stored locally, not synchronized; export a backup before uninstalling or clearing browser data.

## Build
Java 21 (or JDK 17+), Node.js and Android SDK 35. Run `node tests/model.cjs` and `SDK=/path/to/sdk bash tools/sdk.sh`. `tools/build.sh trial` creates a separately identified trial; production `tools/build.sh release` needs protected `SDK`, `KEYSTORE` and `PASSFILE` and verifies the permanent certificate. Never commit signing secrets.

[Changelog](CHANGELOG.md) · [Privacy](PRIVACY.md) · [Sources](SOURCES.md)

Game title is used only to identify compatibility. Original app artwork; no game assets are bundled. Free to download and use; game rights belong to their owners.

### Future releases
Build offline with the permanent signing key. Stage `StolenLab.apk` in a GitHub **draft** release for the intended `vX.Y.Z` tag/commit and manifest version. The tag workflow verifies the exact independent rebuild, SHA-256 and permanent certificate before publishing the draft; trial/reference builds are not install releases. Pages uses GitHub Actions to deploy `web/`. The permanent signing key remains outside GitHub; signing is an offline step before release automation.

### Screenshots
[Inventory](https://github.com/WiveeIA/StolenLab/releases/download/v1.0.0/01-inventory-ru.png) · [Progress](https://github.com/WiveeIA/StolenLab/releases/download/v1.0.0/02-progress-ru.png) · [History](https://github.com/WiveeIA/StolenLab/releases/download/v1.0.0/03-history-ru.png) · [Atlas](https://github.com/WiveeIA/StolenLab/releases/download/v1.0.0/04-atlas-en.png). Real mobile Chromium rendering with demo data, not physical Android screenshots.
