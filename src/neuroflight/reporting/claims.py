"""Audit every number in the manuscript against recorded evidence.

A number in ``paper/manuscript.md`` passes when either

* it occurs, after rounding to the precision written in the text, in an evidence file
  (results/, docs/validation.md, docs/benchmark.md, docs/literature/, configs/,
  results/qc, results/features), or
* it is listed in ``paper/claims_allowlist.toml`` with the derivation that produces it
  (for example a sum, a difference or a fixed protocol constant).

The references section, citation brackets, code spans, file paths and section numbers
are ignored.
"""

from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path

EVIDENCE_GLOBS = [  # curated summaries only: large per-sample tables would match anything
    "results/experiments/*/report.md", "results/experiments/*/metrics.json",
    "results/experiments/*/summary*.csv", "results/experiments/*/analysis.md",
    "results/qc/*.md", "results/qc/*.json",
    "results/features/vasoreg_tilt_response.md", "docs/validation.md", "docs/benchmark.md",
    "docs/literature/prisma.json", "docs/literature/review.md", "configs/experiments/*.toml",
    "src/neuroflight/flight/approved_scenarios.toml", "docs/virtual_pilot.md",
    "results/experiments/exp_f_recovery_v1/*.json", "results/experiments/exp_f_recovery_v1/posthoc.md",
    "results/pilot/virtual_pilot_v1/report.md",
]
# Section heading prefix -> evidence files that section may draw on (first match wins,
# so a specific subsection such as "4.5" must precede its parent "4."). Numbers in a scoped
# section must match one of its files (rounding allowed). Numbers in unscoped sections
# (abstracts, introduction, discussion) must occur *literally* in some evidence file.
SECTION_EVIDENCE = {
    "2": ["docs/literature/prisma.json", "docs/literature/review.md", "docs/virtual_pilot.md",
          "src/neuroflight/pilot/gloc.py"],
    "4.1": ["results/qc/vasoreg_tilt_qc.md", "results/qc/vasoreg_tilt_qc.json",
            "results/qc/vasoreg_corrections.md", "results/qc/vasoreg_corrections.json",
            "docs/validation.md", "results/features/vasoreg_tilt_response.md", "data/README.md"],
    "4.2": ["results/qc/orthostat_qc.md", "results/qc/orthostat_qc.json"],
    "4.3": ["docs/virtual_pilot.md", "src/neuroflight/pilot/gloc.py",
            "src/neuroflight/pilot/envelope.py"],
    "5.": ["configs/experiments/*.toml", "src/neuroflight/flight/approved_scenarios.toml",
           "docs/validation.md", "docs/architecture.md", "docs/virtual_pilot.md",
           "src/neuroflight/pilot/*.py", "results/experiments/exp_f_recovery_v1/report.md",
           "results/experiments/exp_f_recovery_v1/design.json"],
    "6.": ["docs/validation.md", "configs/experiments/*.toml", "docs/virtual_pilot.md",
           "src/neuroflight/pilot/envelope.py"],
    "7.1": ["results/experiments/exp_a_tilt_v1/report.md",
            "results/experiments/exp_a_tilt_v1/metrics.json",
            "results/experiments/exp_a_tilt_v1/summary.csv",
            "results/experiments/exp_a2_calibration_v1/*.md",
            "results/experiments/exp_a2_calibration_v1/*.json",
            "results/experiments/exp_a2_calibration_v1/summary*.csv"],
    "7.2": ["results/experiments/exp_b_coupling_v1/*.md",
            "results/experiments/exp_b_coupling_v1/*.json",
            "results/experiments/exp_e_live_v1/report.md",
            "results/experiments/exp_e_live_v1/metrics.json", "docs/validation.md"],
    "7.3": ["results/pilot/virtual_pilot_v1/report.md", "results/pilot/virtual_pilot_v1/*.json"],
    "7.7": ["results/experiments/exp_c_agents_v1/report.md",
            "results/experiments/exp_c_agents_v1/analysis.md",
            "results/experiments/exp_c_agents_v1/summary.csv",
            "results/experiments/exp_c2_qwen38flash/*.md",
            "results/experiments/exp_c2_qwen38flash/summary.csv",
            "results/experiments/exp_c2b_qwen38flash_jsonobject/*.md",
            "results/experiments/exp_c2b_qwen38flash_jsonobject/summary.csv", "docs/validation.md"],
    "7.": ["results/experiments/exp_f_recovery_v1/report.md",
           "results/experiments/exp_f_recovery_v1/summary.json",
           "results/experiments/exp_f_recovery_v1/design.json",
           "results/experiments/exp_f_recovery_v1/verification.json",
           "results/experiments/exp_f_recovery_v1/posthoc.md", "src/neuroflight/pilot/verify.py"],
}
NUM = re.compile(r"(?<![\w.])[−-]?\d+(?:[.,]\d+)?(?![\w])")


