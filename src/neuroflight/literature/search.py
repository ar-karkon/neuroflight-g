"""Run the pre-registered literature searches and deduplicate the records.

The queries live in ``docs/literature/protocol.toml``. Abstracts are cached under
``data/raw/literature`` (git-ignored, publisher copyright); only bibliographic
metadata is written to the repository.
"""

from __future__ import annotations

import json
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass, field
from pathlib import Path

UA = {"User-Agent": "neuroflight-g-literature/1.0 (research software)"}
EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
EPMC = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
OPENALEX = "https://api.openalex.org/works"


@dataclass
class Hit:
    database: str
    theme: str
    rank: int
    title: str
    abstract: str
    year: int | None
    venue: str
    first_author: str
    authors: str
    doi: str
    pmid: str
    language: str
    pub_types: list[str] = field(default_factory=list)
    source_id: str = ""


def _get(url: str, retries: int = 4, as_json: bool = True):
    err = None
    for i in range(retries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90) as r:
                data = r.read()
            return json.loads(data) if as_json else data
        except Exception as e:  # network flake: retry with backoff
            err = e
            time.sleep(2 * (i + 1))
    raise RuntimeError(f"request failed after {retries} tries: {url[:120]}: {err}")


def _doi(x: str | None) -> str:
    if not x:
        return ""
    return re.sub(r"^https?://(dx\.)?doi\.org/", "", x.strip(), flags=re.I).lower()


def _year(x) -> int | None:
    m = re.search(r"(19|20)\d{2}", str(x or ""))
    return int(m.group(0)) if m else None


# ----------------------------------------------------------------- PubMed
def _pubmed_doi(art: ET.Element) -> str:
    """The article's own DOI. ``ArticleId`` elements also occur inside the
    reference list (cited works), so only the top-level id list and the
    article's ELocationID are consulted."""
    for aid in art.findall("./PubmedData/ArticleIdList/ArticleId"):
        if aid.get("IdType") == "doi" and aid.text:
            return aid.text
    for loc in art.findall("./MedlineCitation/Article/ELocationID"):
        if loc.get("EIdType") == "doi" and loc.text:
            return loc.text
    return ""


def search_pubmed(theme: str, query: str, n: int) -> list[Hit]:
    q = urllib.parse.urlencode({"db": "pubmed", "term": query, "retmode": "json",
                                "retmax": n, "sort": "relevance"})
    ids = _get(f"{EUTILS}/esearch.fcgi?{q}")["esearchresult"]["idlist"]
    if not ids:
        return []
    time.sleep(0.4)
    xml = _get(f"{EUTILS}/efetch.fcgi?db=pubmed&retmode=xml&id={','.join(ids)}", as_json=False)
    by_id = {}
    for art in ET.fromstring(xml).iter("PubmedArticle"):
        pmid = art.findtext(".//MedlineCitation/PMID") or ""
        a = art.find(".//Article")
        title = "".join(a.find("ArticleTitle").itertext()) if a is not None else ""
        abstract = " ".join("".join(t.itertext()) for t in art.iter("AbstractText"))
        auths = []
        for au in art.iter("Author"):
            last, ini = au.findtext("LastName"), au.findtext("Initials")
            if last:
                auths.append(f"{last} {ini or ''}".strip())
            elif au.findtext("CollectiveName"):
                auths.append(au.findtext("CollectiveName"))
        doi = _pubmed_doi(art)
        year = _year(art.findtext(".//JournalIssue/PubDate/Year")
                     or art.findtext(".//JournalIssue/PubDate/MedlineDate")
                     or art.findtext(".//ArticleDate/Year"))
        by_id[pmid] = Hit(
            "pubmed", theme, 0, title.strip(), abstract.strip(), year,
            art.findtext(".//Journal/ISOAbbreviation") or art.findtext(".//Journal/Title") or "",
            auths[0] if auths else "", "; ".join(auths), _doi(doi), pmid,
            (art.findtext(".//Language") or "").lower(),
            [p.text or "" for p in art.iter("PublicationType")], pmid)
    out = []
    for r, pmid in enumerate(ids, 1):
        if pmid in by_id:
            by_id[pmid].rank = r
            out.append(by_id[pmid])
    return out


