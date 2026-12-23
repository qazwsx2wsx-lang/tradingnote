# tradingnote 現況（STATUS.md）

## 必讀簡介（2026-12-23，行情與每日選股提交）

- `remove-positions-tab` 本次提交涵蓋個股及即時看盤共用行情服務、單股監控多開、夜盤分鐘走勢及每日選股四項條件，篩選 2026-12-22 結果為 65 檔。
- 旁邊 `../esun` 的行情與分時成交量功能另存於該 repository 的 `main` 提交，該 repository 尚未設定遠端。
- 提交前重跑 TradingNote 59、esun 後端 60、前端 28 項測試，全部通過。尚未實盤驗證，需重新啟動兩個程式；第二至第四階段見 `docs/LIVE_MARKET_REFACTOR.md`。最新 Git 狀態以 `git status` 為準。

## 必讀簡介（2026-12-23，每日選股收盤站上月線）

- 每日選股新增第四項必要條件，收盤價 > MA20。現行四項為 5 日線上彎、量比 > 1、MA20 > MA240、收盤價 > MA20。
- 正式資料已重跑 2026-12-22，母體 1,995 檔，收盤站上月線 1,134 檔，四項全通過 65 檔。13 項選股及量價法人測試、Python 語法檢查通過。
- 原分支 `remove-positions-tab @ e53e7e4` 的既有與本輪變更均未提交，重新啟動 TradingNote 可看到新條件。

## 必讀簡介（2026-12-23，每日選股新增月線年線條件）

- 每日選股三項條件為 5 日線上彎、增量比 > 1、20 日均線 > 240 日均線，須全部通過。年線資料不足或兩線相等不入選。新增條件後最新一天會重新篩選，歷史結果保留並標示舊條件。
- 已用正式 `data/history.db` 重跑 2026-12-22 結果。母體 1,995 檔，月線年線多頭排列 313 檔，全部通過 77 檔，39 檔年線資料不足。相關 13 項測試及 Qt 離屏選股區塊驗證通過。
- 原分支 `remove-positions-tab @ e53e7e4`，本輪與既有變更均未提交。重新啟動 TradingNote 可載入新條件。

## 必讀簡介（2026-12-23，即時看盤成交量）

- 即時看盤內嵌的 `../esun` 分時圖已整合價格線與下方分鐘成交量柱，共用台北時間軸及近五日保存資料，股票及期權日／夜盤均適用。
- esun 後端 60、前端 28 項及 JS 語法檢查通過，尚未實盤／實際內嵌網頁驗證。需重啟 esun 並重新載入 TradingNote。兩邊既有與本輪異動均未提交，本輪 TradingNote 僅交接文件異動。

## 2026-12-22 即時行情重構第一階段

- esun 共用 `app/market_data.py`，網頁與個股介面統一價格、日期、成交時間和數量解析。分時圖選股及重連改用一次歷史查詢，台北時間顯示，期權以 08:00 分組。TradingNote 本階段只有文件異動。
- esun 後端 59、前端 23、TradingNote 46 項通過。未實盤驗證或量測多窗效能。重啟 esun 並重新載入內嵌頁套用。
- 原分支 `remove-positions-tab @ e53e7e4` 仍保留未提交改動。本機 `review/market-phase1` 分開保存前次工作與第一階段。

## 必讀簡介（2026-12-22，單股監控多開）
- **功能**：「單股監控」入口或即時看盤的監控按鈕每次開新視窗；各視窗有獨立 monitor ID，商品／門檻／紀錄開關不互相覆蓋。同商品共用 esun 上游訂閱，關閉其中一個不會中斷其他視窗；關窗停止探測與載入並移出視窗集合。
- **後端／驗證**：`../esun` 同步改為多監控與 WebSocket 定向路由；斷線保留 30 秒供同 ID 重連，逾時釋放。esun 後端 53 項、前端 20 項，TradingNote 視窗相關 8 項與 JS 語法檢查通過，尚未實盤／真實雙 WebEngine 視窗驗證。需重啟兩個程式，兩邊本輪及既有異動均未提交。


## 必讀簡介（2026-12-22，夜盤分鐘線）
- **即時看盤夜盤**：旁邊 `../esun` 已新增期權日／夜盤分別補抓並保存 1 分 K；背景補抓同步推送走勢圖，夜盤輪詢價使用來源時間接線，近 5 日保留跨午夜完整區段。舊資料庫自動新增時段欄位、原有資料保留；個別時段失敗分別回退。
- **驗證與限制**：esun 後端 46 項、前端 17 項及 JS 語法檢查通過，尚未實盤驗證，需重啟 esun 與 TradingNote。只補玉山日內 API 仍可提供的資料；收盤最後一根需保持運行到補抓完成。本輪 TradingNote 僅交接文件異動，esun 既有異動與本輪功能均未提交。


## 必讀簡介（2026-12-22，統一 esun 行情介面）
- **行情入口**：個股視窗改用 esun `/api/stock/{ticker}`，一次讀取標準報價及分鐘線；預設與內嵌看盤共用 localhost:8000。`TRADINGNOTE_ESUN_URL` 統一覆蓋網址，舊 `TRADINGNOTE_INTRADAY_URL` 若仍指向 8010 需移除或改指向 esun。設定頁「登入連線」和看盤頁啟動同一份 esun，個股查詢不再依賴 intraday-screener。
- **行為**：原生圖表仍每 30 秒刷新。自選股讀同一份串流狀態，非自選股用 REST 短快取且不加入自選；成交量標準化為股。報價失敗仍可顯示已存分鐘，快取日期與模擬環境標記保留。esun SQLite 新增市場／商品類型 metadata 表以正確換算已存資料，原分鐘紀錄不刪除。
- **驗證與 Git**：TradingNote 45 項、esun 後端 37 項、前端 14 項通過，共 96 項。尚未實盤驗證，需重啟 esun 與 TradingNote。TradingNote 分支 `remove-positions-tab`、esun 分支 `main`，本輪程式與文件均尚未提交；esun HEAD 仍為 `58ccd13`。

## 必讀簡介（2026-12-22，esun Git 與分鐘線保存）
- **Git 現況**：TradingNote 仍在 `remove-positions-tab`，本輪僅交接文件未提交。旁邊 esun 已建立獨立 Git `main`，基準 `0b5dee8`、分鐘保存功能 `58ccd13`，工作目錄乾淨，尚未設定遠端。實際設定、憑證、SDK 安裝包、自選股及行情資料都未納入 Git。
- **分鐘線保存**：esun 把玉山回傳的分鐘 OHLCV 存到 `data/minutes.sqlite3`；啟動後及約每分鐘補抓自選股，查詢分鐘 API 也會保存。同分鐘更新、舊日期保留；近 5 日圖可讀回早盤。查詢失敗回傳已存資料並顯示日期。詳細交接見 `../esun/STATUS.md`。
- **驗證／套用**：後端 27 項、前端 14 項及 JS 語法檢查通過，尚未實盤驗證。重啟 esun 與 TradingNote 套用；要收齊收盤最後一根，需運行到收盤後完成補抓。歷史缺漏交易日及期貨夜盤尚未新增補抓。

## 前次交接（2026-12-22，建立 esun Git 前）
- **分時線先補齊早盤再接即時**：`../esun` 選股時並行讀取本機近 5 日紀錄及玉山當日 1 分 K，按來源時間合併、去重，再接即時報價；載入中的推播不會被舊資料覆蓋。WebSocket 重連也補線。API 失敗提示並保留本機與即時資料。前端累計 13 項、後端 17 項測試通過，尚未實盤驗證；需重啟 esun 與 TradingNote 套用。改動仍在非 Git 的 esun，TradingNote 只有交接文件異動。
- **即時看盤當日 K 棒**：已改 `../esun/app/market_feed.py`、`../esun/static/app.js`，選股先合併最新報價，之後每筆報價更新當日開高低收、累計量與 MA5/20/60。使用來源交易日／台北時間，不把昨天報價補成今天；缺交易日或新棒缺開盤價時不捏造。需重啟 esun 看盤程式並重新載入內嵌頁（重啟 TradingNote 即可）。前端 7 項、後端 16 項測試通過，尚未在真實盤中驗證。
- **目前未 commit**：本輪 TradingNote 僅更新 `STATUS.md`、`CHANGELOG.md`。功能與新增測試在旁邊的 esun，該目錄未納入 TradingNote Git。
- **Git 交接**：本輪將單股異常監控獨立視窗、入口、網址模式與測試一併提交至 `remove-positions-tab`。目前 TradingNote 的既有異動全部納入本輪提交；`../esun` 不在本 repo，未包含於提交。
- **驗證**：看盤相關 6 項測試通過。另 1 項本機 HTTP 探測測試在沙盒內無法綁定 socket；取得權限重跑後卡在本機主機名稱解析，已中止，未完成驗證。實際盤中與雙視窗操作仍待確認。

## 必讀簡介（2026-12-21）
- **分時走勢保留近 5 日**：即時看盤的分時走勢讀 `../esun/data/watch_quotes` 已記下的即時價。未滿 5 個有紀錄的日期就全部畫上；出現第 6 個日期才丟掉最早那天。同一秒只留最後一筆。看盤程式要重開才會提供 `/api/intraday-history/{symbol}`。
- **單股異常監控改為獨立視窗**：左側「單股監控」，或「即時看盤」上的「單股異常監控」，會另開視窗。視窗載入看盤頁的 `#tick`，只顯示逐筆與疑似標記。即時看盤頁只留自選股，不再用同一頁切換。視窗關掉再打開會重連，後端仍在監控時會把明細交回。

## 必讀簡介（2026-12-18）
- **自選股即時價紀錄與切換不重置**：自選股每一筆即時價寫到 `../esun/data/watch_quotes/日期/代號.jsonl`，背景寫檔。即時看盤切「自選股／單股明細」只改網址 hash，不重載頁面。同一檔再按監控、或畫面重連，會把還在記憶體裡的明細交回，不清空。看盤程式要重開才會開始記價與保留監控。

## 必讀簡介（2026-12-16）
- **即時看盤列表股價（改在旁邊的 esun，esun 不是 git repo，沒有跟著這次提交）**：自選股列表停住，是因為玉山盤中推播的事件名稱是 `data`，`../esun/app/market_feed.py` 先前只收 `snapshot`／`aggregates`。現在 `data`（頻道 aggregates）會併入該列並推給列表。右側五檔、成交明細本來就另外輪詢，所以一直會動。看盤程式要重開才會吃到這次修改。測試：`../esun` 的 `tests/test_market_feed_quotes.py` 3 項通過。TradingNote 這次提交的是左側「即時看盤」嵌入頁。

## 必讀簡介（2026-12-15）
- **興櫃頁（本輪提交）**：左側導覽「興櫃」自己抓漲跌和查詢（`tradingnote_esb.py`）。現價用最後成交價，沒有成交用均價，漲跌相對前一日均價。點標題欄依該欄排序，再點一次顛倒方向；數字預設由大到小，名稱和代號預設由小到大。估算市值＝實收資本額 ÷ 面額 − 特別股股數，再乘現價；無面額不估。不進個股查詢、產業名冊、全市場行情快照。名冊或快取裡若還有先前寫入的興櫃列，讀取時清掉。
- **生技醫療頁（已 commit `1328a91`）**：左側導覽在「個股查詢」後面多一頁「生技醫療」。範圍是官方產業「生技醫療業」加上價值鏈「製藥／醫療器材／食品生技／再生醫療」，同一檔可出現在多組；依目前 `concepts.json` 去重 214 檔。不包含「體驗科技／醫療」。雙擊沿用個股詳細視窗。行情跟「個股查詢」同一份名冊一起更新。
- 盤中登入、即時看盤嵌入頁、量價法人選股跟興櫃頁同一輪提交。見下一節。

## 必讀簡介（2026-12-14）
- **盤中登入按鈕（本輪提交）**：「設定」頁最上方「即時報價」有連線燈號與「登入連線」（`ui/intraday_session.py`）。連不到 `../intraday-screener` 時按鈕可按，按下打開 macOS 終端機執行該程式的 `main.py`。TradingNote 仍不讀取、不儲存玉山密碼。個股視窗的即時價／分時走勢仍是 2026-12-13 那套（見下一節）。**未做**：沒有真的按按鈕完成一次登入。

