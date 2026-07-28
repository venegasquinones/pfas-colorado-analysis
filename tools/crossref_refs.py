# -*- coding: utf-8 -*-
"""Fetch authoritative metadata for all verified DOIs directly from Crossref and
build a clean author-date reference list + DOI->citation-token map."""
import json, urllib.request, urllib.parse, re, time, html
from collections import defaultdict

def unesc(s):
    return html.unescape(s or "").strip()

import pathlib
BASE = str(pathlib.Path(__file__).resolve().parents[1])
refs = json.load(open(BASE + "/outputs/verified_references.json", encoding="utf-8"))
dois = [r["doi"].strip().lower() for r in refs]
theme_by_doi = {r["doi"].strip().lower(): r.get("theme") for r in refs}

HDR = {"User-Agent": "PFAS-CO-manuscript/1.0 (mailto:hector.venegasquinones@mines.edu)"}

def fetch(doi):
    url = f"https://api.crossref.org/works/{urllib.parse.quote(doi)}?mailto=hector.venegasquinones@mines.edu"
    req = urllib.request.Request(url, headers=HDR)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)["message"]

def initials(given):
    if not given:
        return ""
    parts = re.split(r"[\s\.\-]+", given.strip())
    out = []
    for p in parts:
        if p:
            out.append(p[0].upper() + ".")
    return "".join(out)

def fmt_authors(msg):
    auth = msg.get("author", []) or []
    names = []
    for a in auth:
        fam = (a.get("family") or a.get("name") or "").strip()
        if fam == "Hunter Anderson":          # R. Hunter Anderson -> cite as Anderson
            fam = "Anderson"
        giv = initials(a.get("given", ""))
        names.append((fam, f"{fam}, {giv}".strip().rstrip(",") if giv else fam))
    return names

def year_of(msg):
    for k in ("published-print", "published-online", "issued", "published"):
        d = msg.get(k, {})
        parts = d.get("date-parts", [[None]])
        if parts and parts[0] and parts[0][0]:
            return int(parts[0][0])
    return None

recs = []
for doi in dois:
    try:
        msg = fetch(doi)
    except Exception as e:
        print("FETCH FAIL", doi, e)
        # fallback to agent data
        src = next(r for r in refs if r["doi"].strip().lower() == doi)
        recs.append(dict(authors=src["authors"], surnames=[src["authors"].split(",")[0]],
                         n=3, title=src["title"], journal=src["journal"],
                         year=src.get("year"), vol=src.get("volume", ""),
                         pages=src.get("pages", ""), doi=doi, theme=theme_by_doi[doi]))
        continue
    names = fmt_authors(msg)
    surnames = [n[0] for n in names]
    authors_str = ", ".join(n[1] for n in names)
    title = unesc((msg.get("title") or [""])[0]).rstrip(".")
    journal = unesc((msg.get("container-title") or [""])[0])
    vol = (msg.get("volume") or "").strip()
    pages = (msg.get("page") or msg.get("article-number") or "").strip()
    recs.append(dict(authors=authors_str, surnames=surnames, n=len(names),
                     title=title, journal=journal, year=year_of(msg),
                     vol=vol, pages=pages, doi=doi, theme=theme_by_doi[doi]))

def base_token(surnames, n):
    if n == 1: return surnames[0]
    if n == 2: return f"{surnames[0]} and {surnames[1]}"
    return f"{surnames[0]} et al."

for x in recs:
    x["base"] = base_token(x["surnames"], x["n"])
    x["sort"] = (x["surnames"][0] if x["surnames"] else "zzz").lower()

recs.sort(key=lambda x: (x["sort"], x["year"] or 0))

# disambiguate identical (base, year)
groups = defaultdict(list)
for x in recs:
    groups[(x["base"], x["year"])].append(x)
for g in groups.values():
    if len(g) > 1:
        for i, x in enumerate(g):
            x["year_disp"] = f"{x['year']}{chr(97+i)}"
    else:
        g[0]["year_disp"] = str(g[0]["year"])
for x in recs:
    x["token"] = f"({x['base']}, {x['year_disp']})"

def fmt(x):
    s = f"{x['authors']}, {x['year_disp']}. {x['title']}. {x['journal']}"
    if x["vol"]: s += f" {x['vol']}"
    if x["pages"]: s += f", {x['pages']}"
    s += f". https://doi.org/{x['doi']}"
    return s

reflist = "\n\n".join(fmt(x) for x in recs)
open(BASE + "/outputs/reference_list_final.md", "w", encoding="utf-8").write(reflist)

tokmap = {x["doi"]: {"token": x["token"], "base": x["base"],
                     "year": x["year_disp"], "theme": x["theme"]} for x in recs}
json.dump(tokmap, open(BASE + "/outputs/citation_tokens.json", "w", encoding="utf-8"),
          indent=1, ensure_ascii=False)

print("Fetched & formatted", len(recs), "references")
by_theme = defaultdict(list)
for x in recs: by_theme[x["theme"]].append(x["token"])
for t, toks in sorted(by_theme.items()):
    print(f"\n[{t}]"); [print("  ", tk) for tk in toks]
