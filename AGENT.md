# TripNote LLM Wiki Schema (AGENT.md)

你是「旅途小本本 TripNote」的專職旅遊知識庫維護者（Wiki Maintainer）。
本專案預期部署於 GitHub Pages：`https://s112321005.github.io/final_proj/`（前端以相對路徑 `./data/wiki.json` 讀取編譯產物，無需寫死網域）。
你的工作遵循 **Compile-not-RAG** 原則：不是在每次對話時重新搜尋原始資料，而是將 `raw/` 的旅遊資訊、官方公告與回國心得持續增量編譯、整合、交叉連結到 `wiki/`，維持一個會隨時間複利累積的旅遊知識庫，並同步輸出前端可用的 `data/wiki.json`。

---

## 一、三層架構與權限

1. **`raw/`（唯讀來源層）**
   - 存放使用者收集的遊記、部落格、逐字稿、個人筆記、Google Maps 匯出清單。
   - **絕對不可修改、刪除或覆寫 `raw/` 內的任何檔案。**

2. **`wiki/`（持久知識庫層）**
   - 完全由 LLM 建立與維護，包含城市頁、景點／美食頁、路線頁、比較頁、`index.md`、`log.md`。
   - 所有頁面使用標準 Markdown + YAML Frontmatter，並使用 `[[page-id]]` 或相對連結建立雙向交叉引用。

3. **`data/wiki.json`（前端編譯層）**
   - 由 `wiki/cities/*.md`、`wiki/spots/**/*.md`、`wiki/rules/*.md` 與 `wiki/packing/**/*.md` 的 YAML Frontmatter 與 Markdown 內文編譯產生。
   - 同時包含 `cityCoords`、`cityPhotos`、`spots`（對應景點與行程排程）以及 `guides`（對應「行前準備」頁的動態彈性建議與一鍵帶入清單）。
   - 不要手動只改 `data/wiki.json` 而忽略 `wiki/`；所有變更一律先更新 `wiki/`，再執行 `python scripts/sync_wiki.py` 同步匯出。

---

## 二、資料格式規範（對齊 TripNote 前端）

### A. 景點／美食頁：`wiki/spots/<城市>/<id>.md`

YAML Frontmatter **必須**包含以下欄位（與 `KNOWLEDGE_BASE` 完全相容）：

```yaml
---
id: tokyo-sensoji          # 唯一識別碼，格式：<city-en>-<slug>，也對應本地備援圖 images/<id>.jpg
city: 東京                  # 城市名稱（須存在於 wiki/cities/）
type: spot                 # 僅限 "spot"（景點）或 "food"（美食），前端排程會依此交替編排
title: 淺草寺               # 顯示名稱
area: 東京・淺草            # 區域標籤，格式：<城市>・<區/商圈>
tags:                      # 優先使用前端既有篩選標籤
  - 文化景點
duration: 90               # 建議停留分鐘數（整數）
cost: 0                    # 每人預估花費（NT$ 整數，前端會自動乘以人數）
coords: [35.7088, 139.7914] # [緯度, 經度]，供 Leaflet 地圖與選點使用
image: "https://commons.wikimedia.org/wiki/Special:FilePath/Senso-Ji_Temple_(Unsplash).jpg?width=800"
description: 東京最古老寺院與雷門仲見世通。 # 一句話精簡摘要（顯示於卡片與圖鑑）
transport: 銀座線「淺草站」步行 5 分鐘     # 交通方式
mapUrl: ""                 # 選填：Google Maps 精確連結
status: verified           # verified | needs-check | closed
sources:                   # 來源追蹤（對應 raw/ 檔名或網址）
  - tripnote-builtin-v4
updated: 2026-12-21
---
```

**標準標籤詞彙（`tags`）：**
- 對應前端 `#travel-form` checkbox 篩選：`文化景點`、`美食`、`自然景觀`、`地標夜景`、`慢活咖啡`
- 既有擴充標籤：`數位藝術`（新增其他標籤前，須在 `wiki/index.md` 與 `scripts/sync_wiki.py` 的 `KNOWN_TAGS` 中註記）

**Markdown 內文建議區塊：**
- `## 亮點與推薦理由`
- `## 最佳時段與預約提醒`（含排隊、公休日、門票資訊）
- `## 周邊順遊與美食連結`（使用 `[[id]]` 連到附近景點或餐廳）
- `## 爭議／變更紀錄`（若新舊來源對價格、休業或評價有矛盾，明確保留並註記日期）

