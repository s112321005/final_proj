# TripNote Wiki 異動日誌（log.md）

> Append-only 時間軸紀錄。每筆以 `## [YYYY-MM-DD] <op> | <標題>` 開頭，便於檢索。

## [2026-12-21] migrate | 自 TripNote 內建 KNOWLEDGE_BASE 分離初始化
- 建立 `AGENT.md`、`scripts/sync_wiki.py`、`raw/`、`wiki/` 與 `data/wiki.json` 架構。
- 遷移 4 個城市（東京、京都、大阪、台北）至 `wiki/cities/`。
- 遷移 32 筆景點／美食（東京 14、京都 7、大阪 6、台北 5）至 `wiki/spots/`。
- 備註：`tokyo-teamlab` 使用擴充標籤 `數位藝術`，已在 `wiki/index.md` 與 `AGENT.md` 註記。

## [2026-12-21] ingest | 新增日本旅遊行前準備模組骨架（Compile-not-RAG）
- 新增 `wiki/rules/`：`japan-entry.md`、`aviation-luggage.md`（標記 `status: needs-check`，未預填未經查證的過期法規）。
- 新增 `wiki/packing/`：`base-essentials.md`、`retrospective.md`。
- 新增 `wiki/packing/seasons/`：`spring.md`、`summer.md`、`autumn.md`、`winter.md`。
- 新增 `wiki/packing/regions/`：`hokkaido-snow.md`、`urban-walking.md`。
- 更新 `AGENT.md`（記錄 GitHub Pages 目標網址 `https://s112321005.github.io/final_proj/` 與行前模組規範）、`wiki/index.md` 與 `scripts/sync_wiki.py` 連結／欄位檢查。

## [2026-12-21] sync | 整合行前準備 Wiki 動態建議至 index.html
- 擴充 `scripts/sync_wiki.py` 將 `wiki/rules/` 與 `wiki/packing/` 編譯進 `data/wiki.json` 的 `guides` 欄位（含 `sections`、`checklistItems`、`links`，version 1.1）。
- 更新 `index.html`：於「行前準備」頁新增動態 Wiki 彈性建議區塊（推薦組合／法規／基礎必帶／季節自動偵測與切換／區域多選疊加／經驗回顧），支援 `[[wikilinks]]` 雙向跳轉與一鍵加入出發前清單。
- 前端零硬編碼：後續僅需修改 `wiki/`、執行 `python scripts/sync_wiki.py` 並 push 至 GitHub Pages 即可自動更新。
