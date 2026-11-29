"""``neuroflight-exp``: run registered experiments."""

from __future__ import annotations

import argparse
import sys
import time


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="neuroflight-exp")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("exp-a", help="tilt-response models (docs/validation.md)")
    a.add_argument("--config", default="configs/experiments/exp_a_tilt.toml")
    a.add_argument("--out", default=None, help="default: results/experiments/<experiment id>")
    a.add_argument("--workers", type=int, default=4)
    a.add_argument("--figure", default="paper/figures/exp_a_predictions.png")
    a2 = sub.add_parser("exp-a2", help="early-response calibration (exploratory)")
    a2.add_argument("--config", default="configs/experiments/exp_a2_calibration.toml")
    a2.add_argument("--out", default=None)
    a2.add_argument("--workers", type=int, default=4)
    b = sub.add_parser("exp-b", help="flight-physiology coupling validation")
    b.add_argument("--model", default="configs/models/tilt_physical_v1.json")
    b.add_argument("--out", default="results/experiments/exp_b_coupling_v1")
    b.add_argument("--figure", default="paper/figures/exp_b_coupling.png")
    c = sub.add_parser("couple", help="couple one recorded flight run to the physiology model")
    c.add_argument("run_dir")
    c.add_argument("--model", default="configs/models/tilt_physical_v1.json")
    cc = sub.add_parser("exp-c", help="Qwen agents vs fixed workflow")
    cc.add_argument("--config", default="configs/experiments/exp_c_agents.toml")
    cc.add_argument("--out", default="results/experiments/exp_c_agents_v1")
    ee = sub.add_parser("exp-e", help="live loop with FlightGear display stream (real time)")
    ee.add_argument("--out", default="results/experiments/exp_e_live_v1")
    ca = sub.add_parser("exp-c-analysis", help="secondary counts from recorded exp C runs")
    ca.add_argument("--out", default="results/experiments/exp_c_agents_v1")
    au = sub.add_parser("audit-claims", help="check every manuscript number against evidence")
    au.add_argument("--manuscript", default="paper/manuscript.md")
    au.add_argument("--allowlist", default="paper/claims_allowlist.toml")
    au.add_argument("--report", default="docs/claims_audit.md")
    args = p.parse_args(argv)

    if args.cmd == "exp-e":
        from neuroflight.flight import exp_e

        for pth in exp_e.write(exp_e.run(), args.out):
            print(f"wrote {pth}")
        return 0

    if args.cmd == "exp-c-analysis":
        from neuroflight.agents import exp_c

        print(f"wrote {exp_c.analyse(args.out)}")
        return 0

    if args.cmd == "audit-claims":
        from pathlib import Path

        from neuroflight.reporting import claims

        cs = claims.audit(Path(args.manuscript), Path(args.allowlist), Path("."))
        Path(args.report).write_text(claims.report(cs, claims.sensitivity(cs, Path("."))))
        bad = [c for c in cs if c.status == "UNSUPPORTED"]
        print(f"{len(cs)} numbers, {len(bad)} unsupported -> {args.report}")
        for c in bad:
            print(f"  line {c.line} [{c.section or 'front'}] {c.value}: {c.context}")
        return int(bool(bad))

    if args.cmd == "exp-c":
        from neuroflight.agents import exp_c

        t0 = time.time()
        res = exp_c.run(args.config, log=lambda m: print(f"[{time.time() - t0:7.1f}s] {m}", flush=True))
        for path in exp_c.write(res, args.out):
            print(f"wrote {path}")
        return 0

    if args.cmd == "couple":
        from neuroflight.coupling import flight_physiology as fp

        out, summary = fp.couple_run(args.run_dir, args.model)
        print(f"wrote {out}/coupled.csv; in-domain {summary['in_domain_fraction']:.1%}")
        return 0

    if args.cmd == "exp-b":
        from neuroflight.coupling import exp_b

        res = exp_b.run(args.model)
        for path in exp_b.write(res, args.out, args.figure):
            print(f"wrote {path}")
        return 0 if all(r["passed"] for r in res["rows"]) else 2

    if args.cmd == "exp-a2":
        from neuroflight.ml import calibration

        t0 = time.time()
        res = calibration.run(args.config, workers=args.workers,
                              log=lambda m: print(f"[{time.time() - t0:7.1f}s] {m}", flush=True))
        out = args.out or f"results/experiments/{res['config']['experiment']['id']}"
        for path in calibration.write(res, out):
            print(f"wrote {path}")
        return 0

    from neuroflight.ml import evaluation
    from neuroflight.reporting import exp_a

    t0 = time.time()
    res = evaluation.run(args.config, workers=args.workers,
                         log=lambda m: print(f"[{time.time() - t0:7.1f}s] {m}", flush=True))
    out = args.out or f"results/experiments/{res['config']['experiment']['id']}"
    for path in evaluation.write(res, out):
        print(f"wrote {path}")
    print(f"wrote {exp_a.write_report(out, res['cfg'].targets)}")
    print(f"wrote {exp_a.plot_predictions(out, res['data'], res['cfg'].targets, args.figure)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