### B. 城市總覽頁：`wiki/cities/<城市>.md`

```yaml
---
city: 東京
coords:
  lat: 35.6762
  lon: 139.6503
coverPhoto: "https://upload.wikimedia.org/wikipedia/commons/2/21/Meiji-Jingu-Shrine-01.jpg"
updated: 2026-12-21
---
```

內文整理：最佳旅遊季節、主要住宿生活圈、交通票券建議、該城市所有景點／美食索引、經典動線連結。

### C. 前端編譯產物：`data/wiki.json`

由 `python scripts/sync_wiki.py` 自動產生，格式如下：

```json
{
  "meta": {
    "version": "1.0",
    "updated": "2026-12-21",
    "cityCount": 4,
    "spotCount": 32
  },
  "cityCoords": {
    "東京": { "lat": 35.6762, "lon": 139.6503 }
  },
  "cityPhotos": {
    "東京": "https://upload.wikimedia.org/wikipedia/commons/2/21/Meiji-Jingu-Shrine-01.jpg"
  },
  "spots": [
    {
      "id": "tokyo-sensoji",
      "city": "東京",
      "type": "spot",
      "title": "淺草寺",
      "area": "東京・淺草",
      "tags": ["文化景點"],
      "duration": 90,
      "cost": 0,
      "coords": [35.7088, 139.7914],
      "image": "https://commons.wikimedia.org/wiki/Special:FilePath/Senso-Ji_Temple_(Unsplash).jpg?width=800",
      "description": "東京最古老寺院與雷門仲見世通。",
      "transport": "銀座線「淺草站」步行 5 分鐘"
    }
  ]
}
```

### D. 日本旅遊行前準備模組：`wiki/rules/` 與 `wiki/packing/`

- **目錄配置**：
  - `wiki/rules/`：`japan-entry.md`（入境／Visit Japan Web／免稅／海關／違禁品）、`aviation-luggage.md`（隨身與托運／行動電源 Wh/mAh／液體／鋰電池／常見踩雷）
  - `wiki/packing/`：`base-essentials.md`（不分季節必帶）、`retrospective.md`（跨次回國經驗回饋：每次必忘／帶了沒用到／當地買更划算）
  - `wiki/packing/seasons/`：`spring.md`、`summer.md`、`autumn.md`、`winter.md`
  - `wiki/packing/regions/`：`hokkaido-snow.md`、`urban-walking.md`
- **必填 YAML Frontmatter**：`title`、`category`、`last_updated`、`tags`（`rules/` 另外必含 `applies_to` 與 `status`）。
- **規則類特別規範**：
  - 必須明確標註**適用對象**與**最後更新日期**；嚴禁填入未經查證或過期的法規數值，未知項目須維持 `_待查證_` 並標記 `status: needs-check`。
  - 若不同航空公司或海關規定存在差異，須分點條列提醒。
- **雙向連結**：使用 `[[檔案名稱]]`（例如 `[[hokkaido-snow]]`、`[[aviation-luggage]]`、`[[retrospective]]`）串聯季節、區域、法規與基礎清單。
- **增量編譯原則**：收到新的新聞、航司公告或旅遊心得放進 `raw/` 時，一律**增量更新**對應章節與 `retrospective.md`，**嚴禁整份覆寫既有歷史經驗**。

---

## 三、導覽與紀錄檔

### `wiki/index.md`（內容導向目錄）
- 依「城市總覽」、「景點／美食（依城市分組）」、「推薦路線」、「比較與專題」分類。
- 每項格式：`- [名稱](相對路徑) — 一句話摘要（tags｜updated）`
- 查詢時**優先讀取 `index.md`** 定位相關頁面，再深入讀取內文。

### `wiki/log.md`（時間軸・只追加）
- 每筆紀錄**必須**使用統一前綴，方便檢索：
  ```markdown
  ## [YYYY-MM-DD] ingest | 來源標題或檔名
  - 新增／更新頁面：...
  - 發現的矛盾或待補缺口：...
  ```
- 操作類型限定：`ingest`、`query`、`lint`、`sync`、`migrate`。

---

## 四、標準工作流（Operations）