## 必讀簡介（2026-12-13）
- **Claude（2026-12-13，個股視窗線圖整合盤中資料，分支 `remove-positions-tab`，已 commit `2181c30`）**：
  user 要「把看線圖整合盤中資料」，選了「即時 K 棒＋分時走勢都要」「資料向盤中選股程式拿」。
  - 盤中資料來源是旁邊另一個專案 `../intraday-screener`（登入玉山、每 30 秒抓全市場快照，提供
    `/api/quote/{代號}`、`/api/candles/{代號}`）。TradingNote 只打本機 HTTP（`tradingnote_intraday.py`，
    網址在 `tradingnote_api_config.INTRADAY_SERVER_URL`），不登入玉山；沒開那支程式時顯示「盤中資料未連線」，其他照常。
  - 個股視窗：「技術分析（日線）｜分時走勢（今天）」分頁、每 30 秒更新、hero 顯示即時價；完整籌碼面板多一個
    「分時走勢」分頁（共 11 頁），歷史股價／技術分析／資料比較都接上今天的「盤中」棒。
  - 這次 commit 的檔案：新增 `tradingnote_intraday.py`、`ui/charts/intraday.py`、`test_tradingnote_intraday.py`；
    修改 `tradingnote_api_config.py`、`ui/charts/detail.py`、`ui/dialogs/stock_detail.py`、`test_stock_charts.py`、
    `README.md`、`CHANGELOG.md`、本檔。
  - 測試 228 項，只有既有的 `test_tradingnote_flow_gui` 那 1 項失敗。玉山分時 K 線格式已在 2026-12-13 用真的玉山連線實測
    （2330 的 12/11 分時，量加總＝全日量）。**還沒在真的盤中（交易時段）開 TradingNote 點過**。細節見 CHANGELOG 2026-12-13。

## 前一輪（2026-12-10，傍晚）
- **Claude（2026-12-10，「資料比較」分頁改版：從「只能選 2 條、單位不同切雙軸」變成
  「任意勾選多條疊在同一張圖，全部換算成相對起點漲跌%」，分支 `remove-positions-tab`，
  已 commit `40ad99b`）**：user 說「雙資料比較刪除 變成把所有資料新增或是刪除 在同一個圖表上／考慮
  排版閱讀容易度」。用 `AskUserQuestion` 確認排版做法：多條序列單位差很多（元／股／張／%／
  指標原始值）時，全部換算成「以該序列自己第一筆資料為基準的漲跌%」疊在同一個 Y 軸上
  （user 選的選項，不是硬維持原始數字切多軸）。

  **改法**：`ui/stock_charts.py` 的 `ComparisonWidget` 整個重寫——拿掉原本「資料 A／資料 B」
  兩個 `QComboBox`＋單位不同就切右軸（`pg.ViewBox`）的做法，改成左側一個可勾選的分類樹
  （`QTreeWidget`，分類＝不可勾選的父節點、序列＝可勾選的子節點，沿用跟「個股」分頁一樣的
  分類樹 UI 慣例），右側一張圖；`set_sources(sources)` 的外部介面、`catalog` 字典格式（key 是
  "分類／名稱"）都不變，`DetailChartPanel._build_comparison_tab` 完全不用改。勾選任意數量的
  序列都疊到同一張圖，每條都以**自己第一筆資料**換算成漲跌%（不是用全部序列裡最早的日期當
  共同基準，因為不同序列的起始日本來就可能不一樣），第一筆資料剛好是 0 或整段沒資料就跳過
  不畫（除以 0 沒意義，不硬畫）。圖例與點擊查值都用 key（"分類／名稱"）當顯示名稱，不是裸
  `name`——不同分類常常剛好同名（例如「三大法人累計」跟「法人分別累計」都有「外資」），同時
  勾選兩個的話裸名稱會分不出是哪一條；線的顏色則仍用裸 `name` 查 `series_color()`（含
  `ENTITY_COLORS`），外資／投信／自營商這些固定實體跨圖表維持同一個顏色。換股票／資料重新
  整理時呼叫 `set_sources()`：同一個 key 在新資料裡還在的話維持原本勾選狀態，不會清空重選。
  分頁名稱「雙資料比較」→「資料比較」（已經不是「雙」了），全專案（含 `ui/charts/detail.py`
  的分頁 label、docstring、`test_stock_charts.py`）同步改名。

  **驗證**：`test_stock_charts.py` 把舊的雙軸相關測試整個重寫（原本測雙軸切換／圖例累積 bug
  的兩項，現在測「同時疊 3 條、各自正確換算成%」「起點是 0 就跳過不畫」「換股票維持勾選」
  「反覆勾選取消圖例不累積」）；`python -m unittest discover` 全套 218 項測試通過，跟改動前
  同一項失敗無關；`tools/bench_chart_loading.py`（直接呼叫 `ComparisonWidget.set_sources()`
  的效能基準腳本）照跑沒壞；手動在 `DetailChartPanel` 灌假資料、`grab()` 存截圖確認：分類樹
  展開後看得到打勾狀態、同時勾 4 條不同單位的序列（股價／三大法人／融資融券／VPT）疊在一張
  圖上、圖例跟軸標籤都正確（軸標籤「漲跌幅%（各自以第一筆資料為基準）」）。全專案
  `py_compile` 通過。**未做**：顏色分配還是沿用既有 `series_color()`（`ENTITY_COLORS`＋
  `SERIES_PALETTE` 依序分配），同時勾選很多條、剛好有兩條都落在 `SERIES_PALETTE`同一個索引
  時顏色會重複（這次手動截圖就遇到一次「外資」跟「融資餘額」撞成同一個藍色）——這是
  `series_color()` 本身既有的限制（見下方已知缺口的 `_category_color()` 撞色說明，同一類
  問題），沒有另外做防撞色的新機制。已詢問 user 並 commit 這輪改動。

## 前一輪（2026-12-10，下午）
- **Claude（2026-12-10，「歷史股價」圖加 K線／趨勢線切換，分支 `remove-positions-tab`，
  已 commit）**：承接前一輪 K 線可行性調查，user 說「全部的線圖可以選擇K線或是趨勢線」。先用
  一個 subagent 確認過：全專案只有 `ui/charts/detail.py` 的 `_populate_price_chart`（「歷史
  股價」那張圖，`DetailChartPanel` 第一個分頁）畫的是股票自己的 OHLC 價格線，其餘 7 張明細圖
  （三大法人／法人分別／融資融券／VPT／MFI／借券賣出餘額／借券成交）都是淨買賣超／餘額／
  指標之類的單一數值序列，沒有 OHLC，K線切換只對這一張圖有意義，所以不是真的「全部」線圖都要
  改，而是這一張圖要能切。pyqtgraph 沒有內建 K 線元件，在 `ui/charts/base.py` 新增
  `CandlestickItem`（`pg.GraphicsObject` 子類，`QPicture` 一次烘焙全部 K 棒，紅漲綠跌跟專案
  既有 `COLOR_GAIN`／`COLOR_LOSS` 慣例一致，開盤＝收盤的十字線特別處理成水平線，否則方塊高度
  是 0 畫不出來）跟 `candlestick()` helper（某天 open/high/low 缺資料就跳過那天，不猜測）。
  `_populate_price_chart(chart, price_history, mode="trend")` 新增 `mode` 參數：`"trend"`
  （預設，原本行為）畫收盤價線；`"candle"` 改畫 K 線，並把 open/high/low/close 四條序列塞進
  `chart.inspect_series`，點擊查值能看到完整四個數字（原本只有收盤價）。`DetailChartPanel`
  在「歷史股價」分頁的 chart 上方加一排切換鍵（沿用資金流向頁 `flowSectionButton` 那套可勾選
  QSS，外觀跟全站其他切換鍵一致），切換只是重新 populate 同一個 StockChart，不重建 widget。

  **驗證**：`test_stock_charts.py` 新增 3 項測試（K 線畫對了顏色/位置且缺 OHLC 的日期被跳過、
  切換模式不重建 widget、`inspect_series` 給對四個數字）；`python -m unittest discover` 全套
  216 項測試，跟改動前同一項失敗（`test_full_window_four_pages_and_revision_refresh`，見前一輪，
  無關）；手動在 `DetailChartPanel` 灌假資料、`grab()` 存截圖、真的點「K線」按鈕（不是直接呼叫
  內部方法繞過 UI）目視確認切換鍵跟蠟燭圖渲染都正確（紅漲綠跌、wick 跟實體都在、按鈕高亮跟著切）。
  全專案 `py_compile` 通過。已詢問 user 並 commit 這輪改動。**未做**：K 線沒有長天期資料（目前
  FinMind 即時查詢約 150 個交易日），沒有把 OHLC 持久化進 `daily_prices`；其餘 7 張明細圖維持
  原本的折線呈現，沒有、也不打算加 K 線切換（沒有 OHLC 資料）。

## 前一輪（2026-12-10，中午）
- **Claude（2026-12-10，刪除「部位紀錄」分頁＋底下整個交易／部位資料層，已 commit，
  在獨立分支 `remove-positions-tab`〔從 `remove-weekly-journal` 分出，因為「交易週誌」
  已經在那個分支移除，不用再處理它跟部位資料的耦合〕）**：user 說「刪掉部位紀錄\n思考如何有
  K線能顯示」。先用一個 subagent 調查過依賴關係跟現有 OHLC 資料／圖表庫，確認：(a) UI 分頁
  本身乾淨可刪；(b) 底下的 `trades`／`trade_executions` 資料層被 CLI（`tradingnote.py`，
  整支程式的功能就是部位紀錄的終端機版）、`scripts/import_order_history.py`（上一輪新增的
  下單匯入腳本）、`ui/dialogs/stock_detail.py`（「個股查詢」詳細視窗的歷史股價圖會疊加使用者
  自己的買賣點）共用；(c) 目前只有收盤價，沒有存 OHLC（open/high/low），但 FinMind 技術指標
  路徑（`tradingnote_finmind.fetch_technical_history`）其實已經有完整 OHLCV、只是沒存進
  `daily_prices`，K線功能技術上可做、只是還沒做。跟 user 確認兩次：(1) 是刪分頁本身，不是只清
  資料；(2) 連底下整個資料層（CLI／匯入腳本）一起刪，不只刪 UI。

  **刪除範圍**：`ui/tabs/positions_tab.py`、`ui/dialogs/positions.py`、
  `ui/dialogs/legacy_position_migration.py`、`tradingnote_tradejournal.py`、
  `tradingnote_legacy_positions.py`、`tradingnote.py`（CLI，整支刪除——它唯一的功能就是
  部位紀錄的終端機版，`price`/`flow`/`refresh`/`backfill` 幾個輔助指令沒了部位功能也不成立）、
  `scripts/import_order_history.py`，連同 4 個對應測試檔
  （`test_tradingnote_positions_gui.py`／`test_tradingnote_tradejournal.py`／
  `test_tradingnote_cli.py`／`test_tradingnote_legacy_positions.py`）。`tradingnote_core.py`
  拿掉 `Position`／`PnLResult`／`compute_pnl`／`find_position`／`validate_position_input`／
  `lookup_price`（全部只有被剛刪的檔案用，確認過沒有其他呼叫端）跟已不用的 `TICKER_RE`／
  `uuid`／`field`／`re` import；`tradingnote_paths.py`／`ui/app_paths.py` 拿掉沒人在讀寫的
  `positions.json` 路徑定義。`ui/charts/detail.py`／`ui/dialogs/stock_detail.py`：移除
  `_add_trade_markers`（歷史股價圖疊加自己買賣點的功能，資料來源 `list_executions_for_symbol`
  沒了）跟 `DetailChartPanel.set_data()`／`_populate_price_chart()` 的 `executions` 參數；
  `StockDetailDialog` 的按鈕文字跟幾處註解也拿掉「同部位紀錄」等過時描述。
  `tradingnote_gui.py`：拿掉 `PositionsTabMixin`、`self.positions`／`self.positions_tab`／
  `self._total_pnl`、`_build_positions_tab()`／`refresh_table()` 呼叫、狀態列「總損益」欄位、
  `closeEvent`（整個覆寫只剩儲存部位筆記的邏輯，沒了就不需要覆寫，用 `QMainWindow` 預設行為）、
  `main()` 裡的舊版 `positions.json` 一次性搬遷流程。分頁從 5 個變 4 個（資金流向／個股查詢／
  期貨行情／設定）。使用者在 `data/history.db` 裡實際的 `strategies`／`tags`／`trades`／
  `trade_executions`／`trade_tags`／`trade_analytics` 表**沒有刪**，只是程式碼不再讀寫——
  這是使用者的真實資料，刪程式碼不等於刪資料。

  **驗證**：`find . -name "*.py" | xargs py_compile` 全部通過；`git stash` 回到改動前重跑
  `test_tradingnote_flow_gui`，確認那個「`flow_list.topLevelItem(0)` 是 `None`」的失敗在改動
  前就存在、不是這次造成的；`python -m unittest discover` 全套 213 項測試（255→213，少的是
  刪掉的 4 個測試檔），跟改動前同一項失敗（已改名為
  `test_full_window_four_pages_and_revision_refresh`，`page_stack.count()` 斷言改成 4）。
  README.md／ARCHITECTURE.md／STATUS.md 的「檔案結構」「GUI 現況」「已知缺口」等現況描述段落
  都同步更新，不只是加一條歷史記錄。**未做**：沒有實機開真正的視窗點過「個股查詢」詳細視窗，
  確認拿掉買賣點疊圖後畫面正常；K 線圖（候選位置：`ui/charts/detail.py` 的
  `_populate_price_chart`／`DetailChartPanel`，見下方 K 線設計建議）這次**完全沒做**，只是
  調查過可行性，等 user 回應要不要做、怎麼做（後續見上方「必讀簡介」：user 決定先不做 K 線，
  這輪刪除改動已詢問並 commit，commit hash `91775c2`）。