@dataclass
class Claim:
    value: str
    line: int
    context: str
    section: str = ""
    status: str = ""


def _strip(text: str) -> list[tuple[int, str]]:
    """Manuscript lines with ignorable spans removed."""
    out = []
    body = text.split("\n## References")[0]
    section = ""
    for i, line in enumerate(body.splitlines(), 1):
        if line.startswith("#"):
            m = re.match(r"#+\s*(\d+(?:\.\d+)?)", line)
            section = m.group(1) if m else ""
            continue
        line = re.sub(r"`[^`]*`", " ", line)                       # code / paths
        line = re.sub(r"\[[\d,–\- ]+\]", " ", line)                  # citations
        line = re.sub(r"\[results/[^\]]*\]", " ", line)              # evidence pointers
        line = re.sub(r"\bdoi:\S+|https?://\S+", " ", line)
        line = re.sub(r"§\s*\d+(\.\d+)*", " ", line)                 # section refs
        line = re.sub(r"\b(?:Fig|Table)\.?\s*\d+", " ", line)
        line = re.sub(r"\b[A-Z]{1,3}\d+\b", " ", line)              # T1, H4, C2, Q8_0 ...
        line = re.sub(r"[A-Za-z]+-\d+(\.\d+)?[A-Za-z]*", " ", line)  # Qwen3-1.7B, CC BY-4.0
        line = re.sub(r"\b\d+(\.\d+)?\s*B-parameter", " ", line)
        line = re.sub(r"\b(?:v|version)\s?\d+(\.\d+)*", " ", line, flags=re.I)
        line = re.sub(r"[۰-۹٠-٩]+", " ", line)                      # Persian digits: abstract
        out.append((i, section, line))
    return out


def extract(text: str) -> list[Claim]:
    claims = []
    for i, section, line in _strip(text):
        for m in NUM.finditer(line):
            v = m.group(0).replace("−", "-").replace(",", "")
            if re.fullmatch(r"-?[0-9]", v):        # single digits: counts like 'three'
                continue
            ctx = line[max(0, m.start() - 50): m.end() + 30].strip()
            claims.append(Claim(v, i, ctx, section))
    return claims


def scope_for(section: str) -> list[str] | None:
    for prefix, globs in SECTION_EVIDENCE.items():
        if section == prefix.rstrip(".") or section.startswith(prefix if prefix.endswith(".")
                                                             else prefix + "."):
            return globs
        if section == prefix:
            return globs
    return None


def literal_tokens(root: Path, globs=EVIDENCE_GLOBS) -> set[str]:
    toks: set[str] = set()
    for g in globs:
        for p in root.glob(g):
            if p.is_file():
                toks |= {m.group(0).replace("−", "-").lstrip("-")
                         for m in NUM.finditer(p.read_text(errors="replace"))}
    return toks


def evidence_numbers(root: Path, globs=EVIDENCE_GLOBS) -> set[Decimal]:
    nums: set[Decimal] = set()
    for g in globs:
        for p in root.glob(g):
            if p.is_file() and p.stat().st_size < 20_000_000:
                for m in NUM.finditer(p.read_text(errors="replace")):
                    try:
                        nums.add(Decimal(m.group(0).replace("−", "-").replace(",", "")))
                    except InvalidOperation:
                        pass
    return nums


