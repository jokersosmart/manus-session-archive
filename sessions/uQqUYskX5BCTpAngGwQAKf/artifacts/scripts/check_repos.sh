#!/usr/bin/env bash
REPOS=(
  "pingdotgg/t3code"
  "Marvisak/VIctory"
  "elementalsouls/Claude-BugHunter"
  "stablyai/orca"
  "BaaRai/ARTEX"
  "morluto/rea"
  "xcl-dev/xcl"
  "Ebony-Vinyl/dsh-our-free-model"
  "firecrawl/firecrawl"
  "havenicec/google-qr-sms-helper"
)

for r in "${REPOS[@]}"; do
  info=$(gh api "repos/$r" --jq '"\(.stargazers_count)|\(.full_name)|\(.fork)|\(.size)|\(.description // "" | .[0:100])"' 2>/dev/null)
  if [ -z "$info" ]; then
    echo "MISSING|$r"
    continue
  fi
  name="${r##*/}"
  mine=$(gh api "repos/jokersosmart/$name" --jq '.fork' 2>/dev/null || echo "no-repo")
  echo "$info|mine_fork=$mine"
done