## 前一輪（2026-12-10，上午）
- **Claude（2026-12-10，用財報狗「市場熱門族群和概念股」頁面核對並擴充 AI機櫃／AI電源／
  低軌衛星，未 commit）**：user 丟了 https://statementdog.com/market-trend 連結說
  「慘考這個」（參考這個）。用內建瀏覽器開進去，搜尋並點開「AI機櫃整合」（tags/62046）、
  「AI伺服器電源」（tags/58485）、「低軌衛星」（tags/1452）這三個財報狗自己的題材頁，
  每個都有分環節（技術核心／關鍵零組件／終端應用等）列出受惠程度（受惠最高／高／中）的
  個股清單。拿這個外部資料源**核對並擴充**前兩輪自己手動挑的清單，不是重新發明：
  - AI機櫃：+3324 雙鴻（液冷，財報狗列「受惠高」）
  - AI電源：+6781 AES-KY、3211 順達、4931 新盛力、8081 致新（財報狗「直接受惠」分類的
    PSU／BBU 供應商；財報狗還列了禾伸堂／信昌電／國巨／強茂／德微／台半等被動元件／功率
    半導體廠商在「間接受惠」分類，這些太泛用（會同時受惠很多題材，不是 AI電源特有），
    刻意沒加，維持題材聚焦）
  - 低軌衛星：+3105 穩懋、3016 嘉晶、2313 華通、2367 燿華、3138 耀登（財報狗原文有提到
    台股 7965，但這個代號查不到在我們的 `industry_map` 裡——可能是太新的上市櫃公司、
    本地資料庫還沒回補到，沒辦法確認名稱正確性，所以沒加）
  - 順便發現「AI機櫃整合」頁其實混了機殼/液冷（機櫃本體）跟系統整合組裝（緯穎/廣達/鴻海/
    緯創——這些本來就在「AI伺服器與電子代工」）跟機房供電基礎建設（東元/士電——本來就在
    「電源供應與工業電子」）：多出來的 2345 智邦、2376 技嘉歸進「AI伺服器與電子代工」、
    1519 華城歸進「電源供應與工業電子」，沒有硬塞進「AI機櫃」稀釋題材本身。
  全部 13 檔新代號都先查過 `data/history.db` 的 `industry_map` 確認存在才寫入。擴充後
  `manual_theme` 14 組共 79 檔不重複股票（上一輪 66 檔），覆蓋率約 4.0%（79/1985）。
  `coverage` 統計更新：`assignments` 7793→7806（+13）；`multi_tagged_stocks`
  1920→1921（+1，6781 AES-KY 原本只有官方產業這一個標籤，這次是它第一次被多標記，其餘
  12 檔原本就已經多標籤）；`covered_stocks` 沒變（1985，沒有新覆蓋到的股票）。**驗證**：
  `json.load` 整份重新解析過、`build_classification_catalog`／`build_ticker_concept_map`
  跑過確認新股票能正確查到對應題材；`python -m unittest discover` 全套 255 項測試，
  跟前幾輪一樣只有 `test_full_window_five_pages_and_revision_refresh` 這個既有環境問題
  失敗，跟這次改動無關。**沒有**：財報狗的頁面需要付費訂閱才能看到完整「受惠原因」細節，
  免費能看到的只有公司名單＋受惠程度分級＋第一條摘要理由，沒有看到完整的產業分析報告；
  也沒有打開真正的視窗確認這些新股票的題材徽章／泡泡圖顯示正確。

## 前一輪（2026-12-10，清晨）
- **Claude（2026-12-10，擴充人工題材清單的股票，未 commit）**：user 問完「題材覆蓋率多少／
  來源從哪裡來的」（manual_theme 當時 14 組只蓋 32 檔，約 1.6%）之後接著要「幫我擴充這份
  人工題材清單的股票」。對原本 11 個舊題材＋這輪新增的 3 個題材（AI機櫃／低軌衛星，
  AI電源沒加）總共補了 34 檔，全部先用 `data/history.db` 的 `industry_map` 驗證代號／
  名稱／市場正確（例如 2887 現在要用合併後的「台新新光金」，不是舊的「台新金」；
  6415 矽力*-KY 名稱裡有星號，照 DB 原樣）才寫進 `concepts.json`，沒有用猜測或記憶裡的
  舊代號。擴充後 `manual_theme` 14 組共 66 檔不重複股票（原本 32 檔），覆蓋率約
  3.3%（66/1985）——比之前高但本質還是「精選龍頭／代表股」清單，不是要覆蓋全市場。
  各組新數量：晶圓代工與IC設計 3→10、AI伺服器與電子代工 5→8、電源供應與工業電子 1→4、
  封裝測試 1→3、光學元件 1→3、航運 3→5、金融保險 3→7、電信 1→3、塑化 2→4、鋼鐵 1→3、
  民生消費 1→3、AI機櫃 4→5、低軌衛星 4→6（AI電源維持 4 檔沒加，怕硬湊進不夠精確的名字
  稀釋題材本身）。`coverage` 統計 `assignments` 7759→7793（+34，`covered_stocks`／
  `multi_tagged_stocks` 沒變，因為新增的 34 檔全部本來就已經有官方產業＋至少一個價值鏈
  標籤，只是多加一個人工題材標籤，不是新覆蓋到的股票）。**跟之前三個新題材一樣的提醒：
  這份擴充清單是 Claude 根據一般市場認知手動挑的，不是官方資料也不保證完全精確或跟得上
  最新變化，user 之後想增減隨時可以直接編輯 concepts.json**。**驗證**：`json.load` 整份
  重新解析過、`build_classification_catalog`／`build_ticker_concept_map` 跑過確認新股票能
  正確查到題材（例如 8299 群聯現在能查到屬於「晶圓代工與IC設計」）；
  `python -m unittest discover` 全套 255 項測試，跟前幾輪一樣只有
  `test_full_window_five_pages_and_revision_refresh` 這個既有環境問題失敗，跟這次改動
  無關。**沒有**：沒有在真正視窗裡用滑鼠確認這些新股票在「個股查詢」頁跟「資金流向」頁
  的題材徽章／泡泡圖顯示正確；沒有針對「電源供應與工業電子」「封裝測試」等舊題材重新
  檢視原本既有的少量股票是否還適合歸在原本的描述文字（`description` 欄位沒有跟著改，
  只加了 `stock_ids`）。

## 前一輪（2026-12-10，凌晨）
- **Claude（2026-12-10，新增 AI機櫃／AI電源／低軌衛星三個人工題材＋個股查詢題材徽章，未
  commit）**：user 要「思考如何新增各類題材例如ai機櫃 ai電源 低軌衛星等，並且可以在個股
  查詢以及資金流向中看到」。先確認現有基礎設施：`concepts.json` 本來就有 `manual_theme`
  分類（人工題材，當時 11 個），「資金流向」頁的「分類方式」下拉選單本來就會列出
  `manual_theme`（`CLASSIFICATION_LABELS`，見 `ui/tabs/flow_tab.py`），所以資金流向這邊
  完全不用改程式碼，只要在 `concepts.json` 加新題材就會自動出現在下拉選單。手動在
  `concepts.json` 新增 3 個 `manual_theme` 條目（AI機櫃：2059 川湖／8210 勤誠／6117 迎廣／
  2354 鴻準；AI電源：2308 台達電／2301 光寶科／3665 貿聯-KY／3015 全漢；低軌衛星：
  2314 台揚／6285 啟碁／3491 昇達科／2412 中華電），12 檔全部用正式 `data/history.db` 的
  `industry_map` 驗證過代號跟名稱都存在。**這份名單是我（Claude）根據市場上常見的題材
  歸類手動挑的起始清單，不是100%精確或即時更新——這類新興題材的歸類本身就有主觀成分，
  user 之後想增減股票直接編輯 `concepts.json`（`refresh_concepts.py` 重建官方分類時會
  保留這些人工題材，不會被覆蓋）**。真正欠缺的是「個股查詢」：`stocks_tab.py` 跟
  `StockDetailDialog` 原本完全不顯示概念股/題材資訊，所以新增
  `ui/badges.py` 的 `_render_theme_badges(layout, theme_names)`：跟既有的
  `_populate_badge_row` 不同，沒有題材時整列完全清空不佔空間、不顯示提示文字（多數股票
  本來就沒有人工題材標籤，每次都提示反而更亂——跟這次 user 說「整個app目前有點雜亂」的
  方向一致，刻意不多加視覺噪音）。`tradingnote_gui.py` 啟動時多建一份
  `self._ticker_theme_map`（跟既有的 `self._ticker_concept_map` 不同，只過濾
  `classification_type == "manual_theme"`，不會混進一檔股票可能有的幾十個官方產業／價值鏈
  標籤）。「個股查詢」分頁選取股票時（`stock_preview` 摘要卡，新增
  `stock_preview_theme_row`）跟雙擊開 `StockDetailDialog`（hero 區塊新增一行題材徽章）都
  接上這份資料，用 `tone="special"`（紫色）跟既有的趨勢/籌碼徽章（紅/綠/灰）視覺區分。
  **驗證**：`py_compile` 全部改動檔案；offscreen Qt 測過 `_render_theme_badges`（有題材／
  `None`／空清單／單一題材 4 種情況，badge 數量都對）、`StocksTabMixin._on_stock_selected`
  用假視窗跑過有題材／沒題材／沒選取 3 種情況、`StockDetailDialog` 建構時帶有題材／沒題材
  的 parent 都不出錯；`python -m unittest discover` 全套 255 項測試，唯一失敗項跟之前幾輪
  一樣是 `test_full_window_five_pages_and_revision_refresh` 的既有環境問題，跟這次改動
  無關。**沒有**：沒有在真正的視窗裡用滑鼠點開「個股」頁跟 `StockDetailDialog` 親眼看過
  徽章顏色跟版面排列；也沒有驗證「資金流向」頁的「人工題材」分類模式選到這三個新題材後
  泡泡圖/清單畫出來長什麼樣子（邏輯上跟其他 11 個已存在的 manual_theme 走同一條路徑，
  理論上沒問題，但沒有實機/offscreen 針對這三個新題材跑過 `_apply_flow_dashboard` 這條
  路徑）；沒有處理 user 提到「整個app目前有點雜亂」的其他部分——這次只處理了題材／泡泡圖
  這一個具體需求，沒有做更大範圍的 UI 整理或重新設計。

