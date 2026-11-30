NAMES="t3code VIctory Claude-BugHunter orca ARTEX rea xcl dsh-our-free-model-backup firecrawl google-qr-sms-helper"
for n in $NAMES; do
  gh api "repos/jokersosmart/$n" --jq '"\(.name)|\(.default_branch)|\(.parent.full_name)|\(.parent.default_branch)|\(.parent.archived)" 2>/dev/null
done
