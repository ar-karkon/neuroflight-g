"""``neuroflight-data``: fetch and verify registered public datasets."""

from __future__ import annotations

import argparse
import sys

from neuroflight.biomedical.datasets import orthostat


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="neuroflight-data")
    sub = p.add_subparsers(dest="cmd", required=True)

    d = sub.add_parser("download", help="download the orthostatic dataset (v1.0)")
    d.add_argument("--dir", default=str(orthostat.DEFAULT_DIR))
    d.add_argument(
        "--accept-license",
        action="store_true",
        help=f"confirm you have read and accept: {orthostat.LICENSE_NAME}",
    )
    v = sub.add_parser("verify", help="check SHA-256 of downloaded files")
    v.add_argument("--dir", default=str(orthostat.DEFAULT_DIR))
    q = sub.add_parser("qc", help="rule-based QC report around the stand-up")
    q.add_argument("--dir", default=str(orthostat.DEFAULT_DIR))
    q.add_argument("--out", default="results/qc")
    args = p.parse_args(argv)

    if args.cmd == "qc":
        from neuroflight.biomedical import qc_report

        results = qc_report.run(args.dir)
        jpath, mpath = qc_report.write(results, args.out)
        primary = [r.subject for r in results if r.usable_for_primary]
        print(f"primary analysis set: {len(primary)}/{len(results)} -> {primary}")
        print(f"wrote {jpath} and {mpath}")
        return 0

    if args.cmd == "download":
        try:
            root = orthostat.download(args.dir, accept_license=args.accept_license)
        except PermissionError as e:
            print(e, file=sys.stderr)
            return 1
        print(f"downloaded and verified into {root}")
        return 0

    result = orthostat.verify(args.dir)
    missing = sorted(set(orthostat.SHA256) - set(result))
    bad = sorted(n for n, ok in result.items() if not ok)
    print(f"ok: {sum(result.values())}  bad: {len(bad)}  missing: {len(missing)}")
    for n in bad:
        print(f"  BAD     {n}")
    for n in missing:
        print(f"  MISSING {n}")
    return 0 if not bad and not missing else 1


if __name__ == "__main__":
    sys.exit(main())