def _matches(value: str, ev: set[Decimal]) -> bool:
    v = Decimal(value)
    places = -v.as_tuple().exponent if v.as_tuple().exponent < 0 else 0
    q = Decimal(1).scaleb(-places)
    for x in ev:
        for cand in (x, x * 100):                      # fractions written as percent
            for sgn in (cand, -cand):                  # text often states magnitude
                try:
                    if sgn.quantize(q) == v:
                        return True
                except InvalidOperation:
                    continue
    return False


def _checker(root: Path):
    lit_all = literal_tokens(root)
    cache: dict[tuple, tuple[set, set]] = {}

    def ok(section: str, value: str) -> bool:
        globs = scope_for(section)
        if globs is None:
            return value.lstrip("-") in lit_all
        key = tuple(globs)
        if key not in cache:
            cache[key] = (evidence_numbers(root, globs), literal_tokens(root, globs))
        ev, lit = cache[key]
        return value.lstrip("-") in lit or _matches(value, ev)
    return ok


def sensitivity(claims: list[Claim], root: Path) -> dict[str, tuple[int, int]]:
    """Share of perturbed numbers (last digit ±1, +3) the audit would reject, per section.
    A pass is necessary, not sufficient: this measures how often a wrong number is caught."""
    ok = _checker(root)
    out: dict[str, tuple[int, int]] = {}
    for c in claims:
        d = Decimal(c.value)
        exp = d.as_tuple().exponent
        step = Decimal(1).scaleb(exp) if exp < 0 else Decimal(1)
        for m in (d + step, d - step, d + 3 * step):
            caught, total = out.get(c.section or "front", (0, 0))
            out[c.section or "front"] = (caught + (not ok(c.section, str(m))), total + 1)
    return out


def audit(manuscript: Path, allowlist: Path, root: Path) -> list[Claim]:
    claims = extract(manuscript.read_text())
    ok = _checker(root)
    allowed = tomllib.loads(allowlist.read_text()).get("allow", []) if allowlist.exists() else []
    allow_keys = {(a["value"], a["context"]) for a in allowed}
    allow_vals = {a["value"] for a in allowed if a.get("context", "") == "*"}
    for c in claims:
        good = ok(c.section, c.value)
        if good:
            c.status = "evidence"
        elif c.value in allow_vals or any(c.value == v and k in c.context for v, k in allow_keys):
            c.status = "allowlisted"
        else:
            c.status = "UNSUPPORTED"
    return claims


def report(claims: list[Claim], sens: dict[str, tuple[int, int]] | None = None) -> str:
    n = {s: sum(c.status == s for c in claims) for s in ("evidence", "allowlisted", "UNSUPPORTED")}
    lines = ["# Manuscript number audit", "",
             "Generated by `neuroflight-exp audit-claims`. Every number in `paper/manuscript.md` "
             "must appear in a recorded evidence file (after rounding to the precision written) "
             "or carry a derivation in `paper/claims_allowlist.toml`.", "",
             f"**{len(claims)} numbers: {n['evidence']} matched in evidence, {n['allowlisted']} "
             f"derived (allowlist), {n['UNSUPPORTED']} unsupported.**", ""]
    if sens:
        tc, tt = sum(a for a, _ in sens.values()), sum(b for _, b in sens.values())
        lines += ["## Audit sensitivity", "",
                  "Each number was perturbed in its last digit (±1, +3) and re-checked. A "
                  f"perturbed value was rejected in **{tc} of {tt} cases ({tc / tt:.0%})**. "
                  "A pass is therefore necessary but not sufficient. Sections drawing on large "
                  "tables (QC per-subject lists) or checked only literally (abstract, "
                  "discussion) are weakest; their numbers are traced by hand in "
                  "`paper/claims_trace.md`. Single-digit counts are not audited.", "",
                  "| Section | Perturbations rejected |", "| --- | --- |"]
        lines += [f"| {k} | {a}/{b} |" for k, (a, b) in sorted(sens.items())]
        lines.append("")
    bad = [c for c in claims if c.status == "UNSUPPORTED"]
    if bad:
        lines += ["| Line | Section | Number | Context |", "| --- | --- | --- | --- |"]
        lines += [f"| {c.line} | {c.section or 'front'} | {c.value} | "
                  f"{c.context.replace('|', '/')} |" for c in bad]
    return "\n".join(lines) + "\n"
