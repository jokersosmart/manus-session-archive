set -uo pipefail

if [ -n "${INPUT// /}" ]; then
  list="${INPUT//,/ }"
else
  list="$ALL_REPOS"
fi

{
  echo "## Fork 同步結果（$(date -u '+%Y-%m-%d %H:%M UTC')）"
  echo ""
  echo "| Repo | 結果 | 說明 |"
  echo "|---|---|---|"
} >> "$GITHUB_STEP_SUMMARY"

problems=0
synced=0

for repo in $list; do
  full="$OWNER/$repo"
  result=""
  detail=""

  branch=$(gh api "repos/$full" --jq '.default_branch' 2>/dev/null) || {
    echo "| $repo | error | repo 讀取失敗（不存在或 PAT 無權限） |" >> "$GITHUB_STEP_SUMMARY"
    echo "::error::$full 讀取失敗"
    problems=$((problems + 1))
    continue
  }

  parent=$(gh api "repos/$full" --jq '.parent.full_name // empty' 2>/dev/null || echo "")

  if [ -z "$parent" ]; then
    result="skipped"
    detail="不是 fork，沒有上游"
  else
    fork_sha=$(gh api "repos/$full/commits/$branch" --jq .sha 2>/dev/null || echo "")
    up_sha=$(gh api "repos/$parent/commits/$branch" --jq .sha 2>/dev/null || echo "")

    if [ -z "$fork_sha" ] || [ -z "$up_sha" ]; then
      result="error"
      detail="讀不到分支 HEAD（fork 或上游）"
      problems=$((problems + 1))
    else
      # compare 的 base=上游、head=fork：
      #   identical → 完全一致
      #   ahead     → fork 有額外提交、但沒有落後
      #   behind    → fork 落後（可快轉）
      #   diverged  → 雙方各有新提交
      cmp=$(gh api "repos/$full/compare/${up_sha}...${fork_sha}" --jq '.status' 2>/dev/null || echo "unknown")

      case "$cmp" in
        identical)
          result="up-to-date"
          detail="已最新（${fork_sha:0:7}）"
          ;;

        ahead)
          result="ahead"
          detail="fork 有額外提交，未落後上游（沒有東西可同步）"
          ;;

        diverged)
          if [ "$FORCE" = "true" ] && [ "$MODE" != "report-only" ]; then
            tmp=$(mktemp -d)
            git clone --quiet "https://x-access-token:$GH_TOKEN@github.com/$full.git" "$tmp"
            git -C "$tmp" remote add upstream "https://github.com/$parent.git"
            git -C "$tmp" fetch --quiet upstream "$branch"
            git -C "$tmp" checkout --quiet "$branch"
            git -C "$tmp" reset --hard "upstream/$branch"
            if git -C "$tmp" push --quiet --force-with-lease origin "$branch"; then
              result="force-reset"
              detail="分歧，已重置到 ${up_sha:0:7}（fork 上的提交已丟棄）"
              synced=$((synced + 1))
            else
              result="error"
              detail="硬重置推送失敗"
              problems=$((problems + 1))
            fi
            rm -rf "$tmp"
          else
            result="diverged"
            detail="雙方各有新提交，需人工處理（或啟用 force）"
            problems=$((problems + 1))
          fi
          ;;

        behind)
          if [ "$MODE" = "report-only" ]; then
            result="behind"
            detail="落後（本地 ${fork_sha:0:7} → 上游 ${up_sha:0:7}）"
          else
            resp=$(gh api -X POST "repos/$full/merge-upstream" -f branch="$branch" 2>&1) || true
            case "$resp" in
              *'"fast-forward"'*)
                result="synced"
                detail="快轉到 ${up_sha:0:7}"
                synced=$((synced + 1))
                ;;
              *)
                result="error"
                detail=$(printf '%s' "$resp" | tr '\n' ' ' | sed -n 's/.*"message": *"\([^"]*\)".*/\1/p' | cut -c1-140)
                [ -z "$detail" ] && detail="merge-upstream 未回傳 fast-forward"
                problems=$((problems + 1))
                ;;
            esac
          fi
          ;;

        *)
          result="error"
          detail="compare 無法判定（$cmp）"
          problems=$((problems + 1))
          ;;
      esac
    fi
  fi

  echo "| $repo | $result | $detail |" >> "$GITHUB_STEP_SUMMARY"
  echo "$repo → $result：$detail"
done

{
  echo ""
  echo "本次更新 **$synced** 個，需要處理 **$problems** 個。"
} >> "$GITHUB_STEP_SUMMARY"

if [ "$problems" -gt 0 ]; then
  echo "::warning::$problems 個 repo 需要人工處理，詳見 Summary"
fi
