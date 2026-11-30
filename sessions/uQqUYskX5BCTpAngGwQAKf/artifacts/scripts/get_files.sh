#!/usr/bin/env bash
set -uo pipefail
mkdir -p /home/ubuntu/research/raw
cd /home/ubuntu/research/raw

fetch() {
  repo="$1"; path="$2"; out="$3"
  code=$(curl -sSL -w "%{http_code}" -o "$out" "https://raw.githubusercontent.com/$repo/main/$path")
  echo "$code  $repo/$path -> $out ($(wc -c < "$out") bytes)"
}

fetch pingdotgg/t3code "docs/user/telemetry.md" "t3_telemetry.md"
fetch pingdotgg/t3code "docs/internals/08_product-analytics.md" "t3_analytics.md"
fetch pingdotgg/t3code "docs/user/managed-policy.md" "t3_managed_policy.md"
fetch pingdotgg/t3code "README.md" "t3_README.md"
fetch pingdotgg/t3code "apps/server/src/telemetry/AnalyticsService.ts" "t3_AnalyticsService.ts"

fetch stablyai/orca "docs/site/content/docs/telemetry.mdx" "orca_telemetry.mdx"
fetch stablyai/orca "docs/site/content/docs/settings.mdx" "orca_settings.mdx"
fetch stablyai/orca "docs/site/content/docs/model/orca-yaml.mdx" "orca_yaml.mdx"
fetch stablyai/orca "src/main/telemetry/consent.ts" "orca_consent.ts"
fetch stablyai/orca "README.md" "orca_README.md"
