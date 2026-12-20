#!/usr/bin/env bash
# Launch a persistent real desktop Google Chrome / Chromium instance with CDP debugging enabled on port 9222.
# Works on macOS and Linux.
#
# Usage:
#   bash launch_chrome_cdp.sh [--port 9222] [--profile "$HOME/.prelaunch_auditor_chrome"] [--url "about:blank"]

set -euo pipefail

PORT=9222
PROFILE_DIR="$HOME/.prelaunch_auditor_chrome"
START_URL="about:blank"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --port) PORT="$2"; shift 2 ;;
    --profile) PROFILE_DIR="$2"; shift 2 ;;
    --url) START_URL="$2"; shift 2 ;;
    *) echo "Unknown argument: $1" >&2; exit 2 ;;
  esac
done

CHROME=""
if [[ "$(uname -s)" == "Darwin" ]]; then
  for cand in \
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
    "/Applications/Chromium.app/Contents/MacOS/Chromium" \
    "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser"; do
    if [[ -x "$cand" ]]; then
      CHROME="$cand"
      break
    fi
  done
else
  for cand in google-chrome google-chrome-stable chromium chromium-browser; do
    if command -v "$cand" >/dev/null 2>&1; then
      CHROME="$(command -v "$cand")"
      break
    fi
  done
fi

if [[ -z "$CHROME" ]]; then
  echo "ERROR: Google Chrome / Chromium executable not found." >&2
  exit 1
fi

mkdir -p "$PROFILE_DIR"
echo "Launching Google Chrome ($CHROME) on CDP port $PORT with profile $PROFILE_DIR ..."
exec "$CHROME" \
  --remote-debugging-port="$PORT" \
  --user-data-dir="$PROFILE_DIR" \
  --no-first-run \
  --no-default-browser-check \
  --new-window \
  "$START_URL"
