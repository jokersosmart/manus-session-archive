#!/usr/bin/env bash
set -uo pipefail
mkdir -p /home/ubuntu/research
cd /home/ubuntu/research

for pair in "pingdotgg/t3code:t3code" "stablyai/orca:orca"; do
  repo="${pair%%:*}"
  slug="${pair##*:}"
  echo "=== $repo ==="
  gh api "repos/$repo/git/trees/main?recursive=1" --jq '.tree[] | "\(.type)\t\(.path)"' > "tree_${slug}.txt" 2>&1
  wc -l "tree_${slug}.txt"
  gh api "repos/$repo" --jq '"branch=\(.default_branch) size=\(.size)KB lang=\(.language) license=\(.license.spdx_id) pushed=\(.pushed_at)"'
done
