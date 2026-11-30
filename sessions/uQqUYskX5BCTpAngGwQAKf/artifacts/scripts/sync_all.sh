#!/usr/bin/env bash
set -uo pipefail
OWNER="jokersosmart"
REPOS="t3code VIctory Claude-BugHunter orca ARTEX rea xcl dsh-our-free-model-backup firecrawl google-qr-sms-helper"

for r in $REPOS; do
  echo "=== $r ==="
  gh api -X POST "repos/$OWNER/$r/merge-upstream" -f branch=main 2>&1 | tr -d '\n' | head -c 400
  echo
done
