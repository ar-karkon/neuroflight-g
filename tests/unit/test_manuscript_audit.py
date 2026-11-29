"""Guards Phase 7: the manuscript may only state numbers backed by committed evidence."""

from pathlib import Path

from neuroflight.reporting import claims

ROOT = Path(__file__).resolve().parents[2]


def test_every_manuscript_number_has_evidence():
    cs = claims.audit(ROOT / "paper/manuscript.md", ROOT / "paper/claims_allowlist.toml", ROOT)
    bad = [(c.line, c.value, c.context) for c in cs if c.status == "UNSUPPORTED"]
    assert len(cs) > 100 and not bad, bad


def test_reference_numbers_are_contiguous_and_cited():
    import re

    from neuroflight.literature import refs

    entries = refs.parse_bib((ROOT / "paper/references.bib").read_text())
    nums = sorted(int(e["nf_ref"]) for e in entries)
    assert nums == list(range(1, len(nums) + 1))
    body = (ROOT / "paper/manuscript.md").read_text().split("## References")[0]
    cited = {int(n) for grp in re.findall(r"\[([\d,–\- ]+)\]", body)
             for n in re.findall(r"\d+", grp)}
    assert cited == set(nums), (set(nums) - cited, cited - set(nums))
