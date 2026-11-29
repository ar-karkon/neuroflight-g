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


DECISION_FIELDS = ["record_id", "study_key", "stage", "decision", "reason", "theme", "note"]


class StaleDecisionsError(RuntimeError):
    """Decisions refer to studies that are not in the current record set."""


def study_key(record: dict) -> str:
    """Stable bibliographic identity of a record, independent of its ranked ``record_id``."""
    from neuroflight.literature.search import norm_title

    if record.get("doi"):
        return f"doi:{record['doi'].lower()}"
    if record.get("pmid"):
        return f"pmid:{record['pmid']}"
    return f"title:{norm_title(record['title'])}"


def load_decisions(path: Path, records: list[dict] | None = None) -> dict[str, dict]:
    """Reviewer decisions keyed by the *current* record_id; the last row per stage wins.

    Each row carries the ``study_key`` of the study it was made for. When ``records`` is
    given, rows are re-attached to whichever record now has that key, so a re-run search
    that renumbers records cannot move a decision onto a different paper. Rows whose
    study is absent raise ``StaleDecisionsError`` instead of being silently reused.
    """
    if not path.exists():
        return {}
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    if records is not None:
        by_key = {study_key(r): r["record_id"] for r in records}
        stale = []
        for row in rows:
            key = row.get("study_key", "")
            if not key or key not in by_key:
                stale.append(f"{row['record_id']}/{row['stage']} ({key or 'no study_key'})")
            else:
                row["record_id"] = by_key[key]
        if stale:
            raise StaleDecisionsError(
                f"{len(stale)} screening decisions match no current record: "
                f"{', '.join(stale[:10])}{' ...' if len(stale) > 10 else ''}")
    out: dict[str, dict] = {}
    for row in rows:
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
