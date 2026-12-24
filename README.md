# AI產業風暴觀察

網頁：https://fredtsai64.github.io/ai-industry-storm/

研究參考，不構成投資建議。

## 更新流程（2026-12-24 起）

1. 每晚 19:30，Mac 上的 Codex 依 `AGENTS.md` 搜集、分析並修改 `src/` 原稿，推到 `codex/<日期>` 分支（`codex/run_daily.sh`）。
2. 每晚 21:13，Claude 排程用 `tools/check.py` 重跑檢查、抽查來源與數字，通過後發布到 Claude 網頁，合併到 main 並用 `tools/build_pages.py` 產生根目錄的 GitHub Pages 檔案。
3. 根目錄的 `index.html`、`impact.html` 是自動產生的，請改 `src/`。

Mac 設定步驟見 `codex/SETUP.md`。
