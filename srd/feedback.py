from collections import defaultdict


def themes(feedback, customers):
    """Group what customers say by tag, most mentioned first, so the product team gets a clear list."""
    count = defaultdict(int)
    who = defaultdict(set)
    for f in feedback:
        count[f["tag"]] += 1
        who[f["tag"]].add(customers[f["customer_id"]]["name"])
    ordered = sorted(count, key=lambda t: (-count[t], t))
    return [(t, count[t], sorted(who[t])) for t in ordered]
