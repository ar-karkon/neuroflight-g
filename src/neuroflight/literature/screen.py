"""Screening (stage 1 automatic, stages 2-3 reviewer decisions) and reporting."""

from __future__ import annotations

import csv
from collections import Counter
from pathlib import Path


def stage1(record: dict, protocol: dict) -> tuple[bool, str]:
    """Deterministic pre-registered filter. Returns (passed, reason)."""
    title = record["title"].lower()
    for term in protocol["global_title_exclusions"]:
        if term in f" {title} ":
            return False, f"title_exclusion:{term.strip()}"
    if record["year"] is not None and record["year"] < protocol["min_year"]:
        return False, "year"
    lang = record.get("language") or ""
    if lang and lang not in protocol["languages"]:
        return False, f"language:{lang}"
    if not record["abstract"]:
        return False, "no_abstract"
    text = f"{title} {record['abstract'].lower()}"
    themes = {t["id"]: t for t in protocol["themes"]}
    passed = [tid for tid in record["themes"]
              if all(any(term in text for term in grp) for grp in themes[tid]["groups"])]
    if not passed:
        return False, "theme_terms"
    record["themes_stage1"] = passed
    return True, ""


DECISION_FIELDS = ["record_id", "stage", "decision", "reason", "theme", "note"]


def load_decisions(path: Path) -> dict[str, dict]:
    """Reviewer decisions; the last row per record wins (abstract over title)."""
    if not path.exists():
        return {}
    out: dict[str, dict] = {}
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            out.setdefault(row["record_id"], {})[row["stage"]] = row
    return out


def prisma_counts(hits_n: int, records: list[dict], s1: dict[str, tuple[bool, str]],
                  decisions: dict[str, dict]) -> dict:
    passed = [r for r in records if s1[r["record_id"]][0]]
    title_ex = [r for r in passed
                if decisions.get(r["record_id"], {}).get("title", {}).get("decision") == "exclude"]
    to_abstract = [r for r in passed if r not in title_ex]
    abs_dec = {r["record_id"]: decisions.get(r["record_id"], {}).get("abstract", {})
               for r in to_abstract}
    included = [rid for rid, d in abs_dec.items() if d.get("decision") == "include"]
    abs_ex = [rid for rid, d in abs_dec.items() if d.get("decision") == "exclude"]
    pending = [rid for rid, d in abs_dec.items() if not d]
    return {
        "hits_retrieved": hits_n,
        "duplicates_removed": hits_n - len(records),
        "records_screened_stage1": len(records),
        "excluded_stage1": dict(Counter(s1[r["record_id"]][1].split(":")[0]
                                        for r in records if not s1[r["record_id"]][0])),
        "passed_stage1": len(passed),
        "excluded_title": len(title_ex),
        "excluded_title_reasons": dict(Counter(decisions[r["record_id"]]["title"]["reason"]
                                               for r in title_ex)),
        "assessed_abstract": len(to_abstract),
        "excluded_abstract": len(abs_ex),
        "excluded_abstract_reasons": dict(Counter(abs_dec[rid]["reason"] for rid in abs_ex)),
        "included": len(included),
        "pending": len(pending),
        "included_ids": sorted(included),
    }
