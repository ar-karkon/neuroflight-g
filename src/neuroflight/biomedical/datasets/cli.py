"""``neuroflight-data``: fetch, verify and QC registered public datasets."""

from __future__ import annotations

import argparse
import sys

from neuroflight.biomedical.datasets import orthostat, vasoreg

DATASETS = {"orthostat": orthostat, "vasoreg": vasoreg}


def _progress(i: int, n: int, msg: str) -> None:
    print(f"[{i}/{n}] {msg}", flush=True)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="neuroflight-data")
    sub = p.add_subparsers(dest="cmd", required=True)

    for name, help_ in (("download", "download a dataset"), ("verify", "check SHA-256")):
        sp = sub.add_parser(name, help=help_)
        sp.add_argument("dataset", nargs="?", default="orthostat", choices=sorted(DATASETS))
        sp.add_argument("--dir", default=None, help="dataset directory (default: data/raw/...)")
        sp.add_argument(
            "--subset",
            action="append",
            choices=sorted(vasoreg.SUBSETS),
            help="vasoreg only; repeatable (default: description + tilt_day2)",
        )
        if name == "download":
            sp.add_argument("--accept-license", action="store_true",
                            help="confirm you have read and accept the dataset licence")

    q = sub.add_parser("qc", help="rule-based QC report")
    q.add_argument("dataset", nargs="?", default="orthostat", choices=sorted(DATASETS))
    q.add_argument("--dir", default=None)
    q.add_argument("--out", default="results/qc")
    c = sub.add_parser("corrections", help="recompute evidence for the vasoreg corrections")
    c.add_argument("dataset", nargs="?", default="vasoreg", choices=["vasoreg"])
    c.add_argument("--out", default="results/qc")
    f = sub.add_parser("features", help="beat-to-beat tilt features")
    f.add_argument("dataset", nargs="?", default="vasoreg", choices=["vasoreg"])
    f.add_argument("--qc", default="results/qc/vasoreg_tilt_qc.json")
    f.add_argument("--processed", default="data/processed/vasoreg_tilt")
    f.add_argument("--out", default="results/features")
    f.add_argument("--figure", default="paper/figures/vasoreg_tilt_time_course.png",
                   help="figure path; requires matplotlib (pip install -e '.[plot]')")
    f.add_argument("--no-figure", action="store_true")
    args = p.parse_args(argv)

    if args.cmd == "corrections":
        from neuroflight.biomedical import corrections

        for pth in corrections.write(corrections.survey(), args.out):
            print(f"wrote {pth}")
        return 0

    if args.cmd == "features":
        from neuroflight.biomedical import features_vasoreg as feat

        summary = feat.run(args.qc, args.processed)
        paths = feat.write_results(summary, args.out)
        print(f"subjects: {len(summary)}, included: {int(summary.included.sum())}")
        for pth in paths:
            print(f"wrote {pth}")
        if not args.no_figure:
            print(f"wrote {feat.plot_time_course(args.processed, summary, args.figure)}")
        return 0

    if args.cmd == "qc":
        if args.dataset == "vasoreg":
            from neuroflight.biomedical import qc_vasoreg as rep
        else:
            from neuroflight.biomedical import qc_report as rep
        root = args.dir or str(DATASETS[args.dataset].DEFAULT_DIR)
        results = rep.run(root)
        jpath, mpath = rep.write(results, args.out)
        primary = [r.subject for r in results if r.usable_for_primary]
        print(f"primary analysis set: {len(primary)}/{len(results)} -> {primary}")
        print(f"wrote {jpath} and {mpath}")
        return 0

    mod = DATASETS[args.dataset]
    root = args.dir or str(mod.DEFAULT_DIR)
    extra = {}
    if args.dataset == "vasoreg":
        extra["subsets"] = tuple(args.subset) if args.subset else vasoreg.DEFAULT_SUBSETS
    elif args.subset:
        p.error("--subset applies only to vasoreg")

    if args.cmd == "download":
        if args.dataset == "vasoreg":
            extra["progress"] = _progress
        try:
            out = mod.download(root, accept_license=args.accept_license, **extra)
        except PermissionError as e:
            print(e, file=sys.stderr)
            return 1
        print(f"downloaded and verified into {out}")
        return 0

    result = mod.verify(root, **extra)
    expected = set(orthostat.SHA256) if args.dataset == "orthostat" else set(result)
    missing = sorted(n for n in expected if result.get(n) is None)
    bad = sorted(n for n, ok in result.items() if ok is False)
    good = sum(1 for ok in result.values() if ok)
    print(f"ok: {good}  bad: {len(bad)}  missing: {len(missing)}")
    for n in bad:
        print(f"  BAD     {n}")
    for n in missing:
        print(f"  MISSING {n}")
    return 0 if not bad and not missing else 1


if __name__ == "__main__":
    sys.exit(main())
