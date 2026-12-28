#!/usr/bin/env bash
set -euo pipefail
umask 077; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
python3 -c 'import secrets; print(secrets.token_hex(32))' > "$T/ephemeral.pass"
keytool -genkeypair -storetype PKCS12 -keystore "$T/ephemeral.p12" -storepass:file "$T/ephemeral.pass" -alias ci -keyalg RSA -keysize 2048 -validity 365 -dname 'CN=Trial'
mode=${1:-trial}; [[ "$mode" == trial || "$mode" == reference ]] || exit 2
KEYSTORE="$T/ephemeral.p12" PASSFILE="$T/ephemeral.pass" bash tools/build.sh "$mode"

