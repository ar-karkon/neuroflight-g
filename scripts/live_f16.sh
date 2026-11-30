#!/usr/bin/env bash
# FlightGear shows the F-16 flown by the virtual pilot; the dashboard starts the flights.
#   scripts/live_f16.sh [udp-port] [dashboard-port]
# FlightGear is only a display (fdm=null, FGNetFDM in). Keep its window visible on
# screen: on Wayland a hidden window gets no frames and FlightGear stalls.
set -euo pipefail
cd "$(dirname "$0")/.."
PORT="${1:-5500}"
DASH="${2:-8765}"
PY=".venv/bin/python"
[ -x "$PY" ] || PY="python3"
command -v fgfs >/dev/null || { echo "fgfs not found (sudo apt install flightgear)" >&2; exit 1; }
LOG="${TMPDIR:-/tmp}/neuroflight-fgfs-f16.log"
rm -f "$HOME/.fgfs/fgfs_lock.pid"
CMD=$(PYTHONPATH=src "$PY" -m neuroflight.pilot.cli fg-command --port "$PORT")
$CMD >"$LOG" 2>&1 &
FG_PID=$!
trap 'kill $FG_PID 2>/dev/null || true' EXIT
echo "FlightGear is starting (log: $LOG). Bring its window to the front."
echo "Dashboard: http://127.0.0.1:$DASH/  -> choose a scenario, press Start flight."
PYTHONPATH=src "$PY" -m neuroflight.pilot.cli serve --port "$DASH" --fg-port "$PORT"