## 前一輪（2026-12-09，更深夜）
- **Claude（2026-12-09，刪除「交易週誌」功能，未 commit）**：user 要「刪除周誌功能」。整個拿掉：
  `ui/tabs/journal_tab.py`、`tradingnote_journal.py`（自己的 4 張表 `journal_meta`／
  `journal_entries`／`portfolio_snapshots`／`portfolio_snapshot_positions`，`git rm` 前先
  grep 過整個 repo 確認沒有其他模組讀寫這 4 張表，刪除是安全的）、`test_tradingnote_journal.py`／
  `test_tradingnote_journal_gui.py`。`tradingnote_gui.py`：拿掉 import／`JournalTabMixin` 繼承／
  `initialize_journal()` 呼叫／`journal_tab` 分頁 widget／`_page_specs` 裡的分頁項／
  `_build_journal_tab()` 呼叫／`_apply_responsive_density()` 裡的 `journal_layout` 緊湊版面
  區塊／已失效的 `elif hasattr(self, "tabs")` 分支（唯一會設 `self.tabs` 的測試 harness 已跟著
  `test_tradingnote_journal_gui.py` 一起刪掉）／`closeEvent` 裡存週誌的 try/except。
  `ui/tabs/positions_tab.py`：拿掉 `save_portfolio_snapshot` import 跟 `refresh_table()` 裡
  呼叫它＋`journal_cards`/`_refresh_journal_week` 的區塊、連帶變成無用的 `from datetime import
  date`。`ui/theme.py`／`ARCHITECTURE.md`／`README.md`／`STATUS.md` 本身：清掉提到「交易週誌」／
  `tradingnote_journal.py`／「六個分頁」的描述文字，改成「五個分頁」。`test_tradingnote_flow_gui.py`
  的 `page_stack.count()` 斷言從 6 改成 5。**保留**：`data/history.db` 裡實際的 `journal_meta`
  等 4 張表資料沒有刪（只刪程式碼，不動使用者的真實資料檔，之後這 4 張表會變成沒有任何程式碼
  讀寫的孤兒表，但沒被要求要清理資料所以沒動）。**驗證**：`py_compile` 全部改動檔案過；
  `python -m unittest discover` 跑全套 255 項測試，只有 1 項失敗（`test_tradingnote_flow_gui.
  test_full_window_five_pages_and_revision_refresh` 的 `flow_list.topLevelItem(0)` 是
  `None`），用 `git stash` 確認這個失敗在改動前的 `main` 就存在、跟這次刪除無關，純屬既有的
  環境問題，不是這次改動造成的迴歸。全repo `grep` 掃過 `週誌`／`journal_tab`／
  `JournalTabMixin`／`tradingnote_journal`／`save_portfolio_snapshot` 等關鍵字確認沒有殘留
  （剩下兩個是誤判：`trade_journal_tab` 這個屬性名稱跟週誌功能無關、`test_stock_charts.py`
  裡一句解釋 QApplication 單例污染的註解已順手改寫成不提已刪除的測試檔名）。**沒有**：沒有在
  真正的視窗裡用滑鼠確認側欄現在只剩五個項目、也沒有重新驗證今天之前兩輪（績效面板／買賣點
  疊圖）的功能——那兩輪本來就還沒做過實機視覺驗證，這次只做了程式碼層面的刪除跟自動化測試，
  沒有新增額外的視覺驗證。

## 前一輪（2026-12-09，深夜）
- **Claude（2026-12-09，個股「歷史股價」圖疊加自己的買賣點，未 commit）**：user 要「在個股K線中
  加入我個人的買賣操作」。這個 repo 沒有真正的 K 線（蠟燭圖），所以疊在「歷史股價」這張收盤價
  折線圖上（`ui/charts/detail.py` 的 `_populate_price_chart`，DetailChartPanel 的其中一個分頁，
  被「個股」頁 `StockDetailDialog`／「部位紀錄」頁的詳細資訊共用）。新增
  `tradingnote_tradejournal.list_executions_for_symbol(db_path, symbol)`（join trade_executions
  跟 trades，依代號查全部交易、不限單一 trade_id，給跨多輪進出場的疊圖用）；
  `_populate_price_chart` 新增 `executions` 參數，呼叫
  `_add_trade_markers`：用 pyqtgraph 的 `arrow_up`／`arrow_down` symbol，買進紅色、賣出綠色
  （跟本專案「紅漲綠跌」同一個方向），滑鼠移上去顯示動作／股數／價格／日期；成交日期對不到
  `price_history` 範圍內交易日的直接跳過（不猜測畫在哪裡，通常是該股日線資料還沒回補那麼早）。
  `DetailChartPanel.set_data(data, executions=())` 加了新參數，`StockDetailDialog`（查一次存在
  `self._trade_executions`）跟 `positions_tab.py` 的 `_render_position_detail`（新增 `ticker=`
  關鍵字參數）都已接上。已用 offscreen Qt（`QT_QPA_PLATFORM=offscreen`）拿正式 `data/history.db`
  的 2301 真實成交（22 筆）配一份自己造的、涵蓋全部日期的假 price_history 跑過，確認 22 筆全部
  正確對應成 scatter 上的點；也測過「完全沒有成交」「完全沒有股價資料」兩個空狀態都不會壞。
  **沒有**：沒有在真正的視窗裡點開「個股」或「部位紀錄」頁，用滑鼠親眼看過這個疊圖長怎樣——
  嘗試開真正的 GUI 做視覺驗證時，user 中斷了那個流程（electron 版 computer-use 存取 Python
  視窗的權限被拒絕），改成直接问「在個股K線中加入我個人的買賣操作」，所以這個功能目前只做過
  offscreen 的程式邏輯驗證，沒有人眼看過實際畫面；也沒有測試「真實股價資料裡剛好缺某個成交日」
  這種情況的疊圖效果（理論上會被 `date_index.get(...)` 的 `None` 檢查跳過，但沒有拿真的缺口
  資料驗證過）。

## 前一輪（2026-12-09，晚上）
- **Claude（2026-12-09，部位紀錄頁新增整體績效統計面板，未 commit）**：把前幾輪分析（勝率／
  賺賠比／淨利集中度）做成常駐功能，不用再手動跑分析。新增
  `tradingnote_tradejournal.compute_performance_stats(trades, top_n=2)`：純函式，輸入隨便
  一批 `Trade`、只看 `status=="CLOSED"` 的部分，算出 `PerformanceStats`（勝率／賺賠比／
  淨利集中度＝淨利最高的 top_n 筆交易佔總淨利的比例）。`ui/tabs/positions_tab.py` 的
  `refresh_table()` 收盤時固定抓全部 CLOSED 交易餵給它（跟「顯示歷史」勾選框——那個只控制
  表格列要不要顯示 CLOSED／CANCELLED——是分開的兩件事），畫在工具列下面新增的
  `performance_stats_label`（`_render_performance_stats`）。目前正式庫（`data/history.db`，
  30 筆已平倉）算出來：勝率 63.3%、賺賠比 3.74、**前 2 筆（8299、2308）佔總淨利 81.9%**
  ——跟上一輪分析（以「代號」聚合、2308+8299 全部三輪合計佔 99.6%）口徑不同，這裡是「以
  交易筆數」聚合，8299 的另外兩輪（各自第 3、第 5 大）沒算進前 2 名，是刻意選的較簡單實作，
  不是算錯。已用 offscreen Qt（`QT_QPA_PLATFORM=offscreen`）跑過 `_render_performance_stats`
  兩個路徑（有資料／完全沒有已平倉交易）確認 HTML 跟顏色（用既有的 `gain_loss_color`，台股
  慣例紅漲綠跌）都對，**沒有**在真正的視窗裡用滑鼠操作過，也沒有跑過任何既有的自動化測試
  （這個 repo 目前好像沒有 pytest 為 `tradingnote_tradejournal.py` 寫的測試檔，只手動驗證）。

## 前一輪（2026-12-09，傍晚）
- **Claude（2026-12-09，補第四份對帳單＋改進分組演算法重新匯入，未 commit）**：user 又存了
  `data/250201-0630.xls`（2025-02-01～06-30，**不在 git 裡**）。發現原本的
  `find_incomplete_codes()`（整個代號只要「淨賣出 > 淨買進」就整個排除）會錯殺：像 2330 這種
  「早期一筆賣超（倉位建立在資料範圍前）＋後面一輪乾淨的進出場」的代號，原本整個被排除，連後面
  那筆乾淨的交易也一起不見了。**改了 `scripts/import_order_history.py` 的分組邏輯**（已提交到
  `scripts/import_order_history.py`，程式碼本身的修改要記得之後跟 user 確認是否要 commit）：
  刪掉 `find_incomplete_codes()` 這個全域預篩選，改成 `group_into_trades()` 逐筆處理時，遇到
  「賣出數量 > 目前追蹤到的持倉」就**只拿追蹤到的部分平倉**（手續費／證交稅按股數比例分攤），
  差額視為資料範圍外的舊倉位、跳過並記錄原因，平倉後照常回到空手狀態，後面同代號的全新一輪
  買賣仍然正確分組（這批交易的 notes 會標註「部分回填」）。完全查不到任何成本基礎的賣出
  （空手狀態下的 SELL）才整筆跳過。
  重新跑法：先刪掉上一輪匯入（`data/history.db` `trade_id` 11～24），再把四份檔案
  （`250201-0630`／`250701-1231`／`260101-0630`／`260701-1209`）一起餵給腳本重新分組匯入，
  變成 `trade_id` 25～55，共 **31 筆交易（30 筆已平倉、1 筆未平倉）**，比只排除整代號的做法多救回
  8 筆交易（00679B／00687B／2330 第二輪／6274／6509 兩輪／6997）。還是有 `006208` 完全查不到
  任何買進、整筆跳過；其餘代號現在都至少有部分可用的成本基礎。
  **結論再次更新**：30 筆已平倉交易合計淨利 **+1,265,486**、勝率 63.3%、賺賠比約 3.74。但集中度
  很高——其中 2308（+417,742）跟 8299／群聯 三輪交易（+176,420／+618,082／+48,171，合計
  +842,673）這兩個代號加起來就佔了總淨利的 99.6%，其餘幾十筆交易整體幾乎打平；光寶科(2301) 那組
  「追價加碼沒停損」仍然是單一代號最大的虧損（三筆合計 -325,618）。**未做**：`006208` 完全沒有
  成本基礎的那筆賣出沒有解開；沒有找更早（2025-02-01 之前）的對帳單。

## 前一輪（2026-12-09，下午）
- **Claude（2026-12-09，補第三份對帳單重新匯入，未 commit）**：user 存了 `data/250701-1231.xls`
  （2025-07-01～12-31），補上了之前兩份 2026 年對帳單裡台達電(2308) 缺的進場資料，重新匯入成
  `trade_id` 11～24（14 筆交易）。**此則已被同一天傍晚的下一則取代**（又補了第四份檔案、改了
  分組演算法後整個重新匯入，trade_id 已經不是 11～24 了）。

## 前一輪（2026-12-09，上午）
- **Claude（2026-12-09，新增下單歷史匯入腳本，未 commit）**：新增 `scripts/import_order_history.py`，
  把券商成交回報匯出檔（Big5 編碼的 HTML 表格，副檔名 `.xls`）解析、依「平倉才算一筆交易」分組，
  匯入既有的交易日誌（`tradingnote_tradejournal` 的 trades／trade_executions）。自動排除「賣出股數
  大於檔案裡買進股數」的代號（代表倉位部分建立於資料範圍之前，進場價不詳，不猜測）。已用使用者
  真實的兩份 2026 年成交回報（`data/260101-0630.xls`／`data/260701-1209.xls`，**不在 git 裡**，
  `data/` 整個被 `.gitignore`）實際跑過：51 筆成交→排除台達電(2308) 5 筆→分組成 8 筆交易（7 筆平倉、
  1 筆未平倉），已寫進使用者的正式 `data/history.db`（匯入前備份過），數字跟手動驗算（含一次用
  `_recalculate_rollup` 加權平均成本法重算）對得上。**未做**：沒有自動去重，同一份檔案跑兩次會重複
  寫入，使用上要注意；沒有寫自動化測試（這支是一次性/偶爾用的匯入工具，不是常駐功能，手動驗證過
  即可，詳見 CHANGELOG 2026-12-09）。**此則已被同一天下午的下一則取代**（補了第三份檔案後整個
  重新匯入，trade_id 已經不是 3～10 了）。

