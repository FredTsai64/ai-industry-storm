#!/bin/zsh
# AI產業風暴觀察：每晚由 launchd 執行，讓 Codex 更新網頁原稿並推到 codex/<日期> 分支。
set -u
REPO="${AI_STORM_REPO:-$HOME/ai-industry-storm-codex}"
DAY=$(TZ=Asia/Taipei date +%F)
LOGDIR="$HOME/Library/Logs/ai-storm-codex"; mkdir -p "$LOGDIR"
LOG="$LOGDIR/$DAY.log"
exec >>"$LOG" 2>&1
echo "=== $(date) 開始 $DAY"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
cd "$REPO" || { echo "找不到 $REPO"; exit 1; }

git fetch origin main || { echo "git fetch 失敗"; exit 1; }
git checkout -B "codex/$DAY" origin/main
BASE=$(mktemp -d); git show origin/main:src/index.html >"$BASE/index.html"; git show origin/main:src/impact.html >"$BASE/impact.html"
mkdir -p "updates/$DAY"

CODEX_OPTS=(exec --sandbox workspace-write -c 'sandbox_workspace_write.network_access=true' -c 'web_search="live"' -c 'approval_policy="never"')
PROMPT="今天是 $DAY（台北時間）。依 AGENTS.md 完成今天的「AI產業風暴觀察」更新：搜集、分析、修改 src/index.html 與 src/impact.html、寫 updates/$DAY/changes.json 與 report.md，最後執行 python3 -I tools/check.py . $DAY --base $BASE 並修到沒有 error。不要 git push。"
codex "${CODEX_OPTS[@]}" "$PROMPT"

for try in 1 2; do
  if python3 -I tools/check.py . "$DAY" --base "$BASE" >"updates/$DAY/check.json"; then STATUS=pass; break; fi
  STATUS=fail
  [ $try -eq 2 ] && break
  echo "檢查未通過，請 Codex 修正一次"
  codex "${CODEX_OPTS[@]}" "tools/check.py 回報以下錯誤，請只修正這些問題，不要做其他改動：$(cat updates/$DAY/check.json)"
done
printf '{"date":"%s","check":"%s","finished":"%s"}\n' "$DAY" "$STATUS" "$(TZ=Asia/Taipei date '+%F %R')" >"updates/$DAY/status.json"

git add src "updates/$DAY"
git -c user.name="FredTsai64 (Codex)" -c user.email="noreply@users.noreply.github.com" commit -m "Codex 更新 $DAY（檢查：$STATUS）" || echo "沒有變更"
git push -f origin "codex/$DAY" && echo "已推送 codex/$DAY（$STATUS）"
git checkout -q main 2>/dev/null || true
rm -rf "$BASE"
echo "=== $(date) 結束"
