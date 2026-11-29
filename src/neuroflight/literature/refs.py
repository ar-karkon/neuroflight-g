"""Verify ``paper/references.bib`` against independent bibliographic sources.

For each entry the verifier collects records from:

* PubMed E-utilities (when a PMID is given) — publisher-deposited metadata,
* Europe PMC (by DOI; covers preprints),
* the PhysioNet landing page (dataset DOIs ``10.13026/...``),
* OpenAlex (by DOI),
* the doi.org handle API (confirms the DOI is registered and where it resolves).

It then compares title, year, venue, volume, issue, first page, first-author family
name and author count. Year may differ by one when a source reports the online-first
year; this is flagged, not failed.
"""

from __future__ import annotations

import difflib
import html
import re
import time
import urllib.parse
from dataclasses import dataclass, field

from neuroflight.literature import search

FIELDS = ("title", "year", "venue", "volume", "issue", "first_page", "first_author", "n_authors")


# ------------------------------------------------------------------ bibtex
def parse_bib(text: str) -> list[dict]:
    """Minimal BibTeX reader for the flat entries used in this repository."""
    entries = []
    for m in re.finditer(r"@(\w+)\{([^,]+),(.*?)\n\}", text, flags=re.S):
        kind, key, body = m.groups()
        fields = {}
        for f in re.finditer(r"(\w+)\s*=\s*\{((?:[^{}]|\{[^{}]*\})*)\}", body):
            fields[f.group(1).lower()] = re.sub(r"\s+", " ", f.group(2)).strip()
        fields["_type"], fields["_key"] = kind.lower(), key.strip()
        entries.append(fields)
    return entries


def bib_record(e: dict) -> dict:
    authors = [a.strip() for a in e.get("author", "").split(" and ") if a.strip()]
    others = authors and authors[-1].lower() == "others"
    pages = e.get("pages", "")
    return {
        "title": e.get("title", ""),
        "year": int(e["year"]) if e.get("year") else None,
        "venue": e.get("journal") or e.get("booktitle") or e.get("publisher", ""),
        "volume": e.get("volume", ""),
        "issue": e.get("number", ""),
        "first_page": re.split(r"-+", pages)[0] if pages else "",
        "first_author": authors[0].split(",")[0].strip() if authors else "",
        "n_authors": int(e["nf_authors"]) if e.get("nf_authors") else
                     (None if others else len(authors)),
        "authors": [a for a in authors if a.lower() != "others"],
    }


# ----------------------------------------------------------------- sources
def from_pubmed(pmid: str) -> dict | None:
    x = search._get(f"{search.EUTILS}/esummary.fcgi?db=pubmed&retmode=json&id={pmid}")
    x = x["result"].get(pmid)
    if not x or "error" in x:
        return None
    names = [a["name"] for a in x["authors"] if a.get("authtype") == "Author"]
    return {"title": x["title"], "year": search._year(x["pubdate"]), "venue": x["fulljournalname"],
            "venue_abbr": x["source"], "volume": x["volume"], "issue": x["issue"],
            "first_page": re.split(r"-", x["pages"])[0] if x["pages"] else
            next((a["value"] for a in x.get("articleids", []) if a["idtype"] == "eid"), ""),
            "first_author": names[0].rsplit(" ", 1)[0] if names else "",
            "n_authors": len(names), "authors": names,
            "doi": next((a["value"] for a in x["articleids"] if a["idtype"] == "doi"), "")}


def from_europepmc(doi: str) -> dict | None:
    q = urllib.parse.urlencode({"query": f'DOI:"{doi}"', "format": "json", "resultType": "core"})
    res = search._get(f"{search.EPMC}?{q}")["resultList"]["result"]
    if not res:
        return None
    x = res[0]
    ji = x.get("journalInfo", {})
    names = [a.get("fullName", "") for a in x.get("authorList", {}).get("author", [])]
    return {"title": x.get("title", ""), "year": search._year(x.get("pubYear")),
            "venue": ji.get("journal", {}).get("title") or
            ("bioRxiv" if "biorxiv" in (x.get("bookOrReportDetails", {}).get("publisher", "")
                                        + str(x.get("source"))).lower() else ""),
            "volume": ji.get("volume", ""), "issue": ji.get("issue", ""),
            "first_page": re.split(r"-", x.get("pageInfo", "") or "")[0],
            "first_author": names[0].rsplit(" ", 1)[0] if names else "",
            "n_authors": len(names), "authors": names, "source_db": x.get("source")}