## 前一輪（2026-11-29）
- **Claude（2026-11-29，修資金流向泡泡圖縮放會自動彈回，未 commit）**：`ui/charts/flow_chart.py` 的
  `populate_flow_chart` 收尾原本無條件呼叫 `chart.enableAutoRange()`；但 `tradingnote_gui.py` 的
  `_flow_revision_timer` 每秒偵測資料修訂號變化就會整張重畫（`_refresh_flow_on_revision` →
  `refresh_flow_tab`），導致使用者手動放大／縮小（觸控板捏合或滾輪，都會讓 pyqtgraph 關閉
  autoRange）後，只要背景剛好偵測到修訂號變化（常態——同步任務、重新整理都會動），
  下一次重畫就把畫面彈回完整視圖。改法：重畫前用 `vb.autoRangeEnabled()` 判斷使用者是否已手動
  縮放，並記錄本次圖的座標語意（`mode`／`valuation_metric`／`avg_days`／`classification_label`／
  `overlapping_groups` 組成的 signature）；語意不變且使用者已手動縮放時，重畫後用 `vb.setRange(...)`
  還原原來的視圖範圍，否則維持原本 `enableAutoRange()`（語意改變，如切換模式／分類／天數，
  仍會重新貼合）。驗證：offscreen 腳本（假資料＋monkeypatch `compute_industry_flow`）確認
  同語意重畫保留縮放範圍、語意改變時正確重新 autoRange；`test_chart_style`／`test_stock_charts`／
  `test_tradingnote_flow` 全過。**未做**：實機用觸控板捏合縮放驗證（這台機器沒有 GUI 互動權限）。

## 前一輪（2026-11-11）
- **Claude（2026-11-11，選股改成只篩「5 日線上彎＋量比>1」，未 commit）**：`tradingnote_screener.py` 新增 `ma5_up` 指標與規則，大戶增加、MFI 兩條規則註解停用（指標仍顯示在名單），
  名單排序改依量比由大到小。副本實測 2026-11-11：母體 1983 檔、5MA 上彎 644、量比>1 442、入選 214。`test_tradingnote_screener` 已更新並全過。
  **未做**：實機看 GUI、真實資料庫重篩（GUI 發現可篩日或按「重篩」即會用新條件）；`docs/SCREENER.md` 尚未更新。

## 前一輪（2026-10-21）
- **Claude（2026-10-21，啟動／切頁卡頓，未 commit）**：量測後把 GUI thread 上最慢的同步 DB 查詢搬走：每日選股的日期掃描／重篩／讀結果改背景（`_start_screener_task`）、
  `screen_dates`／`get_available_dates` 依資料修訂號快取、設定頁資料庫狀態改背景。副本實測啟動建構阻塞 6.3s→1.1s、GUI 最大停頓約 3.5s→0.15~0.27s。
  **還沒做**：`_connect` 每次跑 DDL、前 50／族群清單的大戶與法人查詢仍在 GUI thread、`get_industry_map` 過期時 positions_tab 會在 GUI thread 連網（細節與依據見 CHANGELOG 2026-10-21）。
  `test_tradingnote_flow_gui` 仍是既有失敗（與改前同一行）。

## 前一輪（2026-10-14）
- **Claude（2026-10-14，前 50 名也顯示每週大戶走勢，未 commit）**：「資金流入前 50 名」新增第 12 欄「大戶占比走勢%」（基準週→最新週每週占比，超過 6 週只顯示最近 6 週，
  完整在 tooltip）；`big_holder_changes` 回傳加 `trail`。國巨在 5 日區間顯示 `68.87 → 68.45`（基準是區間前一週）。族群清單與成分股明細尚未加走勢。
- **Claude（2026-10-14，選股名單補每週大戶占比）**：user 檢查國巨（2327）覺得大戶變化不對——資料與集保官網一致，問題是條件 1 只比「兩週前 vs 最新」，
  掩蓋了最近一週在減（67.80→68.87→68.45）。決定維持條件不變、名單改顯示每週占比走勢（`screener_results.big_trail`，欄位「大戶占比走勢%」，tooltip 逐週列出）。
  既有資料庫 `_connect` 會自動補欄位。上市＋上櫃集保 3 週已補齊（`scripts/backfill_tdcc.py`），2026-10-13 母體 1974 檔入選 367 檔。
  「資金流入前 50」與族群清單的「大戶占比Δ」基準是流向區間前一週，和選股固定兩週前不同，兩處數字會不一樣（各自的 tooltip 有寫日期）。
- **Claude（2026-10-14，每日選股區塊，未 commit）**：新增 `tradingnote_screener.py`（條件寫在程式裡，改法見 `docs/SCREENER.md`）與資金流向頁
  「每日選股」分類。條件：①集保 400 張以上占比最新週比兩週前增加 ②量比（今日量÷前 5 日均量）>1 ③MFI(14)<80（融資連減條件已停用，欄位仍顯示）
  （無高低價，用收盤價近似）。結果存 `screener_results`／`screener_runs`；`scripts/fetch_daily.py` 更新後自動篩，GUI 發現有更新的可篩日也會背景重篩，
  頁面可選過去日期、按鈕手動重篩、雙擊開個股資訊。**注意**：條件 1 需要 3 週集保（補集保視窗的快速選項改成「最近 3 週」），
  目前真實資料庫多數股票只有 2 週，所以今天只有 1 檔入選（國巨 2327）；補完後名單才有代表性。「增量比」我解讀成量比，若不是請說。
  驗證：單元測試（MFI／連減／規則／端到端）＋offscreen 真實 app。**未做**：實機點擊、回測這組條件的效果。
- **Claude（2026-10-14，成分股明細也顯示大戶占比Δ，未 commit）**：雙擊族群開的 `IndustryTopStocksDialog` 新增第 10 欄「大戶占比Δ(pp)」
  （`holder_changes`／`holder_dates` 為選用參數，舊呼叫不受影響），資料來源同前 50 名的 `big_holder_changes`，區間用 `period.resolve` 後的日期。
  驗證：offscreen 建對話框（有／無參數）＋真實資料數值。**未做**：實機雙擊。
- **Claude（2026-10-14，族群層級大戶占比Δ，未 commit）**：資金流向「清單」（`flow_list`）新增第 12 欄「大戶占比Δ(pp)」，
  `tradingnote_chips.group_big_holder_changes`：股數加權（成分股大戶股數 ÷ 集保總股數），只算區間前後兩週都有資料的成分股，兩時點同一批股票；
  成分股有資料不到一半時加 *，tooltip 顯示兩週占比與 n／m 檔。新增 `FlowAnalysisService.group_members()`。
  驗證：單元測試＋offscreen 開真實 app（化學工業 +0.20、橡膠工業 +0.06…）。**未做**：最強族群排行／強度分數尚未使用這個欄位。
- **Claude（2026-10-14，大戶占比Δ欄，未 commit）**：「個股資金流入前 50 名」新增第 11 欄「大戶占比Δ(pp)」＝400 張以上持股占比，
  取流向區間結束前最新一週，對照區間開始前最新一週（`tradingnote_chips.big_holder_changes`，紅增綠減，tooltip 顯示兩週日期與占比）。
  沒有基準週的股票顯示「—」，所以要先用「補集保大戶歷史…」補資料才看得到大部分股票。週資料解析度：區間短於一週時，Δ 反映的是上一週到最新一週。
  補集保對話框新增「補多久」下拉：預設「只補最近 2 週」（`backfill_tdcc_history(weeks=2)`，最新週已由 CSV 有，前 50 名每檔只多查 1 次、約 1 分鐘），也可選 8 週／全年。
  注意：2 週只夠算「區間開始日落在上一週」的 Δ，區間更長要選 8 週以上。驗證：單元測試＋offscreen 開真實 app（目前只有 2330 補過歷史，顯示 +0.01）。**未做**：族群層級彙總、進強度分數。
- **Claude（2026-10-14，集保歷史回補小模組，未 commit）**：`tradingnote_chips.backfill_tdcc_history`（集保官網逐檔逐週查詢，約一年、免驗證碼，
  表單 token 一次性所以循序請求）＋`ui/dialogs/tdcc_backfill.py` 非強制回應對話框，入口是「個股資金流入前 50 名」標題旁「補集保大戶歷史…」。
  背景執行緒、進度條、可暫停／關閉；每筆寫入並記在 `tdcc_checked`，續跑接續進度。範圍：前 50 或全市場四碼個股（全市場約 12 萬次、數小時以上）。
  FinMind `TaiwanStockHoldingSharesPer` 需付費等級，不可用。**注意**：較舊週沒有「差異數調整」列，合計在級別 16（`holder_summary` 已處理）。
  驗證：單元測試（解析、中斷續跑）＋offscreen 對真實官網跑對話框（開始→暫停→續跑→完成）。**未做**：實機點按鈕、全市場長跑。
- **Claude（2026-10-14，籌碼資料只存檔，未 commit）**：新增 `tradingnote_chips.py`（表 `daily_margin`＝個股融資融券逐日餘額（張），
  `tdcc_holders`＝集保戶股權分散表（週）），`scripts/fetch_daily.py`／`scripts/backfill.py` 會一併更新。**還沒接進任何分析或畫面**
  （user 說先存資料）。**注意**：集保 CSV 只有最新一週，歷史只能從第一次存檔起累積；融資融券用 `daily_prices` 的日期當交易日曆，
  上市／上櫃兩邊都有才算完成。持股分級 ≥12＝400 張以上、15＝1000 張以上（`holder_summary`）。
  已有函式：`margin_history`、`holder_summary`。下一步建議：融資變化欄／強度分數的散戶槓桿扣分、集保大戶比欄位。

## 前一輪（2026-10-13）
- **Claude（2026-10-13，法人部分涵蓋＋個股法人欄，未 commit）**：`FlowAnalysisService` 改成用流向區間內「有歷史法人資料的日子」加總
  （新欄位 `FlowDashboardData.institutional_dates`），今天剛收盤、法人還沒公布時不再整項失效；最強族群排行與「資金流入前 50」
  都標示「法人資料 起～迄（n／m 日）；某日尚未公布」。完全沒有歷史資料才排除法人（動能 60／量能 40）。
  「資金流入前 50」新增「法人買賣超(億)」欄（`ih.stock_net_for_dates`，紅買綠賣）。**注意**：法人只涵蓋部分日子時，
  法人項天數會比價格項少，頁面上有標示。法人 history 已補到 2026-10-12（10/13 尚未公布）。`test_tradingnote_flow_gui` 仍是既有失敗。
- **Claude（2026-10-13，最強族群修正，未 commit）**：`FlowDashboardData` 新增 `institutional_covers_period`／
  `institutional_missing_dates`；法人歷史沒涵蓋整個流向區間時，排行**整項排除法人**（動能 60／量能 40）並在頁面顯示缺哪幾天的警告。
  排行移到獨立第一個分類按鈕「最強族群」（預設頁），散佈圖在第二個。同步模式 X 抖動加寬、兩個混合象限改名
  （偏賣但金額買超／偏買但金額賣超）、角落不標名；提示文字註明泡泡色（今日）與象限（區間）可能不同。
  用真實資料 offscreen 開 app 截圖確認（目前缺 2026-10-12 法人資料，按「更新法人資料」可補）。`test_tradingnote_flow_gui` 仍是既有失敗。
- **Claude（2026-10-13，「最強族群排行」，未 commit）**：資金流向頁散佈圖上方新增橫向堆疊長條圖
  （`flow_chart.compute_strength_ranking`／`populate_strength_chart`、`flow_tab` 的 `flow_strength_chart`）：
  強度＝法人買超 50%＋價格動能 30%＋量能 20%，皆為同批族群內百分位；法人項＝區間法人買超 ÷（今日成交額×天數）去掉族群大小
  （分母是近似值）；缺法人資料的族群只用動能＋量能並標＊。**注意**：`directional_flow_value`（成交額×當日漲跌）是推估，不是真實淨流入，
  排行刻意不用它；法人歷史未涵蓋整個流向區間時，法人項會退回最新單日快照。新增 `StrengthRankingTests`。**未做**：實機看過。
