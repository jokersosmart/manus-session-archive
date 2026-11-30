#!/usr/bin/env bash
NAMES=(
  "t3code"
  "VIctory"
  "Claude-BugHunter"
  "orca"
  "ARTEX"
  "rea"
  "xcl"
  "dsh-our-free-model-backup"
  "firecrawl"
  "google-qr-sms-helper"
)
for n in "${NAMES[@]}"; do
  gh api "repos/jokersosmart/$n" --jq '"\(.name)|fork=\(.fork)|parent=\(.parent.full_name // "none")|\(.html_url)"' 2>/dev/null || echo "$n|MISSING"
done
