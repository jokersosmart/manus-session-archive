#!/usr/bin/env bash
TARGETS=(
  "pingdotgg/t3code"
  "Marvisak/VIctory"
  "elementalsouls/Claude-BugHunter"
  "BaaRai/ARTEX"
  "xcl-dev/xcl"
  "Curvity/dsh-our-free-model-backup"
  "havenicec/google-qr-sms-helper"
)

for r in "${TARGETS[@]}"; do
  name="${r##*/}"
  echo ">>> forking $r"
  out=$(gh repo fork "$r" --clone=false 2>&1)
  echo "$out"
  echo "---"
done
echo "ALL DONE"