- **Claude（2026-10-13，資金流向象限圖改版，未 commit）**：改 `ui/charts/flow_chart.py`／`ui/charts/base.py`／
  `ui/theme.py`／`ui/tabs/flow_tab.py`／`ui/pages/institutional_flow_page.py`。象限底色加濃（重點象限更濃）、
  象限名稱用 `set_corner_labels` 釘在視窗角落（縮放不消失）、泡泡填色改成方向（紅買綠賣灰中性，不再用分類雜湊色，
  清單的分類色塊一併移除）、標籤用共用 `select_bubble_labels` 碰撞過濾（優先標值得關注象限）、未標名泡泡淡化、
  估值模式象限改藍／紫避免跟漲跌混淆、同步模式 X 軸加小抖動、圖上方新增「今日重點」可點清單（值得關注／需留意前 5）；
  法人泡泡圖也補上象限底色與名稱。`populate_flow_chart` 現在回傳 picks dict。
  驗證：offscreen 用合成資料渲染三種模式截圖正常；`test_chart_style`／`test_stock_charts` 通過；
  `test_tradingnote_flow_gui` 的既有失敗（stash 前後相同）。**未做**：沒有實機看過；「今日重點」點擊＝開成分股，未做高亮泡泡。
- **Claude（2026-10-10，製圖統一化，已合併進 `main`（2026-10-13，rebase 到 origin 的 `964f945` 之後））**：新增 `ui/charts/base.py`
  當製圖唯一入口——**建圖一律 `new_plot()`／繼承 `ChartWidget`，顏色一律 `series_color()`／`signed_bars()`
  （來源是 `ui/theme.py` 新增的 `CHART_*`／`SERIES_PALETTE`／`ENTITY_COLORS`）**，不要再直接 `pg.PlotWidget()`
  或寫 hex，`test_chart_style.py` 會擋。背景統一 `CHART_BG`（＝卡片底色）、外資藍／投信琥珀／自營商紫全 app 一致、
  每張可縮放的圖都有觸控板捏合縮放＋縮小下限、排行類橫條圖鎖滑鼠。順手修了「法人方向」發散圖買超綠／賣超紅
  （09-15 紅綠對調時漏改的 hardcode RGB）。驗證：83 題只剩既有的 `test_tradingnote_flow_gui` 1 個失敗；
  offscreen 用合成資料渲染全部圖截圖確認。**未做**：沒有實機開 GUI 用滑鼠／觸控板操作過。詳見 `CHANGELOG.md` 2026-10-10。
  另一個 session 同時做了「法人資金流去哪？」併頁（`fd9a70d`），rebase 時以它為準，這邊的重複版本已捨棄。
- git：「法人資金流去哪？」已併進「資金流向」頁當第 6 個分類按鈕，左側導覽變 6 頁（已 push，`fd9a70d`）。
  未實機看過版面。下方舊段落提到的「左側導覽第 2 頁／七個分頁」以此為準已過時。
- 已 commit（`964f945`）：「更新法人資料」狀態列會顯示抓取失敗天數（`ih.backfill(failures=)`、`institutional_flow_page._update_summary`）；
  法人資料已手動補到 10/8（9/28 被標非交易日，未確認）。詳見 `CHANGELOG.md` 2026-10-11。
- `refactor/gui-split` 已 fast-forward 合併進 `main` 並已 push（2026-10-05）：結構整理，**純搬移、不改行為**。
- 既有測試失敗：`test_tradingnote_flow_gui`（疑似跟當天日期／價格資料天數有關，另有暫存 `history.db` 被鎖住刪不掉），
  `test_tradingnote_tasks` 的 force-exit 測試偶發失敗（時序相關，flaky）。
- **Claude（2026-10-01，GUI 拆檔＋repo 整理）**：`tradingnote_gui.py` 從 5,421 行拆到約 470 行，
  只剩 `TradingNoteWindow` 外殼（導覽、頁面堆疊、狀態列、新資料提示、全域重新整理）＋`main()`。
  其餘搬到 `ui/`：`widgets.py`（含新的 `DialogBase`）／`format.py`／`badges.py`／`workers.py`／
  `app_paths.py`／`charts/`／`dialogs/`／`tabs/`（六個分頁各一個 mixin，透過多重繼承併入視窗）。
  **資料檔路徑**一律寫 `app_paths.HISTORY_DB_PATH`（呼叫當下讀屬性），測試只要 patch `ui.app_paths`；
  不要 `from ui.app_paths import HISTORY_DB_PATH`。找某個函式在哪：`grep -rn "def 名稱" ui/ tradingnote_gui.py`。
  另外：維護腳本移到 `tools/`、`CONCEPT.MD`／`GEMINI.md` 移到 `docs/`，刪掉推薦信 .docx 與 `HANDOFF.md`。
  驗證：每一步都跑完整 `discover`（77 題，只剩既有的 `test_tradingnote_flow_gui` 1 個失敗），另外用 AST
  比對確認 170 個搬移的函式／類別／方法跟原版逐一相同。**未做**：沒有實機開 GUI 點過每個分頁。
  詳見 `CHANGELOG.md` 2026-10-01。
- **Claude（2026-09-28，Windows tzdata 依賴缺漏＋測試跨檔污染）**：
  `.venv` 補裝 `tzdata`（`requirements.txt` 新增 `tzdata; sys_platform == "win32"`）——
  Windows 沒有內建 IANA 時區資料庫，`tradingnote_institutional_history.py` 模組層級的
  `ZoneInfo("Asia/Taipei")` 原本直接 `ModuleNotFoundError`，擋掉一大批測試檔的 import。
  另外修了 `test_stock_charts.py` 對共用 `QApplication` 的 `setStyleSheet`/`setFont` 沒有
  `tearDownClass()` 還原，導致跑在它之後的 `test_tradingnote_journal_gui` 被牽連失敗（卡片
  高度 92≠132）的測試隔離 bug。詳見 `CHANGELOG.md` 2026-09-28。
  另外跑了 `scripts/backfill.py`（預設 60 個交易日）建立 `tradingnote_institutional_history.py`
  的 6 張自有表——**只成功回補 34 天（2026-08-06～2026-09-24）**，更早的日期（2026-08-05 以前，
  一路到請求範圍的 2026-06-10）全部收到 HTTP 307／308 redirect 錯誤（`data/backfill_run.log`），
  疑似 TWSE／TPEx 端點在同一個 session 打太多次歷史資料請求後觸發某種節流／導頁機制，不是「當天
  沒有資料」的正常情況（正常無資料是回傳 `stat` 訊息，不是 redirect）。**沒有進一步查是哪個端點、
  要多久才解除**；「法人資金流去哪？」頁目前資料只涵蓋這 34 天，近 20 日指標在資料範圍前段的幾天會
  因為往回不夠 20 個交易日而算不出來。之後重跑 `scripts/backfill.py` 會跳過已完成的 34 天，只
  補缺口，可以視節流是否解除決定要不要再試。
- **Claude（2026-09-26，「法人資金流去哪？」GUI 頁＋三大法人歷史）**：
  新增 `tradingnote_institutional_history.py`（6 張自有表＋讀取函式）、
  `ui/pages/institutional_flow_page.py`（2026-10-13 起是「資金流向」頁的分類按鈕）、`scripts/`
  （backfill／fetch_daily／recompute／launchd 範本，說明見 `scripts/README.md`）、
  `sector_overrides.json`、`test_tradingnote_institutional_history.py`；
  改 `tradingnote_history.py`（新增 `fetch_tpex_historical_day`，上櫃歷史收盤
  不必再靠 FinMind）、`tradingnote_flow.py`（「主力同步買超」區間有歷史時用
  區間加總）、`tradingnote_api_config.py`。原本的 Next.js `web/` 已移除（user
  要求整合進 GUI）。細節見 `CHANGELOG.md` 2026-09-26。`test_tradingnote_flow_gui` 的 1 個失敗在 HEAD
  版核心模組上同樣失敗，不是這次造成的。
- **Claude（2026-09-23，個股籌碼動能徽章＋量價背離判斷）**：
  `tradingnote_gui.py`（改）、`test_tradingnote_chip_badges.py`（新）。
  `_stock_trend_badges` 新增「量價背離」標籤（趨勢/量能交叉比對）；新增
  `_chip_momentum_badges`（籌碼方向／連買連賣天數／融資餘額變化），接到
  `StockDetailDialog` 新的 `chip_row`；`_populate_trend_badge_row` 重構成
  通用的 `_populate_badge_row(layout, badges, empty_text)`。13 項新測試
  通過，既有測試無新增失敗。詳見 `CHANGELOG.md` 2026-09-23。
- **Claude（2026-09-24，期貨頁 SSF／大額部位抓取失敗改為可見警示）**：
  `tradingnote_gui.py`（`refresh_futures_tab`）。user 回報「期貨連動個股
  查詢失效」——查到 `_filter_futures_table` 用股票代號／名稱搜尋股票期貨
  完全靠 `self._futures_ssf_map`，但這個 map 抓取失敗時（`PriceFetchError`）
  原本靜默退回空字典，沒有任何提示，搜尋悄悄找不到任何股票期貨列，看起來
  就像功能整個壞掉；實測當下 TAIFEX `SSFLists` 端點本身資料／欄位正常，
  推論是當次抓取遇到瞬斷。修法：`fetch()`／`on_done` 多帶
  `ssf_failed`／`large_traders_failed` 兩個 bool，任一為真時在
  `futures_status_label` 附加警告文字，不再完全靜默。沒有新增單元測試
  （這個函式高度耦合 GUI dialog 狀態，跟既有慣例一致，其餘期貨頁邏輯也
  沒有專屬測試）；`py_compile` 過、既有 test_*.py 無新增失敗。詳見
  `CHANGELOG.md` 2026-09-24。**未做**：沒有實機重現「抓取失敗」情境驗證
  警告文字實際顯示效果（本地無法穩定重現網路瞬斷）。
- 系統 `python3` 是 3.9.6（不含 PySide6，也不支援本專案用到的 `X | None`
  型別語法），這個環境要測試/跑 GUI 得用 `/opt/homebrew/bin/python3.12`
  （已裝好 PySide6 0.14／pyqtgraph）。

跟 Codex 共用這個專案資料夾。這份文件是**唯一的當前狀態來源**：只保留現在為真的事實，過時的內容直接刪掉／改寫，不要加註「已過時」保留對照——歷史脈絡、某次改動當時的驗證細節去 `CHANGELOG.md` 查。**每次交接前，把最新、最需要注意的事更新到這份文件，並保持精簡**；細節寫進 `CHANGELOG.md`，不要塞在這裡。

**開始工作前，Git 狀態一律以實際指令為準，不要只看這份文件的文字敘述**（這份文件的前身 HANDOFF.md 曾經因為手寫 commit hash／未 commit 清單，跟實際狀態脫節，見 `CHANGELOG.md` 2026-09-15 條目）：
```
git status
git log --oneline -10
```

## 這是什麼
台股產業資金流向＋個股基本面查詢＋期貨盤後行情的桌面程式（PySide6 + pyqtgraph），採「核心邏輯與介面分離」原則：核心模組不依賴任何 UI，GUI import 核心模組。位置：`/Users/zhengyufan/Claude/tradingnote`（Windows 環境下路徑不同，以實際 clone 路徑為準），跟同層 `trade-journal` 完全無關、無資料共用。remote `origin` → `https://github.com/qazwsx2wsx-lang/tradingnote.git`。

架構層級的設計決策（模組邊界、依賴方向、資料流、SQLite schema 慣例）看 `ARCHITECTURE.md`（2026-09-15 已重寫，跟現在的模組結構一致）；發現兩者跟程式碼實際行為衝突時，以程式碼實際行為為準。

