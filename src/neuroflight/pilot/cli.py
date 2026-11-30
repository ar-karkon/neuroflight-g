"""``neuroflight-pilot``: virtual F-16 pilot, G-LOC exposure index and auto-recovery."""

from __future__ import annotations

import argparse
import json

from neuroflight.pilot.gloc import VirtualPilot
from neuroflight.pilot.sim import SCENARIOS, fgfs_command, run


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="neuroflight-pilot", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="run scenarios offline (with and without protection)")
    r.add_argument("--scenario", choices=[*SCENARIOS, "all"], default="all")
    r.add_argument("--out", default="results/pilot/virtual_pilot_v1")
    r.add_argument("--z", type=float, default=0.0, help="pilot tolerance in SD from the mean")
    s = sub.add_parser("serve", help="live dashboard")
    s.add_argument("--host", default="127.0.0.1")
    s.add_argument("--port", type=int, default=8765)
    s.add_argument("--z", type=float, default=0.0)
    s.add_argument("--fg-port", type=int, default=None,
                   help="also stream every flight to FlightGear on this UDP port")
    s.add_argument("--fg-host", default="127.0.0.1")
    e = sub.add_parser("exp-f", help="experiment F: verification, design, Monte Carlo")
    e.add_argument("--out", default="results/experiments/exp_f_recovery_v1")
    e.add_argument("--n", type=int, default=None)
    e.add_argument("--workers", type=int, default=4)
    f = sub.add_parser("fg-command", help="print the FlightGear command for the F-16 display")
    f.add_argument("--port", type=int, default=5500)
    a = ap.parse_args(argv)
    if a.cmd == "exp-f":
        from neuroflight.pilot import design, envelope, verify
        v = verify.run_all()
        ident = design.identify()
        d = design.design(ident)
        d["identification"] = ident
        gains = {"kc": d["nz_pi"]["kc"], "ti": d["nz_pi"]["ti"], "kphi": d["roll_p"]["kphi"]}
        cases, rows = envelope.run(gains, a.n or envelope.N_CASES, a.workers)
        summ = envelope.analyse(cases, rows)
        for p in envelope.write(cases, rows, summ, d, v, a.out):
            print("wrote", p)
        print(json.dumps({k: summ[k] for k in summ if k != "strategies"}, indent=1))
        return 0
    if a.cmd == "fg-command":
        print(fgfs_command(a.port))
        return 0
    pilot = VirtualPilot(z=a.z)
    if a.cmd == "run":
        rows = []
        for sc in (SCENARIOS if a.scenario == "all" else [a.scenario]):
            for protect in (False, True):
                rows.append(run(sc, a.out, protect, pilot))
                print(json.dumps({k: rows[-1][k] for k in (
                    "scenario", "protection", "max_gz", "max_index", "t_takeover_s",
                    "t_gloc_s", "min_alt_ft", "ground_impact")}))
        from neuroflight.pilot.report import write
        print("wrote", write(rows, a.out))
        return 0
    from neuroflight.pilot.dashboard import Handler, serve
    Handler.pilot = pilot
    Handler.fg = (a.fg_host, a.fg_port) if a.fg_port else None
    if Handler.fg:
        print(f"streaming flights to FlightGear at {a.fg_host}:{a.fg_port}")
    srv = serve(a.host, a.port)
    print(f"dashboard: http://{a.host}:{a.port}/  (Ctrl+C to stop)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