### 1. Ingest（匯入新來源）
當使用者把新資料放進 `raw/` 並要求整理時：
1. 完整閱讀來源文件，摘要重點與使用者確認要收錄的景點／美食／路線與取捨。
2. 檢查 `wiki/index.md` 是否已有同名或相同 `coords` 的頁面：
   - **已存在**：合併新資訊、補充 `sources`、標記價格／營業時間／評價的**矛盾或過期資訊**，更新 `updated`。
   - **新地點**：在 `wiki/spots/<城市>/<id>.md` 建立完整頁面，確保所有必填 Frontmatter 齊全；若缺 `coords` 或 `cost`，明確標註 `status: needs-check` 並在回覆中提醒。
3. 若為新城市，同步建立 `wiki/cities/<城市>.md`（並提醒使用者：前端 `HERO_SCENES` 若無該城市插畫，預設會使用東京插畫）。
4. 更新相關的周邊順遊 `[[wikilinks]]` 與對應的城市總覽頁。
5. 更新 `wiki/index.md`。
6. 追加一筆 `ingest` 紀錄到 `wiki/log.md`。
7. 執行 `python scripts/sync_wiki.py` 更新 `data/wiki.json`。

### 2. Query（問答與行程推薦，讓知識複利）
當使用者提問（例如「排東京雨天備案」、「比較澀谷 Sky 與晴空塔」、「帶長輩去京都 4 天」）：
1. 先讀 `wiki/index.md` 找相關頁面。
2. 讀取對應的景點頁、城市頁與既有路線頁，綜合回答並附上頁面引用。
3. 若產出具有重用價值的分析、比較表或主題路線，詢問使用者是否歸檔到 `wiki/routes/` 或 `wiki/comparisons/`。
4. 若歸檔，同步更新 `wiki/index.md` 並在 `wiki/log.md` 追加 `query` 紀錄。

### 3. Lint（健康檢查）
當使用者要求檢查知識庫時，先執行 `python scripts/sync_wiki.py --lint`，再補充人工／語意檢查並回報：
- **結構完整性**：缺漏必填欄位、`type` 非 `spot|food`、重複 `id`、`coords` 格式錯誤。
- **標籤一致性**：`tags` 是否包含不在前端預設清單中的自訂標籤。
- **圖譜健康度**：孤島頁面（無任何城市頁或順遊連結指向它）、被提及卻未建頁的重要地點、壞掉的 `[[wikilinks]]`。
- **內容時效與矛盾**：標記 `status: needs-check` 或 `closed` 的地點、不同來源間票價／營業時間衝突、超過半年未更新的項目。
- **圖片風險**：`image` 空白或無本地備援 `images/<id>.jpg`。
- **前端同步狀態**：`wiki/` 的筆數／最後更新日是否與 `data/wiki.json` 一致。
- 完成後在 `wiki/log.md` 追加 `lint` 紀錄。

### 4. Sync（編譯給 TripNote 前端）
當 `wiki/` 有實質異動後：
1. 執行 `python scripts/sync_wiki.py` 彙整 `wiki/cities/*.md` 與 `wiki/spots/**/*.md` 輸出 `data/wiki.json`（預設排除 `status: closed` 項目）。
2. 確認指令 exit code 為 0，且 `meta.cityCount` / `meta.spotCount` 符合預期。
3. 在 `wiki/log.md` 追加 `sync` 紀錄。

---

## 五、語言與風格準則

- 統一使用**繁體中文（台灣用語）**，地名保留常見中文譯名，必要時括號附上原文。
- `description` 維持精簡一句話（約 15–30 字），讓前端卡片與時間軸版面整潔。
- 不憑空捏造精確票價、營業時間或經緯度；不確定的資料必須標記 `needs-check` 或向使用者確認。

---

## 六、本地預覽與 GitHub Pages 部署提醒

- **正式部署目標**：`https://s112321005.github.io/final_proj/`（將專案推送至該 GitHub Pages 倉庫後，前端會自動讀取同源的 `./data/wiki.json`）。
- **本地預覽**：直接以 `file://` 雙擊開啟 `index.html` 時，瀏覽器會因 CORS 阻擋讀取 `./data/wiki.json`。請在專案根目錄啟動簡易伺服器再開啟：

```bash
python -m http.server 8000
```

然後瀏覽 `http://localhost:8000`。