## 檔案結構
```
tradingnote/
├── tradingnote_core.py         # 核心：JSON 持久化、TWSE/TPEX 查價、settings.json
├── tradingnote_history.py      # 核心：股票歷史 SQLite、產業分類、產業資金流向分析、個股量比異常清單
├── tradingnote_flow.py         # 核心：資金流向期間模型、儀表板結果集合、統一分析服務與快取
├── tradingnote_institutional.py # 核心：TWSE/TPEx 全市場三大法人買賣超與族群聚合（「法人方向」用）
├── tradingnote_institutional_history.py # 核心：三大法人逐日歷史回補＋類股指標預先計算（「法人資金流去哪？」頁與「主力同步買超」用）
├── sector_overrides.json        # 「法人資金流去哪？」類股覆寫（人工維護）
├── scripts/                     # backfill.py／fetch_daily.py／recompute.py／launchd 範本
├── tradingnote_technical.py    # 核心：由共用 OHLCV 計算 24 類技術指標（MA/EMA/KD/MACD/RSI/...）
├── tradingnote_finmind.py      # 核心：FinMind API（本益比/殖利率/三大法人/融資融券等），僅 GUI 使用
├── tradingnote_concepts.py     # 核心：概念股分類（讀 concepts.json，人工維護、非 API 資料）
├── concepts.json                # 人工維護的概念股清單，跟 trade-journal/themes.json 無關、不共用
├── tradingnote_taifex.py       # 核心：TAIFEX 期貨每日行情＋大額交易人未沖銷部位（含歷史）
├── tradingnote_http.py         # 核心：共用 HTTP／數值解析工具
├── tradingnote_cache.py        # 核心：共用檔案／記憶體 TTL 快取工具（含 fetch_with_file_cache）
├── tradingnote_api_config.py   # 核心：集中 TWSE/TPEx/FinMind/TAIFEX 端點網址（2026-09-15 新增）
├── tradingnote_paths.py        # 核心：GUI 共用的檔案路徑（AppPaths／APP_PATHS）
├── tradingnote_tasks.py        # 核心：GUI 背景執行緒任務共用 helper
├── tools/                       # 開發／維護用獨立腳本（不屬於 app 本體）
│   ├── refresh_concepts.py      # 從官方資料重建 concepts.json
│   ├── generate_concept_md.py   # 產生 docs/CONCEPT.MD 概念股說明文件
│   ├── bench_chart_loading.py   # 圖表建立效能基準
│   └── claude.bat               # Windows：在專案根目錄開 Claude Code
├── docs/                        # CONCEPT.MD（自動產生）、GEMINI.md（FinMind API 參考）
├── tradingnote_gui.py           # GUI 進入點：TradingNoteWindow 外殼（導覽／頁面堆疊／狀態列）＋ main()
├── ui/                           # GUI design system + reusable components（2026-09-15 新增，進行中）
│   ├── pages/institutional_flow_page.py # 「法人資金流去哪？」頁（2026-09-26）
│   ├── tabs/                    # 其餘四個分頁的 TradingNoteWindow mixin（flow／stocks／futures／settings）
│   ├── dialogs/                 # progress／stock_detail／futures／trading_date 對話框
│   ├── charts/                  # flow_chart.py（泡泡圖、法人方向圖）、detail.py（個股 8 張籌碼圖＋技術分析＋DetailChartPanel）
│   ├── stock_charts.py          # StockChart／ComparisonWidget／LazyTabBuilder 圖表基礎元件
│   ├── app_paths.py             # GUI 用的 data/ 檔案路徑（以 app_paths.X 存取，測試從這裡覆寫）
│   ├── widgets.py               # accent_button／版面清空／螢幕適配尺寸／DialogBase
│   ├── badges.py                # 趨勢／籌碼徽章與資金流向洞察文字
│   ├── workers.py               # 回補／重新整理／啟動預載的背景流程
│   ├── theme.py                 # 顏色／字型／全域 QSS token（含 dark mode、TONE_COLORS）
│   ├── format.py                # gain_loss_color()、金額／日期格式化等顯示用 helper
│   └── components/
│       ├── stat_card.py         # StatCard(title/value/unit/change/status)
│       ├── signal_badge.py      # SignalBadge(text, tone)
│       ├── section_card.py      # SectionCard(title, description) + body_layout
│       └── insight_card.py      # InsightCard(headline, detail, tone)：rule-based 數據轉敘述
├── ARCHITECTURE.md               # 本專案架構文件（模組邊界／依賴方向／資料流，2026-09-15 重寫）
└── data/                         # 執行時自動建立，git 已忽略（.gitignore）
    ├── price_cache.json          # 全市場收盤價快取（30分鐘 TTL）
    ├── settings.json             # auto_check_continuity、finmind_token、backfill_target_days 等本機設定
    └── history.db                # SQLite：股票歷史價格／產業分類／估值 + 期貨大額交易人歷史
                                   #（2026-12-10 起 strategies／tags／trades／trade_executions／
                                   # trade_tags／trade_analytics 等舊「部位紀錄」表仍實際存在於既有
                                   # 使用者的 history.db 裡，但程式碼已不再讀寫，純歷史殘留）
```

## GUI 現況：四個分頁（左側導覽列，2026-09-14 由上方分頁改版；2026-10-13「法人資金流去哪？」併進資金流向；2026-12-09 刪除交易週誌分頁；2026-12-10 刪除部位紀錄分頁與底下整個交易／部位資料層）
1. **資金流向分析**（預設頁）：pyqtgraph 泡泡圖，2026-09-16 改版——**泡泡填色＝所屬分類**（`_category_color()`，依名稱雜湊決定色相，同一分類永遠同一顏色，跟下方清單「分類」欄的色塊 icon 對照一致）、**外框顏色＝方向**（原本整顆泡泡只有紅/綠/灰三色代表當日量價方向，現在改成外框加粗表達，填色跟方向分開兩個視覺通道）。`ScatterPlotItem` 加 `antialias=False`（只針對這個 widget，不動全域抗鋸齒設定）修正 hover 時的卡頓。可觸控板/滾輪縮放平移，點擊泡泡看該產業前十大成分股；工具列「泡泡圖模式」三選一：「動能」（X＝N日累積漲跌%、Y＝量比）／「估值」（X＝最新一筆 PER/PBR 加權中位數、Y＝近5日均額÷近20日均額）／**「主力同步買超」**（新增，X＝三大法人方向一致性分數 -3～+3、Y＝三大法人合計買賣超金額億元，外框依一致性分數而非當日漲跌決定；資料僅反映最新一筆三大法人快照，不受「流向區間」影響，見下方已知缺口）。三種模式都有四象限淡色底與 hover 解讀。下方按分類切換：資金動向清單（「分類」欄已加色塊 icon）、產業熱度排行、個股資金流入前50、個股量比異常清單。另有「法人方向」子頁：從 TWSE T86、TPEx `tpex_3insti_daily_trading` 取得全市場真實淨買賣股數，依族群聚合後以三張左右發散圖顯示外資／投信／自營商（真實買賣超，淨額為股數×收盤價估算，跟新的「主力同步買超」泡泡模式共用同一份 `dashboard.institutional_flow`）。日期選擇一律用日曆式起始日期選擇器，沒有歷史資料的日期反白不能選，結束日固定今天／最新資料。
2. **法人資金流去哪？**（2026-09-26 新增；2026-10-13 起不再是獨立分頁，是「資金流向」頁「顯示分類」裡的一個按鈕，`ui/pages/institutional_flow_page.py`）：讀 `tradingnote_institutional_history` 預先算好的表。上方盤後結論（一句摘要＋外資／投信／自營商／合計四張 StatCard，金額採交易所公布值）；下方四個分類按鈕切換：法人資金流向泡泡圖（X＝近 5 日、Y＝加速流入、大小可切成交金額／近 20 日絕對值，可展開「過去 30 天」）、今日法人買賣榜、近 5 日土洋操作、可排序熱力圖；右側「法人」切換合計／外資／投信／自營。點泡泡或熱力圖列開 `SectorDetailDialog`（30 日柱狀＋累計線、成分股表）。資料日期下拉只列有資料的交易日；「更新法人資料」背景跑 `ih.backfill()`。
3. **個股**：`QTreeWidget` 依產業族群列出全市場約1700檔股票，選取項目即時顯示右側摘要卡（含趨勢/動能/量能徽章），雙擊叫 FinMind API 查本益比/殖利率/股價淨值比/三大法人（`StockDetailDialog`，同樣有趨勢徽章）。彈窗「顯示完整籌碼面資訊」按鈕點下去才查詳細資料＋分頁（歷史股價／三大法人／法人分別／融資融券／VPT／MFI／借券賣出餘額／借券成交／技術分析，共 8 張圖；**2026-12-10**：歷史股價圖原本會疊加使用者自己的買賣點，隨「部位紀錄」分頁與底下交易資料層一起移除），技術分析可切換 KD／MACD／均線／RSI 等 24 類指標（純本地 SQLite 計算，不額外呼叫 API）。**2026-12-10（下午）**：「歷史股價」分頁加「趨勢線／K線」切換鍵（只有這張圖有，其餘 7 張明細圖是單一數值序列、沒有 OHLC，K線切換對它們沒有意義），K 線由 `ui/charts/base.py` 的 `CandlestickItem`（自製，pyqtgraph 沒有內建）畫，資料來源跟原本收盤價線一樣（FinMind 技術指標路徑，約 150 個交易日），只是這次才把本來就有、沒被畫出來的 open/high/low 用上。
4. **期貨**：預設列出 TAIFEX 全部期貨商品盤後行情，搜尋框輸入才篩選。「標的」欄對照股票期貨標的、大額前10買/賣/淨/買佔比摘要欄；點選某列看完整大額未沖銷部位明細＋趨勢圖，雙擊開大彈窗。大額歷史由背景自動回補（綁定「設定」頁回補天數）。細節較多，見 `CHANGELOG.md` 2026-08-14 那幾則。
5. **設定**：自動檢測開關、回補天數（TWSE／TPEX／期貨大額交易人歷史共用）、回補按鈕。**沒有 FinMind API Token 輸入欄**（見下方「已知缺口」）。

## 已知缺口
- **「設定」頁沒有 FinMind API Token 輸入欄**：`finmind_token` 只能手動編輯 `data/settings.json`，且 GUI 裡有處提示文字會叫使用者「請先在『設定』分頁填入 FinMind API Token」——這個欄位不存在，會誤導使用者。
- **架構層級的技術債**（GUI 對話框樣板碼重複、紅綠上色邏輯重複、SQLite 連線邏輯重複等）：詳見 `ARCHITECTURE.md`「已知架構債務」一節。
- **泡泡圖大小是「資金比重%」（絕對金額線性換算）**，還不是能凸顯「小市值但爆量」的相對指標；要做的話需要改用量比之類的相對值決定泡泡半徑。
- **「主力同步買超」泡泡模式只有在流向區間每一天都已回補（`scripts/backfill.py`）時才是區間加總**，否則退回最新一筆快照；GUI 畫面上沒有標示目前用的是哪一種。
- **`_category_color()` 用雜湊值決定色相，不保證任意兩個分類色相距離夠遠**：官方產業約35個分類時實測約 34/35 顏色可視覺區分（1 組偶爾撞色），分類數更多（概念主題/價值鏈細分類數百個）時撞色機率更高；如果使用者回饋易讀性不夠，可以調整 `_category_color()` 的飽和度/明度參數，或改成依實際出現的分類數量動態分配色相。
- 只有 EOD（收盤）/ 盤後資料，非即時報價——刻意選擇，見 `CHANGELOG.md`。
- 一批「已驗證邏輯，但未實機開 GUI 目視驗證」的歷史紀錄散落在 `CHANGELOG.md` 各條目裡（EPS 欄位、視窗放大鈕、泡泡圖近N日修正等），是驗證債務，不是功能缺口，需要時去 `CHANGELOG.md` 逐條找。
- **`gc.disable()` 是根據兩次實機重現的證據（都停在「Garbage-collecting」）做出的緩解措施，不是 100% 證實的根因**：如果之後還是遇到閃退（`PYTHONFAULTHANDLER=1` 執行 `tradingnote_gui.py` 可以重現堆疊），代表還有別的觸發路徑，需要繼續查；見 `CHANGELOG.md` 2026-09-17（續4）。
- **「法人資金流去哪？」目前只有 2026-08-06～2026-09-24（34 個交易日）的資料**：`scripts/backfill.py` 跑 60 天目標時，更早的日期全部收到 HTTP 307/308 redirect（見上方必讀簡介、`data/backfill_run.log`），推測是 TWSE／TPEx 端點的節流機制，沒有進一步查是哪個端點、要多久解除；之後重跑會自動跳過已完成的 34 天、只補缺口。

