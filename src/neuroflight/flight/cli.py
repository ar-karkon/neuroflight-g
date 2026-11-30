"""Command-line entry point: ``neuroflight-fly``."""

from __future__ import annotations

import argparse
import json
import sys

from neuroflight.flight.scenarios import load_catalog


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="neuroflight-fly",
        description="Run an approved civil scenario in JSBSim and record telemetry.",
    )
    parser.add_argument("scenario", nargs="?", help="approved scenario id")
    parser.add_argument("--live", action="store_true",
                        help="run in real time, stream to FlightGear, compute physiology online")
    parser.add_argument("--fg-host", default="127.0.0.1", help="FlightGear host (live mode)")
    parser.add_argument("--fg-port", type=int, default=5500, help="FlightGear UDP port")
    parser.add_argument("--no-fg", action="store_true", help="live mode without display stream")
    parser.add_argument("--list", action="store_true", help="list approved scenarios")
    parser.add_argument("--out", default="results/runs", help="output directory")
    parser.add_argument("--rate", type=float, default=60.0, help="sample rate in Hz")
    parser.add_argument("--seed", type=int, default=1, help="random seed (turbulence)")
    args = parser.parse_args(argv)

    if args.list or not args.scenario:
        for sc in load_catalog().values():
            print(f"{sc.id:28s} {sc.duration_s:6.0f} s  {sc.description}")
        return 0

    if args.live:
        from neuroflight.flight.live import fgfs_command, run_live

        if not args.no_fg:
            print("Start FlightGear first, for example:\n  " + fgfs_command(args.fg_port, 60))
        res, summ = run_live(args.scenario, args.out, fg_host=None if args.no_fg else args.fg_host,
                             fg_port=args.fg_port, seed=args.seed)
        p = summ["pacing"]
        print(f"dir: {res.run_dir}  median lag {p['median_lag_s'] * 1e3:.2f} ms, "
              f"p99 {p['p99_lag_s'] * 1e3:.2f} ms")
        return 0

    from neuroflight.flight.runner import run_scenario  # imports JSBSim lazily

    res = run_scenario(args.scenario, args.out, sample_rate_hz=args.rate, seed=args.seed)
    q = res.metadata.quality
    print(f"run_id:   {res.metadata.run_id}")
    print(f"dir:      {res.run_dir}")
    print(f"samples:  {res.metadata.n_samples} @ {res.metadata.sample_rate_hz} Hz")
    print(f"valid:    {q['valid']}" + (f"  ({'; '.join(q['reasons'])})" if q["reasons"] else ""))
    print("envelope: " + json.dumps(
        {k: [round(v["min"], 4), round(v["max"], 4)] for k, v in q["envelope"].items()}
    ))
    return 0 if q["valid"] else 2


if __name__ == "__main__":
    sys.exit(main())
