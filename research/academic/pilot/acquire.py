"""Pilot step P0/P1a: discover every version of each pilot work and fetch legitimately open texts.

Sources (all approved for automation, rate-limited): Crossref API (metadata + abstracts where the publisher deposits
them), arXiv API (export.arxiv.org), NBER working-paper PDFs (www.nber.org; robots allow), Federal Reserve FEDS PDFs
(www.federalreserve.gov). SSRN is never contacted (bot protection; DOIs only). Full texts are cached OUTSIDE the
repository (/home/user/aurum_data/academic_cache) and never committed or redistributed; the repository keeps metadata,
hashes and short verified quotes only.
"""
from __future__ import annotations

import hashlib
import json
import re
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import requests

HERE = Path(__file__).resolve().parent
CACHE = Path("/home/user/aurum_data/academic_cache")
S = requests.Session()
LOG = []

WORKS = [  # (work_id, title query, first author surname, journal DOI)
    ("W01", "Market intraday momentum", "Gao", "10.1016/j.jfineco.2018.05.009"),
    ("W02", "Hedging demand and market intraday momentum", "Baltussen", "10.1016/j.jfineco.2021.04.029"),
    ("W03", "Intraday momentum in FX markets", "Elaut", "10.1016/j.finmar.2016.09.002"),
    ("W04", "Time series momentum", "Moskowitz", "10.1016/j.jfineco.2011.11.003"),
    ("W05", "A century of evidence on trend-following investing", "Hurst", "10.3905/jpm.2017.44.1.015"),
    ("W06", "Simple technical trading rules and the stochastic properties of stock returns", "Brock", "10.1111/j.1540-6261.1992.tb04681.x"),
    ("W07", "Foundations of technical analysis", "Lo", "10.1111/0022-1082.00265"),
    ("W08", "The pre-FOMC announcement drift", "Lucca", "10.1111/jofi.12196"),
    ("W09", "How much do investors care about macroeconomic risk? Evidence from scheduled economic announcements", "Savor", "10.1017/s002210901300015x"),
    ("W10", "Can information be locked up? Informed trading ahead of macro-news announcements", "Bernile", "10.1016/j.jfineco.2015.09.012"),
    ("W11", "Risk preferences and the macroeconomic announcement premium", "Ai", "10.3982/ecta14607"),
    ("W12", "Monetary policy communication, policy slope, and the stock market", "Neuhierl", "10.1016/j.jmoneco.2019.08.005"),
    ("W13", "A tug of war: overnight versus intraday expected returns", "Lou", "10.1016/j.jfineco.2019.03.011"),
    ("W14", "Asset pricing: a tale of night and day", "Hendershott", "10.1016/j.jfineco.2020.06.006"),
    ("W15", "Return differences between trading and non-trading hours: like night and day", "Cliff", "10.2139/ssrn.1004081"),
    ("W16", "The overnight drift", "Boyarchenko", "10.1093/rfs/hhad020"),
    ("W17", "Dash for cash: monthly market impact of institutional liquidity needs", "Etula", "10.1093/rfs/hhz054"),
    ("W18", "Are seasonal anomalies real? A ninety-year perspective", "Lakonishok", "10.1093/rfs/1.4.403"),
    ("W19", "A monthly effect in stock returns", "Ariel", "10.1016/0304-405x(87)90066-3"),
    ("W20", "Volatility-managed portfolios", "Moreira", "10.1111/jofi.12513"),
    ("W21", "The impact of volatility targeting", "Harvey", "10.3905/jpm.2018.45.1.014"),
    ("W22", "A simple approximate long-memory model of realized volatility", "Corsi", "10.1093/jjfinec/nbp001"),
    ("W23", "Modeling and forecasting realized volatility", "Andersen", "10.1111/1468-0262.00418"),
    ("W24", "Expected stock returns and variance risk premia", "Bollerslev", "10.1093/rfs/hhp008"),
    ("W25", "Evaporating liquidity", "Nagel", "10.1093/rfs/hhs066"),
    ("W26", "The price impact of order book events", "Cont", "10.1093/jjfinec/nbt003"),
    ("W27", "When do stop-loss rules stop losses?", "Kaminski", "10.1016/j.finmar.2013.07.001"),
]


def get(url, **kw):
    for k in range(3):
        try:
            r = S.get(url, timeout=60, **kw)
            time.sleep(1.5 if "crossref" in url else 3.1)
            LOG.append(dict(url=r.url[:200], status=r.status_code))
            return r
        except requests.RequestException as e:
            LOG.append(dict(url=url[:200], status=type(e).__name__))
            time.sleep(4)
    return None


def norm(t):
    return re.sub(r"[^a-z0-9 ]", "", re.sub(r"<[^>]+>", "", t or "").lower()).strip()


def crossref_versions(title, author):
    r = get("https://api.crossref.org/works", params={"query.bibliographic": title, "query.author": author, "rows": 15,
                                                       "select": "DOI,title,author,container-title,issued,type,abstract,link,license,publisher"})
    out = []
    if r is None or r.status_code != 200:
        return out
    key = norm(title)[:28]
    for it in r.json()["message"]["items"]:
        t = norm((it.get("title") or [""])[0])
        surn = [norm(a.get("family")) for a in it.get("author", [])]
        if key[:20] in t and any(norm(author)[:5] in s for s in surn):
            out.append(dict(doi=it["DOI"].lower(), title=(it.get("title") or [""])[0], type=it.get("type"),
                            venue=(it.get("container-title") or [""])[0], year=(it.get("issued", {}).get("date-parts") or [[None]])[0][0],
                            publisher=it.get("publisher"), has_abstract=bool(it.get("abstract")), abstract=it.get("abstract"),
                            licenses=[l.get("URL") for l in it.get("license", [])],
                            authors=[a.get("family") for a in it.get("author", [])]))
    return out


