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
