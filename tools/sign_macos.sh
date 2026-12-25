#!/usr/bin/env bash
# Signs the Mac app with a Developer ID certificate, has Apple check it (notarise) and puts Apple's answer into it, so that it opens like any other app.
# The file is the one build.yml packs, the app with recomplauncher.json and the licence beside it, and is replaced by the signed one:
#
#   SIGN_IDENTITY=... NOTARY_KEY_FILE=... NOTARY_KEY_ID=... NOTARY_ISSUER_ID=... tools/sign_macos.sh SeaLegends-v...-macOS-universal.zip
#
# SIGN_IDENTITY       the Developer ID Application certificate in the keychain: its SHA-1 or its full name
# NOTARY_KEY_FILE     a key of the App Store Connect API (.p8), with its NOTARY_KEY_ID, and NOTARY_ISSUER_ID for the key of a team (that of a person has
#                     none). Without it the app is signed but not notarised, and macOS still warns.
#
# Needs a Mac. build.yml does it for a release; DEVELOPMENT.md, "Versions and updates". After tools/sign-macos.sh of Open Fire.
set -euo pipefail

[ $# -eq 1 ] && [ -f "$1" ] || { echo "usage: tools/sign_macos.sh <SeaLegends-v...-macOS-universal.zip>" >&2; exit 2; }
: "${SIGN_IDENTITY:?SIGN_IDENTITY names the Developer ID Application certificate}"
zip="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

ditto -x -k "$zip" "$work/stage"
app="$work/stage/Sea Legends.app"
[ -d "$app" ] || { echo "$zip has no Sea Legends.app" >&2; exit 1; }

# First the library, then the app around it, with the hardened runtime and Apple's time stamp, which notarising asks for. No entitlements: Godot's own
# signature allows libraries of others, but these two are signed by the same team.
for code in "$app"/Contents/Frameworks/*; do
  codesign --force --timestamp --options runtime --sign "$SIGN_IDENTITY" "$code"
done
codesign --force --timestamp --options runtime --sign "$SIGN_IDENTITY" "$app"
codesign --verify --strict --deep --verbose=2 "$app"

# It must still start and load the library. There is no game in the empty folder, and the app has to say so.
mkdir "$work/data" "$work/none"
RECOMPLAUNCHER_DATA="$work/data" "$app/Contents/MacOS/Sea Legends" --headless -- --prepare --game="$work/none" > "$work/start.log" 2>&1 || true
if ! grep -q "^wrong-input game" "$work/start.log" || grep -qi "dynamic library\|gdextension\|SCRIPT ERROR" "$work/start.log"; then
  cat "$work/start.log"
  echo "The signed app does not start as it should" >&2
  exit 1
fi

if [ -z "${NOTARY_KEY_FILE:-}" ]; then
  echo "Signed, not notarised: NOTARY_KEY_FILE is not set" >&2
else
  : "${NOTARY_KEY_ID:?NOTARY_KEY_ID goes with NOTARY_KEY_FILE}"
  key=(--key "$NOTARY_KEY_FILE" --key-id "$NOTARY_KEY_ID")
  [ -z "${NOTARY_ISSUER_ID:-}" ] || key+=(--issuer "$NOTARY_ISSUER_ID")
  ditto -c -k --keepParent "$app" "$work/notarise.zip"
  xcrun notarytool submit "$work/notarise.zip" "${key[@]}" --wait --timeout 30m --output-format json > "$work/notary.json" || true
  cat "$work/notary.json"; echo
  result=$(plutil -extract status raw "$work/notary.json" 2>/dev/null || echo "no answer")
  if [ "$result" != Accepted ]; then
    id=$(plutil -extract id raw "$work/notary.json" 2>/dev/null || true)
    [ -z "$id" ] || xcrun notarytool log "$id" "${key[@]}" || true
    echo "Notarising: $result" >&2
    exit 1
  fi
  xcrun stapler staple "$app"
  xcrun stapler validate "$app"
  spctl --assess --type execute --verbose=2 "$app"
fi

rm "$zip"
(cd "$work/stage" && ditto -c -k --norsrc --noextattr --noacl . "$zip")
echo "Signed: $zip"