def arxiv_search(title):
    q = "ti:" + "+AND+ti:".join(w for w in norm(title).split() if len(w) > 3)[:300]
    r = get(f"https://export.arxiv.org/api/query?search_query={q}&max_results=5")
    if r is None or r.status_code != 200:
        return []
    ns = {"a": "http://www.w3.org/2005/Atom"}
    out = []
    for e in ET.fromstring(r.content).findall("a:entry", ns):
        t = e.find("a:title", ns).text
        if norm(title)[:25] in norm(t):
            out.append(dict(arxiv_id=e.find("a:id", ns).text.split("/abs/")[-1], title=" ".join(t.split()),
                            published=e.find("a:published", ns).text, updated=e.find("a:updated", ns).text,
                            abstract=" ".join(e.find("a:summary", ns).text.split()),
                            pdf=[l.get("href") for l in e.findall("a:link", ns) if l.get("title") == "pdf"]))
    return out


def fetch_pdf(url, name):
    p = CACHE / f"{name}.pdf"
    if not p.exists():
        r = get(url)
        if r is None or r.status_code != 200 or not r.content.startswith(b"%PDF"):
            return None, (r.status_code if r is not None else "ERR")
        p.write_bytes(r.content)
    import subprocess
    txt = CACHE / f"{name}.txt"
    if not txt.exists():
        subprocess.run(["pdftotext", "-layout", str(p), str(txt)], check=False)
    return dict(file=p.name, sha256=hashlib.sha256(p.read_bytes()).hexdigest(), bytes=p.stat().st_size,
                text_chars=len(txt.read_text(errors="replace")) if txt.exists() else 0, source_url=url), 200


def main():
    reg = []
    for wid, title, author, jdoi in WORKS:
        vers = crossref_versions(title, author)
        ax = arxiv_search(title)
        texts, blockers = [], []
        for v in vers:
            m = re.match(r"10\.3386/w(\d+)", v["doi"])
            if m:
                n = m.group(1)
                info, st = fetch_pdf(f"https://www.nber.org/system/files/working_papers/w{n}/w{n}.pdf", f"{wid}_nber_w{n}")
                (texts.append(dict(kind="NBER working paper", doi=v["doi"], **info)) if info else blockers.append(f"NBER w{n}: {st}"))
            if v["doi"].startswith("10.17016/feds"):
                y, num = re.match(r"10\.17016/feds\.(\d{4})\.(\d+)", v["doi"]).groups()
                url = f"https://www.federalreserve.gov/pubs/feds/{y}/{y}{int(num):02d}/{y}{int(num):02d}pap.pdf"
                info, st = fetch_pdf(url, f"{wid}_feds_{y}_{num}")
                (texts.append(dict(kind="FEDS working paper", doi=v["doi"], **info)) if info else blockers.append(f"FEDS {y}-{num}: {st} ({url})"))
        for a in ax:
            if a["pdf"]:
                info, st = fetch_pdf(a["pdf"][0].replace("http://", "https://").replace("arxiv.org", "export.arxiv.org"),
                                     f"{wid}_arxiv_{a['arxiv_id'].replace('/', '_')}")
                (texts.append(dict(kind="arXiv", arxiv_id=a["arxiv_id"], **info)) if info else blockers.append(f"arXiv {a['arxiv_id']}: {st}"))
        abstracts = [dict(source=f"crossref:{v['doi']}", text=re.sub(r"<[^>]+>", " ", v["abstract"]).strip()) for v in vers if v.get("abstract")]
        abstracts += [dict(source=f"arxiv:{a['arxiv_id']}", text=a["abstract"]) for a in ax]
        for ab in abstracts:
            ab["text"] = re.sub(r"\s+", " ", ab["text"])
        rec = dict(work_id=wid, title=title, first_author=author, journal_doi=jdoi,
                   versions=[{k: v for k, v in x.items() if k != "abstract"} for x in vers], arxiv=[{k: v for k, v in a.items() if k != "abstract"} for a in ax],
                   open_texts=texts, abstracts=abstracts, blockers=blockers,
                   journal_version_found=any(v["doi"] == jdoi.lower() for v in vers))
        reg.append(rec)
        print(wid, author, "| versions", len(vers), "| arxiv", len(ax), "| texts", [t["kind"] for t in texts], "| abstracts", len(abstracts), "| blockers", blockers, flush=True)
    (CACHE / "abstracts.json").write_text(json.dumps({r["work_id"]: r["abstracts"] for r in reg}, indent=1))
    for r in reg:                                  # abstracts can be copyrighted: keep them in the private cache only
        r["abstract_sources"] = [a["source"] for a in r.pop("abstracts")]
    json.dump(dict(works=reg, request_log=LOG), open(HERE / "paper_registry.json", "w"), indent=1)


if __name__ == "__main__":
    main()