def from_openalex(doi: str) -> dict | None:
    try:
        x = search._get(f"https://api.openalex.org/works/doi:{doi}", retries=2)
    except RuntimeError:
        return None
    b = x.get("biblio") or {}
    au = [a["author"]["display_name"] for a in x.get("authorships", [])]
    return {"title": x.get("title") or "", "year": x.get("publication_year"),
            "venue": ((x.get("primary_location") or {}).get("source") or {}).get("display_name", ""),
            "volume": b.get("volume") or "", "issue": b.get("issue") or "",
            "first_page": b.get("first_page") or "",
            "first_author": au[0].split()[-1] if au else "", "n_authors": len(au), "authors": au}


def from_physionet(url: str) -> dict | None:
    raw = search._get(url, as_json=False).decode("utf-8", "replace")
    text = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<script.*?</script>", "", raw, flags=re.S)))
    text = re.sub(r"\s+", " ", text)
    m = re.search(r"please cite: Cite Copy BibTeX (.+?)\((\d{4})\)\. (.+?) \(version ([\d.]+)\)\. "
                  r"PhysioNet", text)
    if not m:
        return None
    authors = [a.strip() for a in re.split(r",\s*(?=[A-Z][^,]*,\s*[A-Z]\.)|,?\s*&\s*", m.group(1))
               if a.strip()]
    return {"title": m.group(3), "year": int(m.group(2)), "venue": "PhysioNet", "volume": "",
            "issue": "", "first_page": "", "first_author": authors[0].split(",")[0],
            "n_authors": len(authors), "authors": authors, "version": m.group(4)}


def doi_handle(doi: str) -> str | None:
    """Resolution URL registered for the DOI, or None if the DOI does not exist."""
    try:
        x = search._get(f"https://doi.org/api/handles/{urllib.parse.quote(doi)}", retries=2)
    except RuntimeError:
        return None
    if x.get("responseCode") != 1:
        return None
    return next((v["data"]["value"] for v in x.get("values", []) if v.get("type") == "URL"), "")


# -------------------------------------------------------------- comparison
def _norm(s) -> str:
    s = html.unescape(str(s or ""))
    s = re.sub(r"<[^>]+>|\(|\)|\{|\}", "", s)
    s = s.replace("G(z)", "Gz").replace("CO(2)", "CO2")
    return re.sub(r"[^a-z0-9]", "", s.lower())


def _ascii(s: str) -> str:
    import unicodedata
    for a, b in (("æ", "ae"), ("Æ", "Ae"), ("ø", "o"), ("Ø", "O"), ("ß", "ss"), ("ł", "l"), ("đ", "d")):
        s = s.replace(a, b)
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()


def _split_name(name: str) -> tuple[str, str]:
    """(family, initials) from 'Family, Given' (BibTeX), 'Family GI' (PubMed) or
    'Given Family' (OpenAlex/Europe PMC full names)."""
    name = _ascii(name).strip()
    if "," in name:
        fam, given = [x.strip() for x in name.split(",", 1)]
        return _norm(fam), "".join(w[0] for w in re.split(r"[\s.\-]+", given) if w).lower()
    parts = name.split()
    if len(parts) > 1 and parts[-1].isupper() and len(parts[-1]) <= 4:
        return _norm(" ".join(parts[:-1])), parts[-1].lower()
    return _norm(parts[-1]), "".join(w[0] for w in parts[:-1]).lower()


def _same_author(bib_name: str, src_name: str) -> bool:
    f1, i1 = _split_name(bib_name)
    f2, i2 = _split_name(src_name)
    fam_ok = f1 == f2 or f1 in f2 or f2 in f1
    # given-name initials must overlap (sources differ in using the first or a middle name)
    return fam_ok and (not i1 or not i2 or bool(set(i1) & set(i2)))


