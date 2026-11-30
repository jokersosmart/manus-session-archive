#!/usr/bin/env python3
import json, subprocess
import re


def clean(s: str) -> str:
    """Strip terminal OSC/CSI noise that the PTY injects into captured stdout."""
    s = re.sub(r"\x1b\][^\x07\x1b]*(\x07|\x1b\\)", "", s)
    s = re.sub(r"\x1b\[[0-9;?]*[a-zA-Z]", "", s)
    i = s.find("{")
    return s[i:] if i >= 0 else s

NAMES = ["t3code", "VIctory", "Claude-BugHunter", "orca", "ARTEX", "rea", "xcl",
         "dsh-our-free-model-backup", "firecrawl", "google-qr-sms-helper"]

rows = []
for n in NAMES:
    r = subprocess.run(["gh", "api", f"repos/jokersosmart/{n}"], capture_output=True, text=True)
    if r.returncode != 0 or not r.stdout.strip():
        print(f"[warn] {n}: rc={r.returncode} err={r.stderr.strip()[:120]!r}", flush=True)
        rows.append((n, "ERR", "", "", ""))
        continue
    d = json.loads(clean(r.stdout))
    p = d.get("parent") or {}
    rows.append((d["name"], d["default_branch"], p.get("full_name", "-"),
                 p.get("default_branch", "-"), str(p.get("archived", "-"))))

print(f"{'repo':32} {'branch':8} {'upstream':40} {'up_branch':10} archived")
for r in rows:
    print(f"{r[0]:32} {r[1]:8} {r[2]:40} {r[3]:10} {r[4]}")
