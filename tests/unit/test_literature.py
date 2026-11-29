import xml.etree.ElementTree as ET

from neuroflight.literature import screen, search
from neuroflight.literature.search import Hit

ARTICLE = """
<PubmedArticle>
  <MedlineCitation><PMID>42558737</PMID>
    <Article><ArticleTitle>From G tolerance to monitoring.</ArticleTitle>
      <ELocationID EIdType="doi">10.3389/fphys.2026.1883478</ELocationID>
    </Article>
  </MedlineCitation>
  <PubmedData>
    <ArticleIdList>
      <ArticleId IdType="pubmed">42558737</ArticleId>
      <ArticleId IdType="doi">10.3389/fphys.2026.1883478</ArticleId>
    </ArticleIdList>
    <ReferenceList><Reference><ArticleIdList>
      <ArticleId IdType="doi">10.1145/3649447</ArticleId>
    </ArticleIdList></Reference></ReferenceList>
  </PubmedData>
</PubmedArticle>"""


def test_pubmed_doi_ignores_reference_list():
    art = ET.fromstring(ARTICLE)
    assert search._pubmed_doi(art) == "10.3389/fphys.2026.1883478"
    # ELocationID fallback when the id list has no DOI
    art.find("./PubmedData/ArticleIdList").remove(
        art.find("./PubmedData/ArticleIdList/ArticleId[@IdType='doi']"))
    assert search._pubmed_doi(art) == "10.3389/fphys.2026.1883478"


def hit(db, title, doi="", pmid="", theme="T1", rank=1, abstract="a"):
    return Hit(db, theme, rank, title, abstract, 2020, "J", "X", "X", doi, pmid, "eng")


def test_deduplicate_merges_on_doi_pmid_and_title():
    hits = [
        hit("pubmed", "A model of tilt responses in humans", pmid="1", doi="10.1/a"),
        hit("europepmc", "A Model of Tilt Responses in Humans.", doi="10.1/a", theme="T2", rank=3),
        hit("openalex", "A model of tilt responses in humans", abstract="longer abstract"),
        hit("openalex", "Something entirely different here", doi="10.1/b"),
    ]
    recs = search.deduplicate(hits)
    assert len(recs) == 2
    merged = next(r for r in recs if r["doi"] == "10.1/a")
    assert merged["themes"] == ["T1", "T2"] and merged["pmid"] == "1"
    assert merged["databases"] == ["europepmc", "openalex", "pubmed"]
    assert merged["abstract"] == "longer abstract"


def test_stage1_rules():
    protocol = {"global_title_exclusions": ["mice"], "min_year": 1990, "languages": ["eng"],
                "themes": [{"id": "T1", "groups": [["g-loc"], ["predict"]]}]}
    base = {"title": "G-LOC prediction", "abstract": "we predict g-loc", "year": 2020,
            "language": "eng", "themes": ["T1"]}
    assert screen.stage1(dict(base), protocol)[0]
    assert screen.stage1({**base, "title": "G-LOC in mice"}, protocol) == (False, "title_exclusion:mice")
    assert screen.stage1({**base, "year": 1985}, protocol) == (False, "year")
    assert screen.stage1({**base, "abstract": ""}, protocol) == (False, "no_abstract")
    assert screen.stage1({**base, "title": "G-LOC", "abstract": "monitoring only"},
                         protocol) == (False, "theme_terms")


BIB = """
@article{k1,
  author  = {Heldt, Thomas and Shim, Eun Bo and others},
  title   = {Computational modeling of cardiovascular response to orthostatic stress},
  journal = {Journal of Applied Physiology},
  volume  = {92}, number = {3}, pages = {1239--1254}, year = {2002},
  doi     = {10.1152/japplphysiol.00241.2001}, pmid = {11842064},
  nf_ref  = {7}, nf_authors = {4}
}
"""


def test_parse_bib_and_record():
    from neuroflight.literature import refs

    (e,) = refs.parse_bib(BIB)
    rec = refs.bib_record(e)
    assert e["_key"] == "k1" and rec["first_page"] == "1239" and rec["n_authors"] == 4
    assert rec["authors"] == ["Heldt, Thomas", "Shim, Eun Bo"]


