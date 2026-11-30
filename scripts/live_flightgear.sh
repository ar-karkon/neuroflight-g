#!/usr/bin/env bash
# Start FlightGear as a display and run an approved scenario live.
#   scripts/live_flightgear.sh [scenario] [port]
set -euo pipefail
cd "$(dirname "$0")/.."
SCENARIO="${1:-elevator_doublet}"
PORT="${2:-5500}"
if ! command -v fgfs >/dev/null; then
  echo "fgfs not found. Install FlightGear (sudo apt install flightgear) or run:" >&2
  echo "  neuroflight-fly $SCENARIO --live --no-fg" >&2
  exit 1
fi
LOG="${TMPDIR:-/tmp}/neuroflight-fgfs.log"
# light settings for modest hardware; FlightGear's own log goes to a file so the prompt stays visible
fgfs --fdm=null --native-fdm=socket,in,60,,"$PORT",udp --aircraft=c172p \
     --disable-ai-traffic --disable-real-weather-fetch --disable-terrasync --disable-splash-screen --disable-clouds --fog-fastest --geometry=1024x768 >"$LOG" 2>&1 &
FG_PID=$!
trap 'kill $FG_PID 2>/dev/null || true' EXIT
echo "FlightGear is starting (log: $LOG)."
read -r -p "Press Enter when the aircraft is visible in FlightGear... "
.venv/bin/neuroflight-fly "$SCENARIO" --live --fg-port "$PORT"
