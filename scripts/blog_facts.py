"""Print facts from the listings for blog posts to be written from.

Every figure in a post must come from here (or from shows.json directly), so nothing is made up.
Usage: python scripts/blog_facts.py [days ahead, default 30]
"""
import json
import re
import sys
from collections import defaultdict
from datetime import date, timedelta

import build_pages as bp

# Venues outside the UK that arrive through ticket feeds. Posts are about UK venues only.
UK_REGIONS = {"South & East", "North", "London", "Midlands", "Scotland", "Wales", "Northern Ireland"}
NOT_A_SHOW = re.compile(r"\b(tour of|heritage trail|backstage tour|block booking|workshop|gift voucher|membership|hospitality|parking|day ticket|exhibition|afternoon tea|community company|careers)\b", re.I)


def clean(t):
    t = re.sub(r"\s*[-–|:]?\s*(more info|tickets?|rescheduled|\(rescheduled\))\s*$", "", t.strip(), flags=re.I)
    return re.sub(r"\s+", " ", t).strip(" -–|")


def key(t):
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", clean(t).lower())).strip()


def load():
    data = json.loads((bp.ROOT / "shows.json").read_text(encoding="utf-8"))
    places = dict(data.get("places", {}))
    for k, v in bp.midlands_places().items():
        places.setdefault(k, v)
    today = date.today().isoformat()
    shows = []
    for s in data["shows"]:
        p = places.get(s["theatre"])
        if not p or p[3] not in UK_REGIONS or s["end"] < today or s.get("cancelled") or NOT_A_SHOW.search(s["title"]):
            continue
        shows.append({**s, "title": clean(s["title"]), "city": p[0], "region": p[3], "k": key(s["title"])})
    return shows, data


def venues(rows):
    """How many venues a title plays. Two listings in one town on one date are the same night listed twice."""
    first = {}
    for s in rows:
        first.setdefault((s["city"], s["start"]), s["theatre"])
    return len(set(first.values()))


def line(s):
    d = s["start"] if s["start"] == s["end"] else f"{s['start']} to {s['end']}"
    g = f" [{s['genre']}]" if s.get("genre") else ""
    return f"{s['title']}{g} | {s['theatre']}, {s['city']} ({s['region']}) | {d}{' | SOLD OUT' if s.get('soldout') else ''} | venue page /venues/{bp.slug(s['theatre'])}/"


def main():
    ahead = int(sys.argv[1]) if len(sys.argv) > 1 else 30
    shows, data = load()
    today = date.today()
    t, week, until = today.isoformat(), (today - timedelta(days=7)).isoformat(), (today + timedelta(days=ahead)).isoformat()
    newv = set(data.get("new_venues", {}))
    print(f"TODAY {t}. {len(shows)} UK listings at {len({s['theatre'] for s in shows})} venues with a known location.")
    print("Counts are listings, not tickets sold. Never call anything 'best-selling' or 'most popular'.\n")

    fresh = [s for s in shows if s.get("added", "") >= week and s["theatre"] not in newv]
    by = defaultdict(list)
    for s in shows:
        by[s["k"]].append(s)
    print(f"== ADDED IN THE LAST 7 DAYS: {len(fresh)} listings ==")
    print("-- Tours: titles with dates added this week, and how many UK venues list them in all")
    fk = defaultdict(list)
    for s in fresh:
        fk[s["k"]].append(s)
    for k, v in sorted(fk.items(), key=lambda x: (-venues(x[1]), -len(by[x[0]])))[:25]:
        print(f"{v[0]['title']}: {venues(v)} added this week, {venues(by[k])} venues in all")
        for s in v[:6]:
            print("    +", line(s))
    print("-- By region:", {r: sum(s["region"] == r for s in fresh) for r in sorted(UK_REGIONS)})
    print("-- By genre label:", dict(sorted(((g, sum((s.get('genre') or 'none') == g for s in fresh)) for g in {s.get('genre') or 'none' for s in fresh}), key=lambda x: -x[1])[:12]))

    print(f"\n== ON BETWEEN TODAY AND {until} ==")
    near = [s for s in shows if s["start"] <= until]
    c = defaultdict(set)
    for s in near:
        c[(s["theatre"], s["city"], s["region"])].add(s["k"])
    print("-- Busiest venues (different titles on in the period)")
    for (v, ci, r), n in sorted(c.items(), key=lambda x: -len(x[1]))[:25]:
        print(f"{len(n)}  {v}, {ci} ({r}) /venues/{bp.slug(v)}/")
    cc = defaultdict(set)
    for s in near:
        cc[s["city"]].add((s["k"], s["theatre"]))
    print("-- Busiest towns and cities:", [(k, len(v)) for k, v in sorted(cc.items(), key=lambda x: -len(x[1]))[:20]])

    print("\n== BIGGEST TOURS (different UK venues still to come) ==")
    for k, v in sorted(by.items(), key=lambda x: -venues(x[1]))[:30]:
        print(f"{venues(v)}  {v[0]['title']} [{v[0].get('genre') or '-'}] {min(s['start'] for s in v)} to {max(s['end'] for s in v)}")

    print("\nFor one title, city or venue: python scripts/blog_facts.py --find WORDS")


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--find":
        q = " ".join(sys.argv[2:]).lower()
        for s in sorted(load()[0], key=lambda s: s["start"]):
            if q in f"{s['title']} {s['theatre']} {s['city']} {s['region']} {s.get('genre') or ''}".lower():
                print(line(s))
    else:
        main()