def test_compare_detects_errors_and_tolerates_online_first():
    from neuroflight.literature import refs

    rec = refs.bib_record(refs.parse_bib(BIB)[0])
    good = {"title": "Computational modeling of cardiovascular response to orthostatic stress.",
            "year": 2002, "venue": "Journal of applied physiology (Bethesda, Md. : 1985)",
            "volume": "92", "issue": "3", "first_page": "1239", "first_author": "Heldt",
            "n_authors": 4, "authors": ["Heldt T", "Shim EB", "Kamm RD", "Mark RG"]}
    assert set(refs.compare(rec, good).values()) == {"ok"}
    assert refs.compare(rec, {**good, "year": 2001})["year"].startswith("flag")
    assert refs.compare(rec, {**good, "year": 1999})["year"].startswith("FAIL")
    assert refs.compare(rec, {**good, "volume": "93"})["volume"].startswith("FAIL")
    assert refs.compare(rec, {**good, "title": "Something else"})["title"].startswith("FAIL")
    wrong_given = {**good, "authors": ["Heldt T", "Shim KX"]}
    assert refs.compare(rec, wrong_given)["authors"].startswith("FAIL")


def test_author_name_forms():
    from neuroflight.literature.refs import _same_author

    assert _same_author("Smedskjaer, Morten M.", "Morten M. Smedskjær")
    assert _same_author("Stanley, H. Eugene", "Stanley HE")
    assert _same_author("van Heusden, Klaske", "van Heusden K")
    # the check works at initial level: a wrong given name with the right initial passes,
    # which is why bib author fields are copied from the sources, not typed by hand
    assert _same_author("Okano, Kazuhiro", "Okano K")
    assert not _same_author("Takada, Kenji", "Tsujimoto T")


MS = """# Title

## Abstract
We studied 36 of 57 records.

## 6. Results

### 6.4 Experiment C [results/x.md]
Success was 71 % and 12.34 points; see `results/exp_c/77.md` and [12,13].

## References
1. Someone 2020. 999.
"""


def test_claims_extract_scopes_and_ignores_noise():
    from neuroflight.reporting import claims

    cs = claims.extract(MS)
    assert [(c.value, c.section) for c in cs] == [("36", ""), ("57", ""), ("71", "6.4"),
                                                  ("12.34", "6.4")]
    assert claims.scope_for("6.4") and claims.scope_for("4.1") and claims.scope_for("") is None


def test_claims_rounding_match():
    from decimal import Decimal

    from neuroflight.reporting.claims import _matches

    ev = {Decimal("0.7083333"), Decimal("-0.1234")}
    assert _matches("71", ev)          # fraction written as percent
    assert _matches("0.12", ev)        # magnitude of a negative difference
    assert not _matches("72", ev) and not _matches("0.13", ev)


def _decisions_file(tmp_path, rows):
    import csv

    p = tmp_path / "d.csv"
    with open(p, "w", newline="") as f:
        w = csv.DictWriter(f, screen.DECISION_FIELDS)
        w.writeheader()
        w.writerows(rows)
    return p


def test_decisions_follow_study_identity_when_ids_are_renumbered(tmp_path):
    a = {"record_id": "L0001", "doi": "10.1/a", "pmid": "", "title": "Study A"}
    b = {"record_id": "L0002", "doi": "", "pmid": "42", "title": "Study B"}
    p = _decisions_file(tmp_path, [
        {"record_id": "L0001", "study_key": screen.study_key(a), "stage": "abstract",
         "decision": "include", "reason": "", "theme": "T1", "note": "about A"},
        {"record_id": "L0002", "study_key": screen.study_key(b), "stage": "abstract",
         "decision": "exclude", "reason": "OFF_TOPIC", "theme": "T1", "note": "about B"}])
    # a re-run swaps the ranks, so the IDs now point at the other study
    swapped = [{**a, "record_id": "L0002"}, {**b, "record_id": "L0001"}]
    d = screen.load_decisions(p, swapped)
    assert d["L0002"]["abstract"]["note"] == "about A"
    assert d["L0001"]["abstract"]["decision"] == "exclude"


def test_decisions_for_missing_studies_are_rejected(tmp_path):
    import pytest

    p = _decisions_file(tmp_path, [
        {"record_id": "L0001", "study_key": "doi:10.1/gone", "stage": "title",
         "decision": "include", "reason": "", "theme": "T1", "note": ""}])
    with pytest.raises(screen.StaleDecisionsError, match="10.1/gone"):
        screen.load_decisions(p, [{"record_id": "L0001", "doi": "10.1/new", "pmid": "",
                                   "title": "Other"}])
