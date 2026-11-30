#!/usr/bin/env bash
# 從 02-sync-forks.yml 抽出 run: 區塊，用真實 API 跑一次
set -uo pipefail
cd /home/ubuntu/deliverables

/home/ubuntu/.venv/bin/python - <<'PY'
import yaml, pathlib
d = yaml.safe_load(open('/home/ubuntu/deliverables/02-sync-forks.yml'))
script = d['jobs']['sync']['steps'][0]['run']
pathlib.Path('/home/ubuntu/research/extracted_sync.sh').write_text(script)
print(f"extracted {len(script.splitlines())} lines")
PY

export GH_TOKEN="$(gh auth token)"
export OWNER="jokersosmart"
export ALL_REPOS="t3code VIctory Claude-BugHunter orca ARTEX rea xcl dsh-our-free-model-backup firecrawl google-qr-sms-helper"
export GITHUB_STEP_SUMMARY="/home/ubuntu/research/test_summary.md"
: > "$GITHUB_STEP_SUMMARY"

echo "########## RUN 1: report-only, all ##########"
INPUT="" MODE="report-only" FORCE="" bash /home/ubuntu/research/extracted_sync.sh
echo "rc=$?"

echo
echo "########## SUMMARY FILE ##########"
cat "$GITHUB_STEP_SUMMARY"
