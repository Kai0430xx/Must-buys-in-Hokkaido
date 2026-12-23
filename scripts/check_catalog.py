"""Run after collection and before publication. Never discard ambiguous matches."""
import json
from difflib import SequenceMatcher
from itertools import combinations

from fetch_and_merge import DATA, CATEGORIES, compact, identify, identity, merge


def check(items, meta):
    ids, posts, names = set(), set(), set()
    for row in items:
        if row.get("sample"):
            continue
        for uid in [row["id"], *row.get("previous_ids", [])]:
            if uid in ids:
                raise ValueError(f"Repeated ID: {uid}")
            ids.add(uid)
        key = identity(row)
        if key in names or not key[0] or row["category"] not in CATEGORIES:
            raise ValueError(f"Duplicate or invalid record: {row['id']}")
        names.add(key)
        links = {identify(url) for url in row["source_links"]}
        if (None in links or not links or len(links) != len(row["source_links"])
                or len(links) != row["mention_count"]
                or sorted({p for p, _ in links}) != sorted(row["platforms"])
                or row["first_seen"] > row["last_seen"]):
            raise ValueError(f"Invalid post count, platforms or dates: {row['id']}")
        posts.update(links)
    if len(posts) != meta["total_posts"] or merge(items, [], None) != items:
        raise ValueError("Inconsistent metadata or unstable series merge")
    print(f"Verified {len(names)} entries and {len(posts)} unique posts")


def candidates(items):
    for a, b in combinations(items, 2):
        x, y = sorted([compact(a["item_name"]), compact(b["item_name"])], key=len)
        if len(x) < 3 or len(x) < len(y) * .45:
            continue
        # Reviewed brand and restaurant overview cards are distinct from individual products.
        if x in ("snows", "幸運小丑漢堡") and y.startswith(x) and y != x:
            continue
        if x.startswith("seicomarthotchef") and y.startswith("seicomarthotchef"):
            x, y = x.removeprefix("seicomarthotchef"), y.removeprefix("seicomarthotchef")
        if x in y or SequenceMatcher(None, x, y).ratio() >= .8:
            yield a["item_name"], b["item_name"]


if __name__ == "__main__":
    items = json.loads((DATA / "items.json").read_text())
    check(items, json.loads((DATA / "meta.json").read_text()))
    for left, right in candidates(items):
        pair = f"{left} / {right}".replace("%", "%25").replace("\n", " ").replace("\r", " ")
        print(f"::warning title=相似名稱待核對::{pair}")
