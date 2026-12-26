#!/usr/bin/env python3
"""yx-amazon-audience: search Amazon's ready-made audience segments (English catalog).

Usage:
  python3 search.py dog "pet owner"         any word matches
  python3 search.py 仿真树 搬家              Chinese keywords also work (see --dict)
  python3 search.py --all movers month      every word must match
  python3 search.py --type lifestyle dog    only one type: in-market / interest / lifestyle / life-event
  python3 search.py --cats                  list categories with counts
  python3 search.py --dict                  list built-in Chinese keyword mappings
  python3 search.py --limit 40 coffee       rows to show (default 40, max 200)

Keywords may be English or Chinese. Chinese words are expanded to one or more
English phrases before matching, and the expansion is printed so you can check it.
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

# Chinese keyword -> English phrases (one-to-many; any hit counts as a match)
ZH = {
    "仿真树": ["artificial tree"],
    "仿真绿植": ["artificial plants", "artificial greenery"],
    "仿真植物": ["artificial plants", "artificial greenery"],
    "仿真花": ["artificial flowers"],
    "绿植": ["greenery", "plants"],
    "植物": ["plants"],
    "花草": ["plants", "flowers"],
    "花盆": ["planters", "plant container"],
    "花架": ["plant stands"],
    "园艺": ["garden", "gardening"],
    "庭院": ["patio", "garden", "outdoor"],
    "搬家": ["recent movers", "recently moved", "future movers", "moving supplies"],
    "新家": ["new home", "newly moved"],
    "买房": ["new home buyers", "predicted homeowners"],
    "有房": ["predicted homeowners"],
    "租房": ["predicted renters"],
    "家居": ["home furniture and decor", "home decor", "home decorating"],
    "装饰": ["decor", "decorating"],
    "家具": ["furniture"],
    "收纳": ["storage"],
    "厨房": ["kitchen"],
    "办公": ["home office"],
    "礼品": ["gifts"],
    "送礼": ["gift"],
    "节日": ["holiday"],
    "圣诞": ["christmas"],
    "婚礼": ["wedding", "getting married"],
    "结婚": ["getting married"],
    "宠物": ["pets", "pet owners"],
    "狗": ["dog"],
    "猫": ["cat"],
    "母婴": ["baby"],
    "户外": ["outdoors", "outdoor"],
    "运动": ["sports", "fitness"],
    "汽车": ["automotive", "vehicles"],
    "汽配": ["automotive", "vehicles"],
    "工具": ["tools"],
    "企业": ["business"],
    "卖家": ["business", "seller"],
    "科技": ["technology"],
    "美妆": ["beauty"],
    "健康": ["health"],
}

CJK = re.compile(r"[\u4e00-\u9fff]")


def load():
    rows = []
    for path in sorted(glob.glob(os.path.join(DATA, "*.tsv"))):
        with open(path, encoding="utf-8", newline="") as f:
            rows.extend(csv.DictReader(f, delimiter="\t"))
    return rows


def expand(word):
    """Expand a Chinese keyword into English phrases; English passes through."""
    w = word.strip()
    if not CJK.search(w):
        return [w.lower()], False
    phrases = []
    for k, vals in ZH.items():
        if k in w:
            for v in vals:
                if v not in phrases:
                    phrases.append(v)
    if phrases:
        return phrases, True
    return [w.lower()], True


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
        for k in sorted(ZH):
            print(f"{k}\t{' / '.join(ZH[k])}")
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
    any_zh = False
    for w in words:
        phrases, is_zh = expand(w)
        any_zh = any_zh or is_zh
        # 整词匹配，允许复数：避免 "movers" 命中 "Stain Removers" 这类假匹配
        group = [re.compile(r"(?<!\w)" + r"\s+".join(map(re.escape, p.split())) + r"(?:s|es)?(?!\w)")
                 for p in phrases]
        groups.append(group)
        if is_zh:
            print(f"[中文] {w} -> {' / '.join(phrases)}")

    # 中文多词默认按「同时满足」处理，更符合"租房的办公人群"这种说法
    if any_zh and not need_all:
        need_all = True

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