## GUI Design System 重構（進行中，2026-09-15 啟動）
user 提出完整規格：把 `tradingnote_gui.py` 拆成 `ui/theme.py`＋`ui/components/`＋`ui/pages/`＋`ui/widgets/`，建立 StatCard／SectionCard／SignalBadge／InsightCard／StockHeader 等 reusable component，最終讓首頁變成 progressive-disclosure 的現代分析 dashboard。明確要求**不要一次全部重寫**，小步進行，每輪都要確認 GUI 仍可啟動、既有功能不變。

**已完成**：
- `ui/theme.py`（顏色／字型／QSS）、`ui/format.py`（`gain_loss_color()`，取代 11 處重複三元式）、`ui/components/stat_card.py`（`StatCard`，支援 `bordered=False`／`title=None` 給嵌入既有 `stockHero` 容器用）。已換掉：「資金流向」分頁的今日偏流入/偏流出/成交最活躍三張卡、`StockDetailDialog` hero 價格區（原本第三處「交易週誌」的 `stock_preview_price` 已隨 2026-12-09 該分頁刪除一併移除）。
- **Dark mode 已拍板並套用**（2026-09-15 續4）：background `#0F1115`／card `#181B21`（token 名稱 `COLOR_CARD_BG`）／border `#292E38`／主要文字 `#F1F3F5`／次要文字 `#9DA5B4`／accent `#3B82F6`（hover 更亮 `#5B9DF9`，深色底下要「更亮」而非更暗，跟淺色主題方向相反）。QSS 裡原本約 20 處直接寫死的淺色 hex（白色輸入框、表格、下拉選單、disabled、選取底色、泡泡圖四象限底色等）已全部改用 token。
- `assets/chevron-down-dark.svg`／`chevron-up-dark.svg`：下拉選單箭頭原本是給淺色底設計的深色描邊，深色底下會看不清楚，新增了淺色描邊版本。
- `ui/components/signal_badge.py`（`SignalBadge`，tone=positive/negative/info/warning/special/neutral，色彩對照表在 `ui/theme.py` 的 `TONE_COLORS`，`InsightCard` 共用同一份）。用法：「資金流向」分頁泡泡圖圖例（偏流入/偏流出/中性三個徽章，取代原本一句話說明顏色）。
- `ui/components/section_card.py`（`SectionCard`，標題＋描述＋`body_layout` 讓呼叫端塞內容，沿用 `summaryCard` 卡片樣式）。用法：「法人方向」子頁整個包進一張卡（原本是頁面上直接鋪標題+提示+三張圖，沒有卡片邊界）。
- `ui/components/insight_card.py`（`InsightCard`，headline＋detail，rule-based 不接 LLM）。用法：`ui/badges.py` 的 `_flow_momentum_insight()`——從族群資金流向資料（量比≥1.5 且當日漲跌 |%|≥0.5 才夠格參與）挑出當天最極端的一筆量價訊號，生成一句話（例如「資金動能增強：{族群}今日成交量為近期均量的X倍，且價格同步走強」），沒有夠格的族群時顯示中性的「暫無明顯資金訊號」，不留白。放在「資金流向」分頁 StatCard 下方。
- **正綠負紅→正紅負綠**（2026-09-15 續7，已拍板並套用）：`COLOR_GAIN`/`COLOR_LOSS`（含對應的 `_TINT`）兩組 hex 直接對調，改成台灣市場「漲紅跌綠」慣例。因為所有呼叫端都是透過 `gain_loss_color()`／常數名稱取色，不是寫死 RGB，這次全部自動套用到全部畫面（個股漲跌、三大法人買賣超、大額交易人淨部位、資金流向徽章、泡泡圖四象限），沒有另外改任何呼叫端程式碼。
- **`SignalBadge` 推廣到「個股概覽」**（2026-09-15 續8／續9；2026-09-23 加量價背離＋籌碼徽章）：`ui/badges.py` 的 `_stock_trend_badges()` 解讀既有本地技術指標（`tradingnote_technical.calculate_indicators`，MA20／RSI(14)／量比 20），並交叉判斷第 4 個「量價背離」標籤，沒有新增指標計算，資料不足時顯示一致的「歷史資料不足...」空狀態文字。用在兩處：(1) `StockDetailDialog`（雙擊個股彈出的視窗）hero 下方；(2)「個股查詢」分頁右側 `stock_preview` 摘要面板，選取清單項目時即時更新。兩處共用 `_populate_badge_row()`／`_clear_layout()` 兩個 helper，不是各自重複一份 build/clear 邏輯（`_populate_badge_row` 原名 `_populate_trend_badge_row`，2026-09-23 改成接受已算好的 badges 列表，讓 `_chip_momentum_badges()` 也能共用同一個 render helper）。`StockDetailDialog` 另外新增 `chip_row`，顯示 `_chip_momentum_badges()`（籌碼方向同步分數／連買連賣天數／融資餘額變化），資料來自既有的 background fetch，沒有 FinMind token 時顯示空狀態。

**還沒做**（下一輪候選，任選其一即可，不用照順序）：
- `SectionCard`／`InsightCard` 目前都只各用在一處，還沒推廣到其他頁面。
- 泡泡圖／VPT／MFI／融資融券等 pyqtgraph 圖表系列色（`ui/charts/` 裡還有一批 `#1f77b4`／`#2ca02c` 之類的分類色，屬於資料序列配色，不是介面底色，這次刻意沒動）。
- Sidebar 分組（市場／分析／交易／資料）、Dashboard／個股頁的 progressive disclosure 重做——規格中風險較高、影響面較大的部分，建議等 component 庫更完整再做。

## 圖表架構統整：第一~三階段（2026-09-17，已完成，暫停在此重新評估）
使用者提出 7 階段圖表架構統整計畫（共用生命週期、延遲建立、統一資料模型…），
雙方同意先做到第三階段（延遲建立／延遲繪製）就停下來重新量測，**已完成**；
第四階段以後（統一資料模型、搬移全部繪圖函式、納入泡泡圖/期貨圖表）先不做，
除非之後發現還有必要。完整計畫見
`C:\Users\Evan\.claude\plans\read-tradingnote-handoff-md-virtual-hopcroft.md`。

**第一階段（效能基準）**：新增 `bench_chart_loading.py`（現已移到 `tools/`，
`QT_QPA_PLATFORM=offscreen`＋合成資料，不打任何 API）。量到「個股完整籌碼」
／「部位紀錄」詳細資訊當時都是一次建立＋populate 全部 8 張明細圖＋技術分析＋
雙資料比較（共 10 個 `StockChart` 實例），`PositionRecordPage`（其實是
`TradingNoteWindow._build_position_detail_section`）完全沒有延遲，一開部位
紀錄頁就建立，不管使用者有沒有選取任何一筆部位；且**光是 10 個空白
`StockChart()` 的建構就佔總成本 7 成左右**，填圖只佔約 3 成——確立階段三
的重點必須是「延遲建立 widget 本身」，不能只延遲填圖。

**第二階段（共用小工具）**：`ui/stock_charts.py` 新增 `apply_chart_theme()`／
`set_date_ticks()`，取代 `tradingnote_gui.py` 裡 6+／9+ 處逐字重複的主題設定
／日期軸 tick 計算；新增 8 個 `_xxx_chart_series(data)`（比照既有
`_technical_comparison_sources()` 寫法），直接從原始資料算「雙資料比較」可用
的序列，不依賴對應的 `StockChart` 是否已建立——這是階段三讓「雙資料比較」
分頁能獨立於其他 8 個分頁的前提。新增測試
`test_chart_series_helpers_match_populated_chart_series`（`test_stock_charts.py`）
驗證這 8 個函式跟「先 populate 真正的 StockChart 再讀 `.series()`」逐一比對
完全一致。

**第三階段（延遲建立＋延遲繪製）**：`ui/stock_charts.py` 新增通用
`LazyTabBuilder`（包裝 `QTabWidget`：分頁標籤一次建好，每個分頁的內容延遲到
第一次切到才建立，換資料源時 `reset()`＋`activate_current()` 只重新
populate 目前作用中的分頁，不強迫重建全部）。`tradingnote_gui.py` 新增
`DetailChartPanel`（8 明細圖＋技術分析＋雙資料比較共 10 分頁，`StockDetailDialog`
與 `TradingNoteWindow` 的部位詳細區塊共用同一份），取代原本的
`_render_detail_block`（拆成純文字的 `_render_detail_summary` ＋
`DetailChartPanel.set_data()`）。新增測試 `LazyTabBuilderTests`／
`DetailChartPanelTests`（`test_stock_charts.py`）驗證：只有作用中分頁建立
widget、切分頁不重建、`reset()` 後已建立的 widget 只重新 populate 不重建、
「雙資料比較」在其他 8 個分頁都沒被造訪過的情況下依然正確。另外用一支
一次性 smoke script（未保留，僅本次驗證用）以合成資料端到端跑過
`StockDetailDialog`（monkeypatch 掉 FinMind 網路呼叫與快取檔案 I/O），確認
真正接線（按鈕點擊→建立面板→背景資料回來→切分頁→雙資料比較）沒有問題。

**效能基準數字對照**（150 個交易日合成資料，每項 20 次取平均，本機量測，
不同機器絕對值會不同，僅供相對比較）：
| 量測項目 | 第一階段（改前） | 第三階段（改後） |
|---|---|---|
| 完整籌碼／部位詳細單次「開啟並顯示資料」總成本 | 335.03ms | **29.93ms**（`DetailChartPanel` 只建立目前作用中分頁） |
| 如果使用者依序切過全部 10 個分頁 | （同上，全部一次做完） | 370.31ms（跟改前總成本量級相近，符合預期——只是把成本從「開啟當下」延到「使用者實際切過去的當下」，沒有魔法省掉工作量，但大多數時候使用者不會切完全部 10 個分頁） |

「開啟並顯示資料」的成本降到約原本的 1/11——`PositionRecordPage` 這邊影響
最大：原本不管有沒有選部位都要付出約 335ms 建立全部 10 張圖，現在只有真的
被選取、且使用者切到的分頁才建立。原始數字存在 `bench_results_baseline.json`
／`bench_results_after_phase3.json`（未進 git，重跑
`python tools/bench_chart_loading.py <label>` 會覆寫/新增同名檔案）。

**未做（誠實揭露）**：沒有在這個環境用滑鼠實際操作驗證主觀「順不順」，改用
offscreen 腳本斷言＋一次性 smoke script 確認接線正確；`PositionRecordPage`
在同一次視窗開啟期間反覆切換部位的長時間穩定性（例如切 50 次會不會有殘留
物件／記憶體成長）沒有驗證；第四階段以後（統一資料模型、搬移繪圖函式、
納入泡泡圖/期貨圖表）維持原樣，沒有動。

## 目前實際尚未 commit 的異動
以 `git status` 為準。2026-12-16 這輪把興櫃頁、即時看盤嵌入頁、量價法人選股、盤中登入按鈕一起提交。列表股價的修正在旁邊的 `../esun`，那個目錄沒有 git，沒有進這個 repo。先前圖表抽離、雙資料比較與延遲建立已在現有提交內。

## 如果要繼續開發，建議先讀
1. 這份 `STATUS.md`（現況最新）
2. `ARCHITECTURE.md`（模組邊界、依賴方向、資料流、跨模組共用慣例——2026-09-15 已重寫）
3. `tradingnote_gui.py`（視窗外殼與進入點）＋ `ui/tabs/`（各分頁實作）
4. 需要某個功能當初為什麼這樣做、驗證過什麼：`CHANGELOG.md`（按日期找對應條目）
