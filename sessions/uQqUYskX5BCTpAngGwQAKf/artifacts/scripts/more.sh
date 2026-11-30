#!/usr/bin/env bash
set -uo pipefail
cd /home/ubuntu/research
echo "===== T3 paths containing settings.json / state dir ====="
python3 filter_tree.py t3code "settings\.json|state-dir|stateDir|paths\.ts$" 2>&1 | head -40
echo
echo "===== T3 docs/user diagnostics + t3-json ====="
python3 filter_tree.py t3code "^docs/user/(diagnostics|t3-json|install|faq|background-service)\.md$" 2>&1 | head -20