# ------------------------------------------------------------- Europe PMC
def search_europepmc(theme: str, query: str, n: int) -> list[Hit]:
    q = urllib.parse.urlencode({"query": query, "format": "json", "pageSize": n,
                                "resultType": "core"})  # default order = relevance
    res = _get(f"{EPMC}?{q}")["resultList"]["result"]
    out = []
    for r, x in enumerate(res, 1):
        auths = [a.get("fullName", "") for a in x.get("authorList", {}).get("author", [])]
        venue = (x.get("journalInfo", {}).get("journal", {}).get("isoabbreviation")
                 or x.get("journalInfo", {}).get("journal", {}).get("title")
                 or x.get("bookOrReportDetails", {}).get("publisher", "")
                 or ("preprint" if x.get("source") == "PPR" else ""))
        out.append(Hit(
            "europepmc", theme, r, (x.get("title") or "").strip(),
            re.sub(r"<[^>]+>", " ", x.get("abstractText") or "").strip(), _year(x.get("pubYear")),
            venue, auths[0] if auths else "", "; ".join(auths), _doi(x.get("doi")),
            x.get("pmid", "") or "", (x.get("language") or "").lower(),
            x.get("pubTypeList", {}).get("pubType", []), f"{x.get('source')}:{x.get('id')}"))
    return out


# --------------------------------------------------------------- OpenAlex
def _inverted(idx: dict | None) -> str:
    if not idx:
        return ""
    pos = sorted((p, w) for w, ps in idx.items() for p in ps)
    return " ".join(w for _, w in pos)


def search_openalex(theme: str, query: str, n: int) -> list[Hit]:
    q = urllib.parse.urlencode({"filter": f"title_and_abstract.search:{query}",
                                "per-page": n, "sort": "relevance_score:desc"})
    res = _get(f"{OPENALEX}?{q}")["results"]
    out = []
    for r, x in enumerate(res, 1):
        auths = [a.get("author", {}).get("display_name", "") for a in x.get("authorships", [])]
        src = ((x.get("primary_location") or {}).get("source") or {}).get("display_name") or ""
        pmid = (x.get("ids", {}).get("pmid") or "").rsplit("/", 1)[-1]
        out.append(Hit(
            "openalex", theme, r, (x.get("title") or x.get("display_name") or "").strip(),
            _inverted(x.get("abstract_inverted_index")), x.get("publication_year"), src,
            auths[0] if auths else "", "; ".join(auths), _doi(x.get("doi")), pmid,
            {"en": "eng"}.get(x.get("language") or "", x.get("language") or ""),
            [x.get("type") or ""], x.get("id", "")))
    return out


SEARCHERS = {"pubmed": search_pubmed, "europepmc": search_europepmc, "openalex": search_openalex}


def run_searches(protocol: dict, log=print) -> list[Hit]:
    n = protocol["max_records_per_query"]
    hits: list[Hit] = []
    for t in protocol["themes"]:
        for db, fn in SEARCHERS.items():
            h = fn(t["id"], t[db], n)
            log(f"{t['id']} {db}: {len(h)} records")
            hits.extend(h)
            time.sleep(0.5)
    return hits


# ----------------------------------------------------------- deduplication
def norm_title(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s.lower())[:150]


def deduplicate(hits: list[Hit]) -> list[dict]:
    """Merge hits that share a DOI, PMID or normalised title (union-find)."""
    parent = list(range(len(hits)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    seen: dict[tuple[str, str], int] = {}
    for i, h in enumerate(hits):
        for key in (("doi", h.doi), ("pmid", h.pmid), ("title", norm_title(h.title))):
            if key[1] and (key[0] != "title" or len(key[1]) >= 25):
                if key in seen:
                    parent[find(i)] = find(seen[key])
                else:
                    seen[key] = i
    groups: dict[int, list[Hit]] = {}
    for i, h in enumerate(hits):
        groups.setdefault(find(i), []).append(h)
    records = []
    for g in groups.values():
        best = max(g, key=lambda h: (len(h.abstract), h.database == "pubmed"))
        rec = asdict(best)
        rec["doi"] = next((h.doi for h in g if h.doi), "")
        rec["pmid"] = next((h.pmid for h in g if h.pmid), "")
        rec["year"] = next((h.year for h in g if h.year), None)
        rec["venue"] = next((h.venue for h in g if h.venue and h.venue != "preprint"), best.venue)
        rec["themes"] = sorted({h.theme for h in g})
        rec["databases"] = sorted({h.database for h in g})
        rec["best_rank"] = min(h.rank for h in g)
        rec["pub_types"] = sorted({p for h in g for p in h.pub_types if p})
        records.append(rec)
    records.sort(key=lambda r: (r["themes"][0], r["best_rank"], r["title"]))
    for i, r in enumerate(records, 1):
        r["record_id"] = f"L{i:04d}"
    return records


def save(hits: list[Hit], records: list[dict], cache_dir: Path) -> None:
    cache_dir.mkdir(parents=True, exist_ok=True)
    with open(cache_dir / "hits.jsonl", "w") as f:
        for h in hits:
            f.write(json.dumps(asdict(h)) + "\n")
    (cache_dir / "records.json").write_text(json.dumps(records, indent=1))