def compare(bib: dict, src: dict) -> dict[str, str]:
    """Return {field: 'ok'|'flag: ...'|'FAIL: ...'} for fields the source reports."""
    out = {}
    ratio = difflib.SequenceMatcher(None, _norm(bib["title"]), _norm(src["title"])).ratio()
    out["title"] = "ok" if ratio >= 0.95 else f"FAIL: title similarity {ratio:.2f} ({src['title']!r})"
    if src.get("year") and bib["year"]:
        d = abs(src["year"] - bib["year"])
        out["year"] = "ok" if d == 0 else (f"flag: source year {src['year']} (online-first?)"
                                          if d == 1 else f"FAIL: source year {src['year']}")
    if src.get("venue"):
        v1, v2 = _norm(bib["venue"]), _norm(src["venue"])
        ok = v1 == v2 or v1 in v2 or v2 in v1 or _norm(src.get("venue_abbr", "")) == v1
        out["venue"] = "ok" if ok else f"flag: source venue {src['venue']!r}"
    for f in ("volume", "issue", "first_page"):
        if src.get(f) and bib[f]:
            out[f] = "ok" if _norm(src[f]) == _norm(bib[f]) else f"FAIL: source {f} {src[f]!r}"
        elif src.get(f) and not bib[f]:
            out[f] = f"flag: bib lacks {f} (source {src[f]!r})"
    if src.get("first_author") and bib["first_author"]:
        a, b = _norm(_ascii(bib["first_author"])), _norm(_ascii(src["first_author"]))
        out["first_author"] = "ok" if a == b or a in b or b in a else \
            f"FAIL: source first author {src['first_author']!r}"
    if src.get("authors") and bib["authors"]:
        bad = [f"{a!r}≠{b!r}" for a, b in zip(bib["authors"], src["authors"])
               if not _same_author(a, b)]
        out["authors"] = "ok" if not bad else f"FAIL: author mismatch {', '.join(bad[:3])}"
    if src.get("n_authors") and bib["n_authors"]:
        out["n_authors"] = "ok" if src["n_authors"] == bib["n_authors"] else \
            f"flag: source lists {src['n_authors']} authors"
    return out


@dataclass
class RefResult:
    key: str
    ref: str
    doi: str
    sources: dict[str, dict] = field(default_factory=dict)
    checks: dict[str, dict[str, str]] = field(default_factory=dict)
    handle: str | None = None

    @property
    def status(self) -> str:
        if self.doi and self.handle is None:
            return "FAIL"
        allv = [v for c in self.checks.values() for v in c.values()]
        if not self.checks or any(v.startswith("FAIL") for v in allv):
            return "FAIL"
        authoritative = {"pubmed", "europepmc", "physionet"} & set(self.checks)
        if not authoritative:
            return "verified (OpenAlex + DOI registry)"
        return "verified" if all(v == "ok" for v in allv) else "verified with flags"


def verify(entries: list[dict], log=print) -> list[RefResult]:
    results = []
    for e in entries:
        bib = bib_record(e)
        doi = e.get("doi", "")
        r = RefResult(e["_key"], e.get("nf_ref", ""), doi)
        if e.get("pmid"):
            if (s := from_pubmed(e["pmid"])) is not None:
                r.sources["pubmed"] = s
                if doi and s.get("doi") and s["doi"].lower() != doi.lower():
                    r.checks.setdefault("pubmed", {})["doi"] = f"FAIL: PubMed DOI {s['doi']}"
        if doi:
            if doi.startswith("10.13026/") and e.get("url"):
                if (s := from_physionet(e["url"])) is not None:
                    r.sources["physionet"] = s
            elif (s := from_europepmc(doi)) is not None:
                r.sources["europepmc"] = s
            if (s := from_openalex(doi)) is not None:
                r.sources["openalex"] = s
            r.handle = doi_handle(doi)
        for name, s in r.sources.items():
            r.checks.setdefault(name, {}).update(compare(bib, s))
        log(f"[{r.ref:>2}] {r.key}: {r.status}")
        results.append(r)
        time.sleep(0.4)
    return results


def report(results: list[RefResult], run_utc: str) -> str:
    lines = ["# Reference check", "",
             f"Generated by `neuroflight-lit verify-refs` on {run_utc} from `paper/references.bib`.",
             "Each entry is compared field by field with every source that returned a record.",
             "`flag` marks a tolerated difference, such as an online-first year or the author "
             "count of a truncated list. `FAIL` marks a disagreement that must be fixed.", "",
             "| Ref | Key | DOI resolves | Sources | Status | Flags and failures |",
             "| --- | --- | --- | --- | --- | --- |"]
    for r in results:
        issues = sorted({f"{src}.{f}: {v}" for src, c in r.checks.items() for f, v in c.items()
                         if v != "ok"})
        res = "–" if not r.doi else ("no" if r.handle is None else "yes")
        lines.append(f"| {r.ref} | `{r.key}` | {res} | {', '.join(r.sources) or 'none'} | "
                     f"{r.status} | {'; '.join(issues).replace('|', '/') or '–'} |")
    n_fail = sum(r.status == "FAIL" for r in results)
    lines += ["", f"**{len(results)} entries, {n_fail} failing.**", ""]
    return "\n".join(lines)
