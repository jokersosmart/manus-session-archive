#!/usr/bin/env python3
import re, sys

def load(slug):
    out = []
    with open(f"/home/ubuntu/research/tree_{slug}.txt", encoding="utf-8", errors="replace") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) == 2:
                out.append(tuple(parts))
    return out

def show(slug, pattern, limit=80, exclude=r"\.repos/|node_modules"):
    t = load(slug)
    rx = re.compile(pattern, re.I)
    ex = re.compile(exclude) if exclude else None
    hits = [p for k, p in t if rx.search(p) and (not ex or not ex.search(p))]
    print(f"--- {slug} / {pattern} ({len(hits)} hits) ---")
    for h in hits[:limit]:
        print("  ", h)
    print()

if __name__ == "__main__":
    slug = sys.argv[1]
    for pat in sys.argv[2:]:
        show(slug, pat)
