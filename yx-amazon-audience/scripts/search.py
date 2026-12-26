#!/usr/bin/env python3
"""yx-amazon-audience: search Amazon's ready-made audience segments (US marketplace).

Usage:
  python3 search.py dog "pet owner"         any word matches
  python3 search.py --all plant stand       every word must match
  python3 search.py --type lifestyle dog    only one type: in-market / interest / lifestyle / life-event
  python3 search.py --cats                  list categories with counts
  python3 search.py --limit 40 coffee       rows to show (default 40, max 200)
  python3 search.py --dict                  list buyer-word -> catalog-word mappings

Catalog terms are Amazon's category language, not buyer search terms: the table
says "Artificial Plants & Greenery", not "faux plant". Common buyer words are
expanded to the catalog word before matching, and any expansion is printed.

Output: type | category | name | description | daily_reach
daily_reach is only for comparing sizes; it is not the total audience size.
License: CC BY-NC 4.0, by 公众号「于新」. Attribution required, no commercial resale.
"""
import csv
import glob
import os
import re
import sys

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
MAX = 200

# Buyer words (what shoppers type) -> catalog words (how Amazon names the segment).
# Add your own pairs here as you learn which wording the catalog uses.
SYN = {
    "faux": ["artificial"],
    "fake": ["artificial"],
    "faux plant": ["artificial"],
    "fake plant": ["artificial"],
    "fake tree": ["artificial tree"],
    "faux tree": ["artificial tree"],
    "houseplant": ["plants"],
    "house plant": ["plants"],
    "floor plant": ["plants"],
    "indoor plant": ["plants"],
    "pot": ["planters"],
    "planter": ["planters"],
    "plant stand": ["plant stands"],
    "mover": ["movers"],
    "moving": ["movers", "moving supplies"],
    "renter": ["renters"],
    "homeowner": ["homeowners"],
    "office": ["home office"],
}


def load():
    rows = []
    for path in sorted(glob.glob(os.path.join(DATA, "*.tsv"))):
        with open(path, encoding="utf-8", newline="") as f:
            rows.extend(csv.DictReader(f, delimiter="\t"))
    return rows


def expand(word):
    """Return (phrases, expanded_from) for one query word."""
    w = " ".join(word.strip().lower().split())
    extra = SYN.get(w)
    if extra:
        return [w] + [e for e in extra if e != w], w
    return [w], None


def main(argv):
    need_all, limit, only_type, words, cats, show_dict = False, 40, None, [], False, False
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--all":
            need_all = True
        elif a == "--limit":
            i += 1
            limit = min(int(argv[i]), MAX)
        elif a == "--type":
            i += 1
            only_type = argv[i].lower().replace("-", " ").replace("_", " ")
        elif a == "--cats":
            cats = True
        elif a == "--dict":
            show_dict = True
        else:
            words.append(a)
        i += 1

    if show_dict:
        for k in sorted(SYN):
            print(f"{k}\t{' / '.join(SYN[k])}")
        return

    rows = load()
    if cats:
        count = {}
        for r in rows:
            k = (r["type"], r["category"])
            count[k] = count.get(k, 0) + 1
        for (t, c), n in sorted(count.items(), key=lambda x: (x[0][0], -x[1])):
            print(f"{t}\t{c}\t{n}")
        return
    if not words:
        print(__doc__)
        return

    groups = []
    for w in words:
        phrases, src = expand(w)
        if src:
            print(f"[expand] {src} -> {' / '.join(phrases)}")
        # whole-word match, plural tolerated: keeps "movers" from hitting "Removers"
        groups.append([
            re.compile(r"(?<!\w)" + r"\s+".join(map(re.escape, p.split())) + r"(?:s|es)?(?!\w)")
            for p in phrases
        ])

    hits = []
    for r in rows:
        if only_type and only_type not in r["type"].lower().replace("-", " "):
            continue
        text = " ".join(r.values()).lower()
        oks = [any(p.search(text) for p in g) for g in groups]
        ok = all(oks) if need_all else any(oks)
        if ok:
            hits.append(r)
    hits.sort(key=lambda r: -int(r.get("daily_reach") or 0))
    print(f"{len(hits)} matched, showing top {min(limit, len(hits))} by daily_reach.")
    for r in hits[:limit]:
        print(" | ".join([r["type"], r["category"], r["name"], r["description"], r["daily_reach"]]))


if __name__ == "__main__":
    main(sys.argv[1:])
