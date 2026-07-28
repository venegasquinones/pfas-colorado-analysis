# -*- coding: utf-8 -*-
"""
refs_tandf_harvardB.py
Rebuild the reference list in Taylor & Francis Reference Style V (Harvard B):

    Author, A.A. and Author, B., Year. Title of article. Title of Journal, Vol (issue), pages.

Metadata (including issue numbers and full journal titles) is fetched fresh from
Crossref so that nothing is invented. Page ranges use an en dash, journal titles
are italicised (markdown *...*), and the final author is joined with "and".
"""
import json, re, html, urllib.request, urllib.parse
from collections import defaultdict

import pathlib
BASE = str(pathlib.Path(__file__).resolve().parents[1])
HDR = {"User-Agent": "PFAS-CO-manuscript/2.0 (mailto:hector.venegasquinones@mines.edu)"}

refs = json.load(open(BASE + "/outputs/verified_references.json", encoding="utf-8"))
dois = [r["doi"].strip().lower() for r in refs]
theme = {r["doi"].strip().lower(): r.get("theme") for r in refs}
# methods references added later
for d in ("10.1111/j.1538-4632.1992.tb00261.x", "10.1111/j.1538-4632.1995.tb00912.x"):
    if d not in dois:
        dois.append(d); theme[d] = "methods"

def unesc(s): return html.unescape(s or "").strip()

def fetch(doi):
    url = f"https://api.crossref.org/works/{urllib.parse.quote(doi)}?mailto=hector.venegasquinones@mines.edu"
    with urllib.request.urlopen(urllib.request.Request(url, headers=HDR), timeout=30) as r:
        return json.load(r)["message"]

def initials(given):
    if not given: return ""
    return "".join(p[0].upper() + "." for p in re.split(r"[\s\.\-]+", given.strip()) if p)

def year_of(m):
    for k in ("published-print", "published-online", "issued", "published"):
        dp = m.get(k, {}).get("date-parts", [[None]])
        if dp and dp[0] and dp[0][0]: return int(dp[0][0])
    return None

def fmt_pages(p):
    """Page range with an en dash (guideline 2g: en dash, not hyphen)."""
    if not p: return ""
    return p.replace("--", "\u2013").replace("-", "\u2013")

recs = []
for doi in dois:
    m = fetch(doi)
    auth = m.get("author", []) or []
    names = []
    for a in auth:
        fam = (a.get("family") or a.get("name") or "").strip()
        if fam == "Hunter Anderson": fam = "Anderson"
        giv = initials(a.get("given", ""))
        names.append(f"{fam}, {giv}".rstrip(", ") if giv else fam)
    # Harvard B: join final author with "and"
    if len(names) == 0:   astr = ""
    elif len(names) == 1: astr = names[0]
    else:                 astr = ", ".join(names[:-1]) + " and " + names[-1]
    surnames = [(a.get("family") or a.get("name") or "").replace("Hunter Anderson", "Anderson") for a in auth]
    recs.append(dict(
        doi=doi, authors=astr, surnames=surnames, n=len(auth),
        title=unesc((m.get("title") or [""])[0]).rstrip("."),
        journal=unesc((m.get("container-title") or [""])[0]),
        year=year_of(m),
        vol=(m.get("volume") or "").strip(),
        issue=(m.get("issue") or "").strip(),
        pages=fmt_pages((m.get("page") or "").strip()),
        artno=(m.get("article-number") or "").strip(),
        theme=theme.get(doi),
    ))
    print(f"  fetched {doi}  vol={recs[-1]['vol']!r} issue={recs[-1]['issue']!r} pages={recs[-1]['pages']!r}")

def base_token(sn, n):
    if n == 1: return sn[0]
    if n == 2: return f"{sn[0]} and {sn[1]}"
    return f"{sn[0]} et al."

for x in recs:
    x["base"] = base_token(x["surnames"], x["n"]) if x["surnames"] else "Anon."
    x["sort"] = (x["surnames"][0] if x["surnames"] else "zzz").lower()
recs.sort(key=lambda x: (x["sort"], x["year"] or 0))

groups = defaultdict(list)
for x in recs: groups[(x["base"], x["year"])].append(x)
for g in groups.values():
    if len(g) > 1:
        for i, x in enumerate(g): x["year_disp"] = f"{x['year']}{chr(97+i)}"
    else:
        g[0]["year_disp"] = str(g[0]["year"])
for x in recs: x["token"] = f"({x['base']}, {x['year_disp']})"

def fmt(x):
    """Author, A.A. and Author, B., Year. Title. *Journal*, Vol (issue), pages."""
    s = f"{x['authors']}, {x['year_disp']}. {x['title']}. *{x['journal']}*"
    if x["vol"]:
        s += f", {x['vol']}"
        if x["issue"]: s += f" ({x['issue']})"
    loc = x["pages"] or x["artno"]
    if loc: s += f", {loc}"
    s += f". doi:{x['doi']}."
    return s

open(BASE + "/outputs/reference_list_tandf.md", "w", encoding="utf-8").write(
    "\n\n".join(fmt(x) for x in recs))
json.dump({x["doi"]: {"token": x["token"], "base": x["base"], "year": x["year_disp"],
                      "theme": x["theme"]} for x in recs},
          open(BASE + "/outputs/citation_tokens.json", "w", encoding="utf-8"),
          indent=1, ensure_ascii=False)
print(f"\nWrote {len(recs)} references in T&F Harvard B style.")
print("with issue numbers:", sum(1 for x in recs if x['issue']))
