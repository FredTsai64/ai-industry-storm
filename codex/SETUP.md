# 在 Mac 上設定 Codex 每晚更新

只要做一次。在 Mac 的「終端機」依序貼上：

```zsh
# 1. 安裝 Codex CLI 並用 ChatGPT 帳號登入（跳出瀏覽器時按允許）
brew install codex || npm install -g @openai/codex
codex login

# 2. 讓 Mac 能推送到 GitHub（已登入過可跳過）
brew install gh
gh auth login

# 3. 取得專案（放在家目錄，Codex 專用，不要和現有備份資料夾共用）
gh repo clone FredTsai64/ai-industry-storm ~/ai-industry-storm-codex

# 4. 先手動跑一次，確認沒問題（約 10～30 分鐘）
~/ai-industry-storm-codex/codex/run_daily.sh
tail -40 ~/Library/Logs/ai-storm-codex/$(date +%F).log

# 5. 設成每晚 19:30 自動執行（Mac 睡眠時錯過的話，醒來後會補跑）
cp ~/ai-industry-storm-codex/codex/com.fredtsai64.ai-storm-codex.plist ~/Library/LaunchAgents/
launchctl load ~/Library/LaunchAgents/com.fredtsai64.ai-storm-codex.plist
```

- 執行紀錄：`~/Library/Logs/ai-storm-codex/<日期>.log`
- 停用：`launchctl unload ~/Library/LaunchAgents/com.fredtsai64.ai-storm-codex.plist`
- Codex 讀取 `~/StockData/01_raw/market.db` 取得台股收盤價（只讀）。
- 每晚 21:13 Claude 會檢查 `codex/<日期>` 分支，通過後才發布到網頁與 GitHub Pages。
