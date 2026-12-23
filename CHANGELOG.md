# tradingnote 變更記錄（CHANGELOG.md）

## 2026-12-23 每日選股新增收盤站上月線

- 第四項條件為篩選日收盤價嚴格高於 20 日均線，沿用同一份月線指標；收盤價或月線缺值、兩者相等均不通過。
- 正式資料重跑 2026-12-22，收盤站上月線 1,134 檔，四項條件全通過 65 檔（原 77 檔）。13 項選股與量價法人測試通過，覆蓋前三項通過但收盤低於月線的個股。

## 2026-12-23 每日選股新增月線年線多頭排列

- 新規則為 MA20 > MA240，使用篩選日及以前的收盤價計算。240 日資料不足、兩線相等皆不通過。延長均線查詢範圍，原有 5 日上彎、量比及 MFI 仍採原短期資料區間。
- 資金流向頁讀取目前規則顯示條件與通過檔數；最新日期若仍是舊規則結果會重篩，歷史資料標示當時的篩選狀態。每日排程沿用同一份規則。
- 正式資料重跑 2026-12-22，母體 1,995 檔、單獨符合新增條件 313 檔、三項全通過 77 檔。13 項選股與量價法人測試、Qt 離屏區塊檢查及 Python 語法檢查通過。

## 2026-12-23 即時看盤分時圖整合成交量

- 修改 `../esun` 內嵌頁，分時價格線下方顯示每分鐘成交量柱，同一時間軸可同步縮放與平移。沿用已保存分鐘 OHLCV，盤中以累計量增量暫估及背景補抓校正，股票與期權日夜盤均適用。
- esun 後端 60、前端 28 項及 JS 語法檢查通過，尚未實盤／實際內嵌網頁驗證。本輪 TradingNote 僅交接文件異動。

## 2026-12-22 即時行情重構第一階段

- esun 共用 `app/market_data.py`，網頁與個股介面統一價格、日期、成交時間和數量解析。分時圖選股及重連改用一次歷史查詢，台北時間顯示，期權以 08:00 分組。TradingNote 本階段只有文件異動。
- esun 後端 59、前端 23、TradingNote 46 項通過。未實盤驗證或量測多窗效能。重啟 esun 並重新載入內嵌頁套用。
- 原本兩邊對缺欄位、無效價格及毫秒紀錄處理不同。現在依有效現價、收盤價、最後成交價回退，依成交、收盤、最後更新時間取值。來源日期優先，缺時間不以本機時間補造走勢。網頁顯示原始量，個股 API 換算為股。
- 新增 refresh=true 選項，原歷史查詢預設唯讀。後端排序、同秒去重並裁切五日，保留離線及磁碟故障回退。共用測資驗證跨午夜、重啟與新報價優先。舊 SQLite 與 JSONL 沿用。

## 2026-12-22 單股監控可同時開多個視窗

- 原本入口只喚回同一個視窗，且 esun 全域只監控一檔。現在每次開新視窗並賦予獨立 monitor ID；esun 按 ID 管理商品、明細、門檻與紀錄，WebSocket 訊息只送回對應視窗。
- 同商品共用上游訂閱，停止或關閉其中一個不影響其他視窗。關窗取消背景探測並卸載網頁，後端斷線保留 30 秒供重連，逾時釋放。
- TradingNote 8 項視窗相關測試、esun 53 項後端與 20 項前端及 JS 語法檢查通過。涵蓋多視窗開關、ID 隔離、共享訂閱、個別門檻／紀錄與重連；尚未實盤／真實雙 WebEngine 操作驗證，需重啟兩個程式。


Append-only 的歷史變更記錄，新的加在最上面（跟以前 HANDOFF.md 的慣例一樣）。**這份文件只用來查歷史脈絡／某個改動當時的驗證細節，不代表現在的狀態**——現在的狀態、已知缺口、還沒做的事看 `STATUS.md`。

寫新entry時的慣例：標題用 `## YYYY-MM-DD 標題`；內容包含動機／改法／驗證方式，`**未做**`／`**沒有**` 標出沒驗證到的部分，不要為了好看而省略。

---

## 2026-12-22 個股查詢與看盤統一使用 esun

**改法**：esun 新增 `/api/stock/{symbol}` 組合報價與分鐘資料及 `/api/health` 服務識別。`app/stock_data.py` 在後端轉換標準欄位、台北時間與成交股數；自選股共用 MarketFeed 串流，其他股票走 REST 短快取，查詢不修改自選清單。SQLite 新增 metadata 表保留市場與商品類型，避免已存資料換算單位錯誤；未知單位不猜測。斷線回退、報價與分鐘錯誤獨立回報，REST 不覆蓋重連後新串流。

TradingNote 個股視窗一次呼叫 `fetch_live_snapshot`，設定頁與看盤頁共用網址及 esun 啟動指令。原生圖表維持 30 秒刷新，報價失敗仍可顯示已存分鐘；狀態列保留真實日期與模擬環境。README 與 ARCHITECTURE 已更新，intraday-screener 仍是獨立工具。原有本機 socket 測試改用 HTTP 回應模擬，避免沙盒綁定與主機名稱解析限制。

**驗證**：TradingNote `test_tradingnote_intraday.py`、`test_tradingnote_esun_board.py`、`test_stock_charts.py` 共 45 項通過；esun 後端共 37 項、前端 14 項通過，合計 96 項。尚未實盤驗證；需重啟兩支程式。舊自訂 `TRADINGNOTE_INTRADAY_URL` 若指向 8010，需移除或改到 esun。兩個 repository 本輪變更尚未提交。

## 2026-12-22 esun 納入 Git 並保存分鐘線

**改法**：旁邊 esun 建立獨立 Git `main`，完成基準 `0b5dee8` 與功能提交 `58ccd13`，尚未設定遠端。排除實際設定、憑證、SDK 安裝包、虛擬環境、自選股及行情資料。新增 SQLite `data/minutes.sqlite3`，保存分鐘 OHLCV，依市場／代號／時間更新同分鐘資料並保留舊日期。背景約每分鐘補抓自選股，分鐘 API 查詢同樣落盤；近 5 日圖合併已存分鐘與原有 JSONL。玉山失敗退回已存資料、磁碟失敗顯示提示。

**驗證**：esun 後端 27 項、前端 14 項及 JS 語法檢查通過，涵蓋重啟、跨日、去重、併發寫入、端點與背景補抓。尚未實盤驗證，需重啟 esun 與 TradingNote。最後收盤分鐘需保持程式運行至補抓完成；未新增過去缺漏日期或期貨夜盤補抓。TradingNote 本輪只有交接文件修改。

## 2026-12-22 分時走勢先向玉山補齊當日分鐘資料

**動機**：中途啟動看盤程式時，本機只記得到啟動後的價格，早盤分時線會缺一段。

**改法**：修改 `../esun/app/esun_client.py`，明確要求當日 1 分 K、時間升冪，快取區分股票與期貨。`static/app.js` 選股時並行載入本機近 5 日紀錄與 `/api/candles/{symbol}?kind=...&timeframe=intraday`，以分鐘 K 收盤價補線；依來源時間排序、去重，載入期間收到的推播最後合併。後續報價以來源成交時間接線，不把收盤價畫到電腦現在的時間。WebSocket 重連時重載分鐘資料。請求序號避免切股或重連的舊回應蓋掉新圖；失敗時提示並保留本機與即時資料。近 5 日裁切依台北日期計算。

**驗證**：`node --test tests/test_live_daily.cjs` 共 13 項通過，新增中途開啟補早盤、載入中推播、查詢失敗、無成交空回應、切股競態、重連刷新、5 日裁切。`node --check static/app.js` 通過。esun `.venv/bin/python -m unittest discover -s tests -p 'test_*.py'` 共 17 項通過，新增 1 分 K 參數與市場快取隔離測試。

**套用與限制**：重啟 esun 看盤程式及 TradingNote 後套用。尚未使用真實盤中 API 資料驗證。功能與測試位於 esun，不在 TradingNote Git。

## 2026-12-22 即時看盤日 K 納入當日報價

**動機**：即時看盤選股時只載入一次歷史日 K，後續 WebSocket 報價只更新分時線，今天的 K 棒無法隨盤中變化。

**改法**：修改旁邊 `../esun`。`app/market_feed.py` 在自選股資料列補上開盤價、來源交易日與成交時間。`static/app.js` 在歷史日 K 載入後合併最新報價；收到報價時追加或更新該交易日 K 棒與累計量，並用同一組收盤價計算 MA5/20/60。日期使用來源交易日或時間戳轉台北日期，不使用電腦當日日期替代。保留已知開盤價與高低範圍；缺交易日或新棒缺開盤價不補假資料。舊股票／舊載入請求回應不覆蓋目前日 K。

**驗證**：`node --test tests/test_live_daily.cjs` 7 項通過，涵蓋今日新增、同日更新、跨日、舊報價、缺資料、台北時區、量與均線、載入期間新報價與切股競態；`node --check static/app.js` 通過。esun `.venv/bin/python -m unittest discover -s tests -p 'test_*.py'` 16 項通過（含新增開盤價與來源日期傳遞測試）。

**套用與限制**：需要重啟 esun 看盤程式並重新載入 TradingNote 的內嵌頁。尚未在真實盤中確認。功能修改與測試都在 esun，沒有納入 TradingNote Git。

## 2026-12-18 看盤程式新增單一股票即時明細

**動機**：要在看盤畫面集中看一檔的逐筆，並用可調門檻標出疑似拆單、固定間隔、極速同向、試單、冰山與五檔抽單，方便盤中看滑價。

**改法**：改旁邊的 `../esun`。新增 `app/tick_monitor.py`，不連線。`market_feed.py` 只對目前監控的代號加訂 `trades` 和 `books`。畫面在看盤頁下方，暫停只停畫面。缺時間精度或五檔時，對應偵測自動停用並寫在看板上。`size` 用來源原始值。紀錄是可開關的 JSONL。

**驗證**：`.venv/bin/python -m unittest tests.test_tick_monitor tests.test_market_feed_quotes` 12 項通過。`scripts/replay_tick_monitor.py` 9 項通過，涵蓋同量拆單、499 中性提示、固定間隔、極速同向與整秒停用、試單、未知方向、冰山回補、抽單與價差、試撮不進統計。

**未做**：沒有在開盤連線上訂閱一檔真的逐筆；正在跑的看盤行程要重開才會載入後端。

**接到 TradingNote**：`ui/pages/live_board_page.py` 在「即時看盤」加上「自選股／單股明細」。單股明細把內嵌頁開到 `#tick`，看盤頁只顯示逐筆區塊。網址組在 `tradingnote_esun_board.board_view_url`。驗證：`QT_QPA_PLATFORM=offscreen /opt/homebrew/bin/python3.12 -m unittest test_tradingnote_esun_board.py`。

## 2026-12-21 分時走勢累積滿 5 日才丟掉最早一天

**動機**：分時走勢在重選股票或重開畫面時只剩當下這一點，隔日也不留前幾天。

**改法**：圖改讀自選股即時價紀錄。`load_recent_points` 只取最近 5 個有檔案的日期。前端選股時先載入這段，之後的即時價繼續接上。未滿 5 日不丟資料。

**驗證**：`../esun` 的 `tests/test_quote_journal.py` 裡，6 個日期只回傳後 5 日，同一秒兩筆收成一點。

**未做**：沒有在開盤畫面上看過跨日的線。看盤程式要重開。

## 2026-12-21 單股異常監控改為獨立視窗

**動機**：逐筆監控和自選股擠在同一頁，切換時不好同時看。

**改法**：新增 `ui/pages/tick_monitor_window.py`。左側「單股監控」和即時看盤上的按鈕都會打開這個視窗。視窗內嵌看盤頁 `#tick`。即時看盤頁拿掉「自選股／單股明細」切換。

**驗證**：`QT_QPA_PLATFORM=offscreen /opt/homebrew/bin/python3.12 -m unittest test_tradingnote_esun_board.py`。

**未做**：沒有在桌面上實際並排兩個視窗看盤。

## 2026-12-21 自選股即時價留下紀錄，切換不再清空

**動機**：自選股盤中價格要能事後對。切「自選股／單股明細」或再按一次監控，畫面和明細會被清掉。

**改法**：esun 每收到一筆自選股報價，就背景追加到 `data/watch_quotes/日期/代號.jsonl`，欄位是時間、現價、漲跌、漲跌幅、量、高、低。沒有現價的更新不寫。切換模式改成只改 `#tick`，不重載內嵌頁。同一檔已在監控時不再 `reset`。瀏覽器重連時後端把還留著的明細用 `restore` 交回。

**驗證**：`../esun` 的 `tests/test_quote_journal.py`，以及 TradingNote 的 `test_tradingnote_esun_board.py` 切換測試改為確認只執行 hash 腳本、沒有重設網址。

**未做**：沒有在開盤時看檔案是否持續增加；看盤程式要重開才會載入這次後端。

---

## 2026-12-16 即時看盤列表股價會跟著盤中更新

**動機**：即時看盤的自選股列表股價停住，右側五檔和成交明細還會動。

**改法**：改的是旁邊的看盤程式 `../esun`，不是 TradingNote 本體。玉山 aggregates 盤中推播的事件名稱是 `data`，`app/market_feed.py` 先前只收 `snapshot` 和 `aggregates`，所以列表一直停在訂閱當下那一筆 REST 快照。現在 `data`（頻道是 aggregates，或訊息沒帶頻道）會併進該列再推給瀏覽器；沒帶現價的更新不會清掉上一筆現價。現價沒有 `lastPrice` 時改看收盤價，再沒有才用最後一筆成交價。`quote_cli.py` 的過濾條件一併改掉。五檔和成交明細本來就用 REST 輪詢，所以不受這個事件名稱影響。

**驗證**：在 `../esun` 執行 `.venv/bin/python -m unittest tests.test_market_feed_quotes`，3 項通過。涵蓋盤中 `data` 會改列表現價、trades／books／heartbeat 不改列表、缺現價的更新保留上一筆、只有 `lastTrade.price` 時列表用那筆成交價。

**未做**：看盤程式當時還開著舊行程（port 8000），沒有重開，也沒有在交易時段看列表數字真的跳動。

---

## 2026-12-15 興櫃標題欄可點欄名排序

**動機**：排列只放在工具列的兩個選項。要直接點標題欄，依那一欄的題目排。

**改法**：拿掉「排列」下拉。`QTreeWidget` 標題可點，`sort_esb()` 依欄位排，缺值放最後。名稱、代號第一次點由小到大；現價、漲跌、漲跌%、估算市值、成交量第一次點由大到小。再點同一欄就顛倒。標題上的箭頭跟方向一致。不用 Qt 依顯示文字排序，避免「億／萬」和「—」排錯。

**驗證**：`/opt/homebrew/bin/python3.12 -m unittest test_tradingnote_esb.py` 裡點估算市值欄會把市值大的放前面，再點一次顛倒，點代號欄則依代號由小到大。

**未做**：沒有在桌面程式用滑鼠點過標題欄。

---

## 2026-12-15 興櫃頁可依估算市值排列

**動機**：興櫃頁原本只依漲跌幅排。要多一種看法，把規模大的排在前面。

**改法**：估算市值＝（實收資本額 ÷ 普通股面額 − 特別股股數）× 現價。面額來自公司基本資料的「新台幣 N 元」；寫「無面額」、或扣完特別股沒有正股數時不估，排在最後。清單多一欄，工具列「排列」可在漲跌幅和估算市值之間切換。

**驗證**：`/opt/homebrew/bin/python3.12 -m unittest test_tradingnote_esb.py`。

**未做**：沒有用今天的富味鄉實收資本額對過畫面上的億元數字。特別股若面額和普通股不同，這個估算會偏。

---

## 2026-12-15 興櫃漲跌與查詢獨立成頁

**動機**：興櫃先被放進個股查詢的產業樹。漲跌算法和查詢應該自己一個模組，不要跟上市上櫃混在同一份行情和名冊。

**改法**：新增 `tradingnote_esb.py`。`build_esb_board()` 用最後成交價（沒有則用均價）減前一日均價算出漲跌和漲跌幅，漲幅大的排前面；公司名單失敗時仍用行情列。`ui/pages/esb_page.py` 是左側「興櫃」頁，可搜尋代號或名稱，選一列看最高、最低、均價、前一日均價。`get_market_snapshot()` 不再抓興櫃，讀舊快取時略過 `market == ESB`。產業名冊不再寫入興櫃；若資料庫裡已經有，`get_industry_directory()` 會刪掉那些列。

**驗證**：`/opt/homebrew/bin/python3.12 -m unittest test_tradingnote_esb.py`。

**未做**：沒有打開桌面程式點過「興櫃」頁，也沒有對今天的櫃買數字核對過漲跌幅。

---

## 2026-12-15 個股查詢納入興櫃，自成一類

**動機**：行情和名冊只有上市、上櫃。興櫃有公開 API，要單獨成一類，不要混進既有產業。

**改法**：`tradingnote_api_config.py` 加上 `tpex_esb_latest_statistics`（當日行情）和 `mopsfin_t187ap03_R`（公司名單）。`fetch_esb_all()` 把最後成交價當成現價，沒有成交就用均價；漲跌是這個價格減前一日均價。沒有開盤價、收盤價、成交金額，成交金額留空，所以不會進資金流向的成交額加總。市場代碼 `ESB`，產業欄固定寫「興櫃」。已在上市或上櫃名冊的代號不覆蓋。興櫃行情或名冊抓失敗時，上市上櫃照常更新。名冊還在 7 日有效期、但裡面還沒有興櫃時，只補這一類，不等整份名冊過期。個股視窗對 `ESB` 不打 FinMind，完整籌碼按鈕停用。

**驗證**：`/opt/homebrew/bin/python3.12 -m unittest test_tradingnote_esb.py`。

**未做**：沒有把這次抓到的興櫃寫進本機 `industry_map` 後打開個股頁看過那一類。沒有歷史日線，所以興櫃沒有資金流向泡泡，也沒有技術指標歷史。

---

## 2026-12-15 左側導覽新增「生技醫療」頁

**動機**：生技醫療相關股票散在全市場產業樹和多條價值鏈裡，要單獨看這一塊。

**改法**：`tradingnote_biotech.py` 從 `concepts.json` 挑出官方產業「生技醫療業」，以及價值鏈主題「製藥」「醫療器材」「食品生技」「再生醫療」。官方產業不是生技醫療、但落在這四條價值鏈的也算進來。「體驗科技／垂直應用方案／醫療」不納入。`ui/pages/biotech_page.py` 依這五組列成樹，可搜尋代號或名稱，雙擊打開既有的個股詳細視窗。左側導覽放在「個股查詢」後面。名稱、官方產業與現價跟個股頁共用同一份名冊和行情，在 `refresh_stocks_tab` 裡一起更新。

**驗證**：`/opt/homebrew/bin/python3.12 -m unittest test_tradingnote_biotech.py` 4 項通過。用現有 `concepts.json` 統計：生技醫療業 159、製藥 79、醫療器材 121、食品生技 41、再生醫療 13，去重 214 檔。

**未做**：沒有打開桌面程式用滑鼠點過這一頁，也沒有在盤中核對現價。

---

## 2026-12-14 設定頁「登入連線」打開終端機啟動盤中選股

**動機**：即時股價要先另外開終端機執行 `intraday-screener` 的 `main.py` 並完成玉山登入，主視窗沒有入口。

**改法**：盤中連線放在「設定」頁最上方（`ui/intraday_session.py`：燈號＋「登入連線」＋每 30 秒問 `/api/health`），不放狀態列。連不到盤中選股程式時按鈕可按。按下後 `tradingnote_intraday.login_launch_plan()` 組成不含密碼的指令，`open_login_terminal()` 用 macOS Terminal 在前景執行 `../intraday-screener` 的 `.venv` Python 與 `main.py`。Keychain 授權和密碼仍由玉山 SDK 在那個終端機處理，TradingNote 不讀取、不儲存。已經連上時按鈕停用。按過後 30 秒內不能再按，避免連續開好幾個終端機。

**驗證**：`test_tradingnote_intraday.py` 新增登入指令不含密碼、找不到程式時不啟動、終端機參數只在 macOS 組得出來、按鈕只在未連線時出現且按下會把指令交給 `open_login_terminal`（測試裡替換掉真正的啟動，沒有打開 Terminal）。

**未做**：沒有在這台機器上真的按按鈕打開 Terminal、也沒有完成一次玉山登入後看燈號轉成已連線。非 macOS 按按鈕會提示改在終端機手動執行，沒有做 Windows 的終端機啟動。

---

## 2026-12-13 個股視窗線圖整合盤中資料（即時 K 棒＋分時走勢）

**動機**：user 說「把 tradingnote 的看線圖 整合盤中資料」。個股視窗（`StockDetailDialog`）的線圖只到昨天收盤，
盤中看不到今天。用 `AskUserQuestion` 確認兩件事：(1) 呈現方式選「兩者都要」——日線最右邊加今天的即時 K 棒
（指標一起重算）＋新增分時走勢；(2) 資料來源選「向盤中選股程式拿」——`../intraday-screener`（另一個專案，負責登入
玉山、每 30 秒抓全市場快照）多開查詢端點，TradingNote 只打本機 HTTP，不登入玉山、不碰密碼，Windows 也不需要
玉山 SDK（目前只有 macOS arm64 wheel）。

**改法**：
- 新增 `tradingnote_intraday.py`（不依賴 Qt）：`fetch_live_quote`／`fetch_intraday_candles` 向
  `INTRADAY_SERVER_URL`（`tradingnote_api_config.py`，預設 `http://127.0.0.1:8010`，環境變數
  `TRADINGNOTE_INTRADAY_URL` 可覆蓋）要資料，timeout 2 秒；連不上回傳 `LiveResult(None, "盤中資料未連線…")`，
  伺服器回 4xx/5xx 時帶它自己的說明（例如「回放模式沒有分時資料」），不丟例外。沒用 `tradingnote_http.http_get_json`，
  因為它把 HTTPError 轉成只有狀態碼的 PriceFetchError，會丟掉伺服器的說明文字。
  `merge_live_price_history(price_history, quote, db_last_date)`：只有快照日期比既有日線（含資料庫最後一天）都新
  才接上今天的即時列（帶 `"live": True`），資料庫已有今天（16:30 排程跑完後）就不接、以資料庫為準。
- 技術指標沒改：把接好的 price_history 傳給既有的 `load_local_technical()`，它本來就會合併傳入列與資料庫列、
  同日以資料庫為準，所以 KD／MACD／均線自然含今天。
- 新增 `ui/charts/intraday.py` 的 `IntradayChartWidget`：上價格（含昨收虛線）、下成交量（這分鐘比上一分鐘漲＝紅、
  跌＝綠，持平灰），X 軸固定 09:00～13:30（x＝開盤後第幾分鐘），點擊價格圖同時顯示價格和量。兩張圖左軸固定同寬、
  量圖也包一層跟 `chart_page` 同邊距的容器——一開始沒做，截圖發現上下差幾個像素沒對齊，修正後用像素量測確認
  09:00／13:30 在兩張圖的 x 完全相同。
- `StockDetailDialog`：原本的 `TechnicalAnalysisWidget` 放進分頁「技術分析（日線）｜分時走勢（今天）」；
  `QTimer` 每 30 秒（開窗先跑一次）用 `run_task_in_thread` 背景抓 quote＋candles，並在背景重算含今天的技術指標
  （`load_local_technical` 讀 DB，不在 GUI thread 做）；上一次還沒回來就略過；`finished` 時停計時器。
  hero 區更新現價／漲跌並加一行「盤中 2026-12-14 10:32（玉山即時）」或未連線說明。完整籌碼面板展開時
  （包含「盤中資料已抓到之後才展開」）立刻套用最近一次盤中資料。
- `DetailChartPanel` 新增 `set_live()`；「歷史股價」「技術分析」「資料比較」改吃接上即時列的資料
  （`_merged_data()`），歷史股價最後一根是盤中棒時標題加「｜含今日盤中 HH:MM」、K 棒上方標「盤中」；
  「歷史股價」後面新增「分時走勢」分頁（分頁變 11 個）。
- `test_stock_charts.py` 的 `test_reset_repopulates_existing_widget_instead_of_rebuilding` 原本假設「分頁位置＝
  `_chart_states` 位置」，插了分時走勢分頁後不再成立，改成依分頁標題找「三大法人」，測試原意（切回來不重建
  widget）不變。

**驗證**：新增 `test_tradingnote_intraday.py` 10 項（本機假 HTTP 伺服器測成功／伺服器說明／連不上；合併規則；
含今天的 MA5 數值；分時 widget 的軸、資料、單位換算、點擊查值；DetailChartPanel 的分頁順序、盤中棒、斷線後拿掉
盤中棒）。全套 228 項，只有既有的 `test_full_window_four_pages_and_revision_refresh` 失敗（同改動前）。
offscreen 開真的 `StockDetailDialog`（2330，假盤中伺服器，FinMind 查詢與快取寫入都換成假的，不燒額度、不寫檔）
`grab()` 截圖目視確認：技術分析含 12/14、分時走勢、完整面板 K 線（真的點「K線」按鈕）帶盤中棒、完整面板分時分頁；
另確認沒開盤中選股程式時顯示未連線、技術分析維持到資料庫最後一天、關窗後計時器停止。
**未做**：玉山分時 K 線（`intraday/candles`）的實際回傳格式還沒在盤中實測（盤中選股程式那邊依 Fugle 格式寫、
格式不符會回清楚的錯誤）；還沒在真的盤中、真的開 TradingNote 主程式點過；上方趨勢／動能 badge 仍只用日線算，
沒有跟著即時價更新。

---

## 2026-12-10（傍晚）「資料比較」改成任意勾選多條、疊在同一張圖

**動機**：user 說「雙資料比較刪除 變成把所有資料新增或是刪除 在同一個圖表上／考慮排版閱讀
容易度」——原本的「資料 A／資料 B」兩個下拉選單一次只能比較 2 條，user 要的是任意新增／刪除
序列、疊在同一張圖上，但要顧及排版閱讀容易度。

**改法**：
- 用一個 `AskUserQuestion` 確認排版做法：多條序列單位差很多（元／股／張／%／VPT／MFI 這種
  指標原始值）疊在一起時怎麼處理才看得清楚。選項是「全部換算成相對起點漲跌%，疊在同一個 Y
  軸」vs「維持原始數字，同單位共用一軸、不同單位才加軸」。user 選前者（Google/TradingView
  「比較」功能的標準做法），這個決定了整個設計方向。
- `ui/stock_charts.py` 的 `ComparisonWidget` 整個重寫：
  - UI 從「兩個 `QComboBox`」改成「左側 `QTreeWidget`（分類為不可勾選的父節點、序列為可
    勾選的子節點）＋右側一張圖」，沿用「個股」分頁已經在用的分類樹 UI 慣例，而不是另外發明
    一套新樣式。
  - 拿掉原本「單位不同就切右軸（`pg.ViewBox`）」那整段雙軸邏輯（`self.right`／`_resize()`／
    手動塞圖例那段——這段也是 2026-09-17 圖例累積 bug 的根源，整段拿掉後那個 bug 的成因直接
    消失，不是另外修）。
  - 勾選任意數量的序列都疊到同一張圖：每條序列各自以**自己第一筆資料**為基準換算成漲跌%
    （不是用全部序列裡最早的共同日期當基準，因為不同序列的起始日本來就可能不一樣——例如
    「歷史股價」有 150 天、「法人資金流」可能只有回補過的區間）。第一筆資料剛好是 0 或整段
    沒資料的序列直接跳過不畫（除以 0 沒意義，不猜測硬畫一條壞掉的線）。
  - 圖例／點擊查值的顯示名稱改用 `catalog` 的 key（"分類／名稱"），不是裸 `name`：不同分類
    常常剛好同名（「三大法人累計」跟「法人分別累計」都有「外資」），同時勾選兩個的話裸名稱
    會分不出是哪一條。顏色仍然用裸 `name` 查 `series_color()`（含 `ENTITY_COLORS`），外資／
    投信／自營商這些固定實體跨圖表維持同一個顏色，不會因為這次改版就變了。
  - `set_sources(sources)` 外部介面、`catalog` 字典格式完全不變，`DetailChartPanel.
    _build_comparison_tab` 不用改一行；換股票／資料重新整理呼叫 `set_sources()` 時，同一個
    key 在新資料裡還在的話維持原本勾選狀態，不會清空重選。
  - 分頁名稱「雙資料比較」→「資料比較」（已經不是「雙」了），`ui/charts/detail.py` 的分頁
    label、相關 docstring 全部同步改名。

**驗證**：
- `test_stock_charts.py` 把舊的「雙軸切換」「圖例累積」兩項測試整個重寫成新機制下的對應
  測試：同時疊 3 條序列、各自正確換算成%（含缺資料的日期顯示「無資料」而不是 0）；第一筆是
  0 的序列被跳過不畫；換股票（重新呼叫 `set_sources`）維持原本勾選；反覆勾選／取消勾選好幾輪
  圖例項目數量不會累積（新機制全部走 `chart.addItem()`，不再有舊版手動塞圖例那條路徑）。
- `python -m unittest discover` 全套 218 項測試通過，跟改動前同一項失敗
  （`test_full_window_four_pages_and_revision_refresh`）無關。
- `tools/bench_chart_loading.py`（直接呼叫 `ComparisonWidget.set_sources()` 的效能基準腳本）
  照跑沒壞，數字跟改版前同量級。
- 手動寫一支腳本（跑完即刪）用 `DetailChartPanel` 灌假資料、`grab()` 存截圖：確認分類樹展開
  後看得到打勾狀態（✓）、同時勾 4 條不同單位的序列（股價／三大法人／融資融券／VPT）疊在同一
  張圖上、軸標籤「漲跌幅%（各自以第一筆資料為基準）」、圖例跟標題（「資料比較｜已選 N 項」）
  都正確。
- `find . -name "*.py" | xargs py_compile` 全部通過。

**未做**／**沒有**：
- 顏色分配沿用既有 `series_color()`（`ENTITY_COLORS` 固定實體色＋`SERIES_PALETTE` 依序
  分配），同時勾選很多條、剛好兩條落在 `SERIES_PALETTE` 同一個索引時顏色會重複——手動截圖
  驗證時就遇到一次「外資」跟「融資餘額」撞成同一個藍色。這是 `series_color()` 本身既有的限制
  （STATUS.md「已知缺口」已經記錄過 `_category_color()` 的類似撞色問題），這次**沒有**另外做
  防撞色的新機制。
- 沒有限制同時可以勾選的序列數量上限；勾選非常多條（例如技術分析 24 類指標全部勾上）畫面
  會很擁擠，這次沒有另外做「超過 N 條就警告」之類的機制。

---

## 2026-12-10（下午）「歷史股價」圖加 K線／趨勢線切換

**動機**：上一輪刪完「部位紀錄」後 user 說「全部的線圖可以選擇K線或是趨勢線」，承接上一輪
K 線可行性調查（當時說資料已經有 OHLC，只是沒畫出來，技術上可做）。

**改法**：
- 先用一個 subagent 掃過整個 `ui/`，確認「全部的線圖」裡只有 `ui/charts/detail.py` 的
  `_populate_price_chart`（`DetailChartPanel` 的「歷史股價」分頁）畫的是股票自己的
  OHLC 價格線；其餘 7 張明細圖（三大法人／法人分別／融資融券／VPT／MFI／借券賣出餘額／
  借券成交）都是淨買賣超、餘額或技術指標之類的單一數值序列，沒有 open/high/low，K線切換
  對它們沒有意義。`ui/tabs/stocks_tab.py` 的預覽卡只有文字 StatCard，沒有圖；
  `ui/tabs/futures_tab.py`／`ui/dialogs/futures.py` 的大額交易人趨勢圖是未沖銷部位口數，
  不是價格。所以這次只改「歷史股價」這一張圖，不是真的要動全部 8 張。
- pyqtgraph 沒有內建 K 線元件，在 `ui/charts/base.py` 新增 `CandlestickItem`
  （`pg.GraphicsObject` 子類，仿 pyqtgraph 官方 candlestick 範例的做法：用 `QPicture`
  把全部 K 棒一次烘焙成單一繪圖物件，而不是每根 K 棒各自建一個 GraphicsItem）跟
  `candlestick(chart, x, opens, highs, lows, closes)` helper。紅漲綠跌跟專案既有
  `COLOR_GAIN`／`COLOR_LOSS`（台股慣例，不是國際慣例的綠漲紅跌）一致；開盤＝收盤那天
  （一字線／十字線）方塊高度會是 0 畫不出來，改畫一條跟影線等寬的水平線；某天
  open/high/low 缺資料（FinMind 偶爾只有收盤價）就跳過那天，不猜測要畫在哪裡。
- `_populate_price_chart(chart, price_history, mode="trend")` 加 `mode` 參數：
  `"trend"`（預設，原本行為，軸標籤維持「收盤價（元）」不變，確保 `_price_chart_series`
  給 `ComparisonWidget`／「雙資料比較」用的序列格式沒變）畫收盤價線；`"candle"` 改畫
  K 線（軸標籤改「股價（元）」，因為這時畫面上不是單一條「收盤價」），並把
  open/high/low/close 四條序列塞進 `chart.inspect_series`（`StockChart` 共用的點擊查值
  機制），點擊能看到完整四個數字，不是只有收盤價。
- `DetailChartPanel._make_chart_build` 針對 `data_key == "price_history"` 特別處理：
  第一次建立分頁時，在 chart 上方多加一排「趨勢線／K線」切換鍵（`_build_price_mode_toggle`，
  沿用資金流向頁「顯示分類」那組切換鍵同一套 `flowSectionButton` QSS property，外觀跟全站
  其他切換鍵一致，只是語意不同），`QButtonGroup` 互斥；點擊呼叫 `_set_price_chart_mode`，
  只重新 populate 同一個 `StockChart`（`self._price_chart_state["chart"]`），不重建
  widget、不影響其他分頁的 lazy-build 狀態。

**驗證**：
- `test_stock_charts.py` 新增 3 項測試：K 線顏色／位置正確、`inspect_series` 給出正確的
  開高低收四個數字（`test_price_chart_candle_mode_draws_candlesticks_and_sets_inspect_series`）；
  缺 OHLC 的日期被跳過、不是補 0 或報錯
  （`test_price_chart_candle_mode_skips_days_missing_ohlc`）；
  `DetailChartPanel._set_price_chart_mode` 切換模式後 `panel._chart_states[0]["chart"]`
  還是同一個物件、沒有重建
  （`test_price_chart_mode_toggle_switches_display_without_rebuilding_widget`）。
- `python -m unittest discover` 全套 216 項測試通過，只剩跟這次改動無關的那個既有失敗
  （`test_full_window_four_pages_and_revision_refresh`，見上一輪 entry）。
- 手動寫一支腳本（跑完即刪）用 `DetailChartPanel` 灌 20 天假 OHLC 資料、`grab()` 存截圖，
  先確認趨勢線模式畫面不變，再**真的點擊**「K線」按鈕（不是繞過 UI 直接呼叫
  `_set_price_chart_mode`）確認按鈕高亮狀態正確切換、K 線渲染正確（紅漲綠跌、wick／實體
  都在正確位置）。
- `find . -name "*.py" | xargs py_compile` 全部通過。

**未做**／**沒有**：
- K 線資料來源沒變，還是 FinMind 技術指標路徑即時查詢（約 150 個交易日），**沒有**把
  OHLC 持久化進 `daily_prices`（目前只存收盤價）——想要更長天期的 K 線歷史需要另外處理
  這塊，這次沒做。
- 其餘 7 張明細圖（三大法人等）**維持原本折線呈現，沒有加 K 線切換**，因為它們根本沒有
  OHLC 資料，不是忘記做。
- STATUS.md／CHANGELOG.md 以外，README.md／ARCHITECTURE.md 這次**沒有**額外修改（這個
  功能是上一輪刪除 K 線功能調查的直接延伸，模組清單／架構層級沒有變化，只是其中一個既有
  函式多了一個參數、一個檔案多了兩個 helper，不影響檔案結構或依賴方向的敘述）。

---

## 2026-12-10（中午）刪除「部位紀錄」分頁與底下整個交易／部位資料層

**動機**：user 說「刪掉部位紀錄\n思考如何有K線能顯示」，覺得整個 app 有點雜亂。確認過
user 的意思是真的刪掉「部位紀錄」這個分頁／功能（不是只清資料），而且底下的交易／部位資料
層（`tradingnote_tradejournal.py`、CLI `tradingnote.py`、上一輪才新增的下單匯入腳本）要
一起清掉，不只是拔掉 GUI 分頁。

**改法**：先用 subagent 調查依賴關係，確認三件事：
1. `ui/tabs/positions_tab.py` 這個 UI 檔案本身乾淨可刪，沒有其他地方 reach 進它的內部，只有
   `tradingnote_gui.py` 的掛載碼（import／mixin／`_page_specs`／`_build_positions_tab()`／
   `refresh_table()` 呼叫）要拔掉。
2. 底下的 `trades`／`trade_executions` 資料層（`tradingnote_tradejournal.py`）被三個地方
   共用：CLI `tradingnote.py`（整支程式的功能就是「部位紀錄的終端機版」，`list`/`add`/`buy`/
   `sell`/`edit`/`remove` 幾個指令全部是部位操作，`price`/`flow`/`refresh`/`backfill` 幾個
   輔助指令沒了部位功能也不成立，所以整支 CLI 一起刪而不是只刪部位相關指令）、
   `scripts/import_order_history.py`（上一輪新增的下單匯入腳本，直接寫 `trades`）、
   `ui/dialogs/stock_detail.py`（「個股查詢」詳細視窗的歷史股價圖會疊加使用者自己的買賣點，
   資料來源是 `tradingnote_tradejournal.list_executions_for_symbol`）。
3. K線（candlestick）功能目前完全不存在（`pyqtgraph` 沒有內建 candlestick item，程式裡也沒有
   任何相關字樣），而且本地 `daily_prices` 表只存收盤價，沒有 OHLC；但 FinMind 技術指標路徑
   （`tradingnote_finmind.fetch_technical_history` → `tradingnote_technical.build_price_history`）
   其實已經帶著完整 OHLCV，只是「歷史股價」圖目前只畫收盤價線，沒有用到 open/high/low。

刪除清單：
- `ui/tabs/positions_tab.py`、`ui/dialogs/positions.py`、
  `ui/dialogs/legacy_position_migration.py`
- `tradingnote_tradejournal.py`、`tradingnote_legacy_positions.py`
- `tradingnote.py`（CLI，整支刪除）
- `scripts/import_order_history.py`
- 對應測試：`test_tradingnote_positions_gui.py`／`test_tradingnote_tradejournal.py`／
  `test_tradingnote_cli.py`／`test_tradingnote_legacy_positions.py`

連帶清理：
- `tradingnote_core.py`：拿掉 `Position`／`PnLResult`／`compute_pnl()`／`find_position()`／
  `validate_position_input()`／`lookup_price()`（逐一 grep 確認過，這些符號只被剛刪的檔案
  使用），以及因此變成死碼的 `TICKER_RE`／`uuid`／`field`／`re` import。模組docstring從
  「部位紀錄、台股價格查詢、損益分析」改成「台股價格查詢與市場快取」。
- `tradingnote_paths.py`／`ui/app_paths.py`：拿掉沒人再讀寫的 `positions.json`
  路徑定義（`AppPaths.positions`／`POSITIONS_PATH`）。
- `ui/charts/detail.py`：移除 `_add_trade_markers()`（把使用者買賣成交疊成箭頭標記畫在歷史
  股價線上的函式）跟 `_populate_price_chart()`／`DetailChartPanel.set_data()`／
  `DetailChartPanel._make_chart_build()` 的 `executions` 參數；順手把幾處已經過時的
  「StockDetailDialog／部位紀錄頁共用」docstring 改成只提 StockDetailDialog。
- `ui/dialogs/stock_detail.py`：拿掉 `list_executions_for_symbol` import 跟
  `self._trade_executions`，三處 `full_detail_panel.set_data(..., executions=...)` 呼叫
  改回不帶 `executions`；按鈕文字「顯示完整籌碼面資訊（同部位紀錄）」改成「顯示完整籌碼面
  資訊」，幾處提到「同部位紀錄頁」的註解一併更新。
- `tradingnote_gui.py`：拿掉 `PositionsTabMixin` 繼承／import，`self.positions`／
  `self.positions_tab`／`self._total_pnl`、`_build_positions_tab()`／`refresh_table()`
  呼叫、狀態列的「總損益」欄位；`closeEvent()` 整個覆寫只剩「儲存部位筆記」這一件事，
  拿掉後直接刪掉整個覆寫、回去用 `QMainWindow` 預設行為；`main()` 裡「偵測舊版
  `positions.json` 跳搬遷視窗」那段流程整個移除。分頁數從 5 個變成 4 個（資金流向／個股
  查詢／期貨行情／設定）。
- `tradingnote_tasks.py`：一處提到 `tradingnote_tradejournal.record_execution` 的註解
  改寫，不再舉已刪除的函式當例子。

使用者在 `data/history.db` 裡實際的 `strategies`／`tags`／`trades`／`trade_executions`／
`trade_tags`／`trade_analytics` 六張表**沒有刪**，只是程式碼不再讀寫——這是使用者的真實
財務資料，刪程式碼不等於刪資料，之後如果想找回來，資料還在。

README.md／ARCHITECTURE.md／STATUS.md 的檔案結構、分頁說明、已知缺口等「現況描述」段落
（不是歷史記錄）也同步重寫，不是只在最上面加一條新記錄；CHANGELOG.md 之前的歷史條目
（例如 2026-10-24「部位紀錄與交易紀錄合併」）維持原樣不動，純歷史記錄本來就會跟現在的
程式碼不一致，這是正常的。

**驗證**：
- `find . -name "*.py" | xargs -n1 python3.12 -m py_compile` 全部通過。
- `grep` 整個 repo 確認沒有任何程式碼（`.py`）還 import 或呼叫已刪除的模組／符號
  （`tradingnote_tradejournal`／`tradingnote_legacy_positions`／`PositionsTabMixin`／
  `list_executions_for_symbol`／`Position`／`compute_pnl`／`find_position`／
  `validate_position_input`／`lookup_price`），只有 CHANGELOG／STATUS／ARCHITECTURE 的
  歷史與現況說明文字還提到（預期之中）。
- `git stash` 回到改動前的狀態重跑 `test_tradingnote_flow_gui`，確認
  `window.flow_list.topLevelItem(0)` 是 `None` 導致的那個失敗在改動前就已經存在、
  跟這次刪除無關（`git stash pop` 復原後再繼續）。
- `python -m unittest discover -p "test_*.py"`：213 項測試（改動前 255 項，少掉的是
  4 個整個被刪除的測試檔；`test_tradingnote_flow_gui.py` 的
  `test_full_window_five_pages_and_revision_refresh` 改名為
  `test_full_window_four_pages_and_revision_refresh`，`page_stack.count()` 斷言
  從 5 改成 4），結果跟改動前同一項測試失敗，沒有新增任何迴歸。

**未做**／**沒有**：
- 沒有實機開真正的視窗（有畫面的那種，不是 `QT_QPA_PLATFORM=offscreen`）點開「個股查詢」
  詳細視窗，用眼睛確認拿掉買賣點疊圖後「歷史股價」分頁畫面正常、沒有留下視覺上的空隙或
  錯位。
- K 線（candlestick）圖這次**完全沒做**，使用者原話是「思考如何有K線能顯示」，這次只做到
  調查可行性（OHLC 資料其實已經有、只是沒畫；沒有現成的 candlestick 元件、`pyqtgraph`
  也沒內建，需要自己刻一個），實際要不要做、怎麼做、放在哪個分頁，等使用者回應後再動手。
  候選位置是 `ui/charts/detail.py` 的 `_populate_price_chart()`／`DetailChartPanel`（個股
  查詢的 `StockDetailDialog` 用的那組圖表面板），因為它是「部位紀錄」刪除後唯一還保留、
  已經拿到完整 `price_history`（含 open/high/low/close/volume）的圖表入口。
- 這輪的改動尚未 commit，也還沒問使用者要不要 commit。

---

## 2026-12-10（上午）用財報狗核對並擴充 AI機櫃／AI電源／低軌衛星

**動機**：user 丟了 https://statementdog.com/market-trend 連結，說「慘考這個」（參考這個）。
這是財報狗（statementdog）的「市場熱門族群和概念股」頁，每個題材都有自己的詳細頁面，
依「受惠程度」（受惠最高／高／中）分環節列出個股。拿這個當外部資料源，核對並擴充上一輪
自己手動挑的 AI機櫃／AI電源／低軌衛星名單。

**改法**：用內建瀏覽器（`mcp__Claude_Browser__*`）開 market-trend 頁，用頁面上的「搜尋個股
或題材」框分別搜尋「AI機櫃」「AI電源」「低軌衛星」，點進財報狗自己整理好的題材頁
（`/tags/62046` AI機櫃整合、`/tags/58485` AI伺服器電源、`/tags/1452` 低軌衛星），讀
accessibility tree 跟 page text 拿完整的台股成分股清單（免費看得到名單＋受惠分級＋第一條
摘要理由，更完整的「受惠原因」要付費訂閱才能看，沒有去追）。對照結果：
- **AI機櫃整合**頁其實混了三個環節：機殼/液冷等機櫃本體零組件（勤誠/川湖/雙鴻等）、
  系統整合組裝（緯穎/廣達/鴻海/緯創——這些本來就在我們的「AI伺服器與電子代工」）、
  機房供電基礎建設（東元/士電——本來就在我們的「電源供應與工業電子」）。只把真正屬於
  「機櫃本體」的新名字（3324 雙鴻，液冷）加進「AI機櫃」，其餘兩類新名字（2345 智邦、
  2376 技嘉／1519 華城）分別歸進既有的「AI伺服器與電子代工」「電源供應與工業電子」，
  沒有為了省事全部塞進「AI機櫃」稀釋題材本身。
- **AI伺服器電源**頁分「直接受惠」（PSU／HVDC／BBU 供應商）跟「間接受惠」（被動元件／
  功率半導體，例如禾伸堂、信昌電、國巨、強茂、德微、台半）。只加了「直接受惠」層：
  6781 AES-KY、3211 順達、4931 新盛力、8081 致新。「間接受惠」層刻意沒加——這些是泛用
  被動元件／功率半導體廠，同時會受惠車用、工控、消費性電子等一堆不相干的題材，不是
  AI電源的特有代表股，加進去只會讓題材變得不精準。
- **低軌衛星**頁新增 5 檔：3105 穩懋（GaAs/GaN 代工）、3016 嘉晶（GaN 磊晶）、
  2313 華通（衛星板）、2367 燿華（衛星板）、3138 耀登（相控陣天線）。財報狗原文還提到
  台股 7965，但這個代號在我們本地 `data/history.db` 的 `industry_map` 查不到（可能是
  太新上市、本地資料庫還沒回補），沒辦法驗證名稱正確性，所以沒加——跟之前的原則一致：
  只加能驗證過的代號，不猜。

全部 13 個新代號都先用 `industry_map` 查過確認存在才寫進 `concepts.json`。擴充後
`manual_theme` 14 組共 79 檔不重複股票（上一輪 66 檔），覆蓋率約 4.0%（79/1985）。
`coverage` 統計更新：`assignments` 7793→7806（+13）；`multi_tagged_stocks`
1920→1921（+1——6781 AES-KY 在這之前只有官方產業一個標籤，是這次新加的 13 檔裡唯一
原本不是多標籤的；逐一核對過其餘 12 檔都已經是多標籤）；`covered_stocks` 沒變（1985）。

**驗證**：`json.load` 整份重新解析一次確認格式沒壞；
`tradingnote_concepts.build_classification_catalog`／`build_ticker_concept_map` 跑過，
確認三個題材的成員清單都對（例如 `build_ticker_concept_map` 查 6781 現在能查到屬於
「AI電源」）；`python -m unittest discover` 跑全套 255 項測試，結果跟前幾輪一樣——只有
`test_full_window_five_pages_and_revision_refresh` 這個已知跟本次改動無關的既有環境問題
失敗，沒有新增任何迴歸。

**未做**／**沒有**：
- 財報狗免費看得到的只有公司名單、受惠程度分級跟第一條摘要理由，更完整的「受惠原因」
  （每家公司 5~7 點）需要付費訂閱，沒有訂閱去看。
- 7965 這個財報狗提到但本地資料庫查不到的代號，沒有進一步去外部查證它實際是哪家公司、
  要不要用別的方式補進資料庫——這次選擇保守跳過，不是確認後排除。
- 沒有打開真正的視窗，用滑鼠確認這批新股票在「個股查詢」頁的題材徽章、「資金流向」頁
  泡泡圖顯示正確。
- 跟之前幾輪一樣的提醒：即使這次多了財報狗這個外部參考來源，整體清單仍然是 Claude
  判斷後手動整理的結果，不是財報狗完整清單的逐字複製（間接受惠層、系統整合層都有意識地
  篩選過），不保證完全精確或跟得上最新變化。

---

## 2026-12-10（清晨）擴充人工題材清單的股票

**動機**：上一輪加完 AI機櫃／AI電源／低軌衛星之後，user 問「題材覆蓋率多少？題材來源從哪裡
來的？」——算出來 `manual_theme` 當時 14 組只蓋 32 檔不重複股票（全市場 1985 檔，約
1.6%），來源說明是「完全手動維護，沒有官方資料來源，原本 11 個是 2026-09 某次對話整理的
把握度較高龍頭股起點清單」。user 接著直接要求「幫我擴充這份人工題材清單的股票」。

**改法**：對 11 個舊題材＋這輪剛新增的 AI機櫃／低軌衛星（AI電源跳過，見下方說明）各補了幾檔
市場上同題材下的知名公司，原則是維持原本「把握度較高的代表股」調性，不為了衝數量硬塞不確定
的名字。新增的 34 檔：
- 晶圓代工與IC設計（+7）：2303 聯電、3034 聯詠、5347 世界、3443 創意、8299 群聯、
  6415 矽力*-KY、3661 世芯-KY
- AI伺服器與電子代工（+3）：2356 英業達、4938 和碩、3017 奇鋐
- 電源供應與工業電子（+3）：1503 士電、1504 東元、2385 群光
- 封裝測試（+2）：6239 力成、2449 京元電子
- 光學元件（+2）：2393 億光、3406 玉晶光
- 航運（+2）：2615 萬海、2610 華航
- 金融保險（+4）：2886 兆豐金、2884 玉山金、2892 第一金、2887 台新新光金
- 電信（+2）：3045 台灣大、4904 遠傳
- 塑化（+2）：1326 台化、6505 台塑化
- 鋼鐵（+2）：2015 豐興、2023 燁輝
- 民生消費（+2）：2912 統一超、1227 佳格
- AI機櫃（+1）：3013 晟銘電
- 低軌衛星（+2）：4906 正文、5388 中磊
- AI電源：沒加——想到的候選名字（例如電網/儲能相關）跟「AI 伺服器電源」的題材核心不夠貼合，
  寧可維持 4 檔精準也不要硬湊數量稀釋題材本身。

全部 34 檔先用 `data/history.db` 的 `industry_map` 查過代號／名稱／市場才寫進
`concepts.json`，不是憑記憶硬寫。過程中順便確認：2887 現在要用合併後的正式名稱
「台新新光金」（不是舊的「台新金」，反映台新跟新光金 2025 年的合併），6415 矽力*-KY
的名稱裡本來就帶星號（照 DB 原樣，不是打錯）。擴充後 `manual_theme` 變成 14 組、總共
66 檔不重複股票（原本 32 檔），覆蓋率從 1.6% 提高到約 3.3%（66/1985）——仍然是精選代表股
清單，離「覆蓋全市場」還很遠，這本來就不是這份清單的目標。`coverage` 統計更新：
`assignments` 7759→7793（+34，剛好對上新增股票數）；`covered_stocks`／
`multi_tagged_stocks` 都沒變，因為這 34 檔原本就已經有官方產業＋至少一個官方價值鏈標籤
（逐一核對過，全部至少 3 個標籤起跳），這次只是多加一個人工題材標籤，不是新覆蓋到的股票。

**驗證**：`json.load` 把整份 `concepts.json` 重新解析一次確認格式沒壞；用
`tradingnote_concepts.build_classification_catalog`／`build_ticker_concept_map` 實際跑過，
確認新加的股票能正確查到對應題材（例如 8299 群聯現在查得到屬於「晶圓代工與IC設計」）；
`python -m unittest discover` 跑全套 255 項測試，結果跟前幾輪完全一樣——只有
`test_full_window_five_pages_and_revision_refresh` 這個已知跟本次改動無關的既有環境問題
失敗，沒有新增任何迴歸。

**未做**／**沒有**：
- 跟上一輪一樣的提醒：**這份擴充清單是 Claude 根據一般市場認知手動挑的，不是官方資料，
  不保證完全精確或跟得上最新產業變化**，user 之後想增減股票直接編輯 `concepts.json`
  即可（`refresh_concepts.py --write` 不會覆蓋 manual_theme）。
- 沒有打開真正的視窗，用滑鼠確認這些新股票在「個股查詢」頁的題材徽章、以及「資金流向」頁
  泡泡圖切到這些題材分組時，畫面上顯示得正不正確。
- 原本舊題材（例如「電源供應與工業電子」「封裝測試」）的 `description` 欄位沒有跟著改，
  只加了 `stock_ids`——如果擴充後的股票組合跟原本的一句話描述不夠貼合，之後可能需要
  一併調整文字，這次沒有處理。

---

## 2026-12-10（凌晨）新增 AI機櫃／AI電源／低軌衛星三個人工題材＋個股查詢題材徽章

**動機**：user 覺得「整個app目前有點雜亂」，但明確要求保留泡泡圖功能跟歷史數據，具體要求
是「思考如何新增各類題材例如ai機櫃 ai電源 低軌衛星等，並且可以在個股查詢以及資金流向中
看到」。先探索了現有基礎設施（在動手改程式碼之前）：`concepts.json` 本來就有三層分類
（`manual_theme` 人工題材／`official_industry` 官方產業／`official_value_chain` 官方價值
鏈），`tradingnote_concepts.py` 已經有 `build_classification_catalog`／
`build_ticker_concept_map` 兩個現成函式，「資金流向」頁（`ui/tabs/flow_tab.py`）的
「分類方式」下拉選單本來就會列出所有有資料的 `manual_theme` 分組。結論：資金流向這邊
**完全不用改程式碼**，加新題材只要編輯 `concepts.json`。真正缺的是「個股查詢」頁完全沒有
顯示任何概念股/題材資訊的入口。

**改法**：
1. `concepts.json`：在既有 11 個 `manual_theme` 條目後面手動新增 3 個：
   - **AI機櫃**（AI伺服器機殼、滑軌等機構件）：2059 川湖、8210 勤誠、6117 迎廣、2354 鴻準
   - **AI電源**（AI伺服器與資料中心用電源供應、連接器）：2308 台達電、2301 光寶科、
     3665 貿聯-KY、3015 全漢
   - **低軌衛星**（地面設備、射頻元件與衛星通訊）：2314 台揚、6285 啟碁、3491 昇達科、
     2412 中華電
   12 檔全部拿正式 `data/history.db` 的 `industry_map` 查過確認代號／名稱都存在且正確
   （例如 3491 查出來是 TPEX 的昇達科，不是隨便猜的代號）。順手更新最上方 `coverage`
   統計（`concepts` 531→534、`manual_concepts` 11→14、`assignments` 7747→7759；
   `covered_stocks`／`multi_tagged_stocks` 沒變，因為這 12 檔原本就已經有官方產業／
   價值鏈標籤，不是新覆蓋到的股票，這次只是多加一個人工題材標籤）。過程中第一次 Edit
   不小心把「產業｜水泥工業」那行的全寬直線字元｜打壞成亂碼＋半寬 `|`，馬上用其他正常行
   的同一個字元核對修正，修完後重新 `json.load` 整份檔案確認能正確解析。
2. `tradingnote_gui.py`：`__init__` 多建一份 `self._ticker_theme_map`——跟既有的
   `self._ticker_concept_map`（`部位紀錄`頁在用，混進官方產業／價值鏈，一檔股票可能有
   幾十個標籤）不同，這份只保留 `classification_type == "manual_theme"` 的部分，因為「個股
   查詢」要顯示的是「AI機櫃」這種精選題材，不是把價值鏈樹狀分類全部列出來（那樣只會更亂，
   違背 user 這次的出發點）。
3. `ui/badges.py`：新增 `_render_theme_badges(layout, theme_names)`——跟既有的
   `_populate_badge_row` 刻意不同：沒有題材時整列完全清空、不佔版面、不顯示任何提示
   文字。因為全市場約 1700 檔裡絕大多數股票根本沒有人工題材標籤，若跟趨勢徽章一樣每次
   都顯示「暫無題材」的 muted 提示，等於讓 95% 以上的股票多一行沒意義的噪音文字，跟
   user 這次「整個app有點雜亂」的出發點背道而馳。
4. `ui/tabs/stocks_tab.py`：`_build_stocks_tab` 新增 `stock_preview_theme_row`（放在
   `stock_preview_price` 跟 `stock_preview_trend_row` 之間），`_on_stock_selected`
   選到股票時呼叫 `_render_theme_badges`、沒選取時清空；`import` 從
   `ui.badges` 多拿 `_render_theme_badges`。
5. `ui/dialogs/stock_detail.py`：`StockDetailDialog.__init__` 的 hero 區塊（`identity_
   layout`，原本只有股票名稱＋代號＋市場別三行）新增一行題材徽章，透過
   `getattr(parent, "_ticker_theme_map", {})` 拿資料（跟既有的
   `getattr(parent, "snapshot", {})` 同一個寬鬆取值模式，避免测試用的假 parent 沒設這個
   屬性時整個對話框建構失敗）。
6. 徽章顏色：兩處都用 `tone="special"`（`SignalBadge` 既有的紫色 tone，`TONE_COLORS`
   既有定義，沒有新增顏色），跟已經在用的紅/綠（漲跌）、灰（中性）徽章區分開，一眼就能
   分辨「這是題材標籤，不是漲跌訊號」。

**驗證**：`py_compile` 過 `tradingnote_gui.py`／`ui/tabs/stocks_tab.py`／
`ui/dialogs/stock_detail.py`／`ui/badges.py`。offscreen Qt（`QT_QPA_PLATFORM=offscreen`）
分層測試：① `_render_theme_badges` 直接測 4 種輸入（兩個題材／`None`／空清單／單一題材），
layout item 數量分別是 3／0／0／2，跟预期的「n 個 badge + (有東西才加) 1 個 stretch」一致
（過程中抓到並修掉一個寫錯的 bug：原本函式最後多寫了一行跟 `if theme_names:` 區塊外、
永遠執行的 `layout.addStretch(1)`，導致空清單/None 情況下 layout 還是多出 1 個 item——
這個 bug 在單獨測函式時才抓到，光看 py_compile 看不出來）；② 用繼承 `StocksTabMixin` 的
假視窗（`stocks_tab`／`snapshot`／`_ticker_theme_map` 等必要屬性手動補、`get_call_count`
mock 掉）實際跑 `_build_stocks_tab()`＋`_on_stock_selected()`，驗證選到有題材的股票
（2059）、沒題材的股票（2330）、沒有任何選取（`None`）三種情況，`stock_preview_theme_row`
的 item 數量分別是 2／0／0；③ 用假 `parent`（帶／不帶 `_ticker_theme_map`）實際建構
`StockDetailDialog`（mock 掉 FinMind／本地技術指標／執行明細查詢跟背景執行緒，避免真的打
網路或讀真實 DB），兩種情況都沒有例外。`python -m unittest discover` 跑全套 255 項測試，
結果跟上一輪刪除交易週誌後完全一樣：只有 `test_full_window_five_pages_and_revision_
refresh` 這個已知跟本次改動無關的既有環境問題失敗，沒有新增任何迴歸。

**未做**／**沒有**：
- **`concepts.json` 新增的 12 檔股票歸類是 Claude 根據一般市場題材認知手動挑的起始清單，
  不保證完全精確或跟得上最新產業變化**——AI機櫃／AI電源／低軌衛星都是快速演進的新興題材，
  這份清單已經跟 user 說明是起點不是定論，之後要增減股票直接編輯 `concepts.json`
  即可（`refresh_concepts.py --write` 重建官方分類時會保留所有 `manual_theme` 條目，
  不會被覆寫掉，見 `_load_manual_concepts`）。
- 沒有打開真正的視窗，用滑鼠點開「個股查詢」頁跟雙擊開 `StockDetailDialog`，親眼確認
  紫色題材徽章的顏色、排版、跟既有趨勢徽章放在一起好不好看——這次驗證完全停留在
  offscreen 自動化測試層級。
- 沒有實機或額外測試驗證「資金流向」頁的「分類方式」下拉選單選到「人工題材」之後，切到
  AI機櫃／AI電源／低軌衛星這三個新分組時泡泡圖／清單畫出來的樣子——邏輯上跟原本 11 個
  `manual_theme` 走同一條既有、已經在生產環境用的程式路徑（`_apply_flow_dashboard`／
  `CLASSIFICATION_LABELS`），沒有理由出錯，但沒有針對這三個新題材額外跑過這條路徑確認。
- user 說「整個app目前有點雜亂」，這次只處理了題材／泡泡圖這一個具體要求，沒有做更大範圍
  的 UI 整理、分頁精簡或重新設計——那是獨立的、範圍更大的題目，沒有被要求也沒有動手。

---

## 2026-12-09（更深夜）刪除「交易週誌」功能

**動機**：user 直接要求「刪除周誌功能」，沒有附加原因，照字面整個拿掉這個分頁跟它背後的程式碼。

**改法**：
1. `git rm` 刪除 4 個檔案：`ui/tabs/journal_tab.py`（UI）、`tradingnote_journal.py`（資料層，
   自己的 4 張表 `journal_meta`／`journal_entries`／`portfolio_snapshots`／
   `portfolio_snapshot_positions`，各自獨立的 `_connect()`）、`test_tradingnote_journal.py`、
   `test_tradingnote_journal_gui.py`。刪之前先 `grep` 過整個 repo 確認這 4 張表、
   `JournalTabMixin`、`initialize_journal`、`save_portfolio_snapshot` 等符號只有
   `journal_tab.py`／`tradingnote_journal.py` 自己在用，沒有其他模組依賴，刪除是安全的。
2. `tradingnote_gui.py`：拿掉 `from tradingnote_journal import initialize_journal`、
   `from ui.tabs.journal_tab import JournalTabMixin`、`JournalTabMixin` 繼承、
   `initialize_journal(...)` 呼叫、`self.journal_tab = QtWidgets.QWidget()`、`_page_specs`
   裡「交易週誌」那個 tuple、`_build_journal_tab()` 呼叫、`_apply_responsive_density()` 裡
   整段 `if hasattr(self, "journal_layout"): ...` 緊湊版面調整區塊、已經失效的
   `elif hasattr(self, "tabs"): # 測試用的精簡 journal harness...` 分支（唯一會設
   `self.tabs` 屬性的測試 harness 定義在 `test_tradingnote_journal_gui.py`，已跟著一起刪掉，
   這個分支從此永遠不會被觸發）、`closeEvent()` 裡存週誌 dirty-flag 的 try/except 區塊（連帶
   把 docstring 的「保存使用者正在編輯的週誌內容與」拿掉）。
3. `ui/tabs/positions_tab.py`：拿掉 `from tradingnote_journal import save_portfolio_snapshot`，
   以及 `refresh_table()` 裡「每日持股快照」那段呼叫 `save_portfolio_snapshot()` 加上
   `if hasattr(self, "journal_cards"): self._save_journal_if_dirty(); self._refresh_journal_week()`
   的區塊；連帶變成無用的 `from datetime import date`（整個檔案唯一用到 `date` 的地方就是被刪
   的那段 `date.today().isoformat()`）一起拿掉。
4. `ui/theme.py`：`COLOR_SELECTED_BG`/`COLOR_SELECTED_TEXT`/`COLOR_SELECTED_BORDER` 這三個
   token 本身繼續保留（`ui/theme.py` 自己的 STYLESHEET 還在用，給側欄選中項目跟
   `flowSectionButton` 用），只是上面的註解提到「交易週誌的已選日期卡片」的那半句話拿掉。
5. 文件同步：`ARCHITECTURE.md`（模組依賴清單、模組說明表格、DB 表格清單、分頁數量都拿掉
   `tradingnote_journal.py`／交易週誌相關的行）、`README.md`（功能表格拿掉交易週誌那一列、
   模組對照表拿掉 `tradingnote_journal.py` 那一列、核心功能一句話介紹拿掉「週誌」、分頁數從
   六個改五個；順手把「個股」「部位紀錄」兩個功能說明補上今天前兩輪新增的績效面板／買賣點
   疊圖，之前就沒更新過）、`STATUS.md`（檔案樹拿掉 `tradingnote_journal.py`、`history.db`
   註解拿掉「週誌快照」、分頁數六個改五個、第 3 點部位紀錄拿掉「跟交易週誌一樣的」這個現在
   無意義的比較語句、整個第 4 點「交易週誌」段落刪除、後面的個股/期貨/設定依序往前遞補編號）、
   `tradingnote_tradejournal.py` 自己的模組 docstring（拿掉「讓 tradingnote_journal.py／
   compute_pnl 等既有程式碼不用改」裡提到的 `tradingnote_journal.py`，`compute_pnl` 還有別的
   呼叫端所以保留）。
6. `test_tradingnote_flow_gui.py`：`test_full_window_six_pages_and_revision_refresh` 改名
   `test_full_window_five_pages_and_revision_refresh`，`page_stack.count()` 斷言跟
   `range(6)` 迴圈次數都從 6 改成 5。`test_stock_charts.py`：`tearDownClass` 上面解釋
   QApplication 單例污染問題的註解原本舉 `test_tradingnote_journal_gui` 當例子，順手改寫成
   不提已刪除的測試檔名（機制本身不受影響，只是例子過時了）。

**驗證**：`py_compile` 過全部改動的 `.py` 檔案；`QT_QPA_PLATFORM=offscreen python -m unittest
discover` 跑全套 255 項測試，只有 1 項失敗——`test_tradingnote_flow_gui.
test_full_window_five_pages_and_revision_refresh` 裡 `flow_list.topLevelItem(0)` 是
`None`。用 `git stash` 把這次改動全部暫存、在原本未改動的 `main` 上跑同一個測試，確認這個失敗
在改動前就存在（跟分頁數量無關，是另一個既有問題），跟這次刪除無關，`git stash pop` 恢復全部
改動。全 repo `grep` 掃過 `週誌`／`journal_tab`／`JournalTabMixin`／`tradingnote_journal`／
`initialize_journal`／`save_portfolio_snapshot`／`journal_cards`／`journal_layout`／
`journal_note_edit`／`journal_meta` 等關鍵字確認沒有殘留程式碼依賴（只剩兩個誤判：
`test_tradingnote_positions_gui.py` 裡 `trade_journal_tab` 這個屬性名稱跟週誌功能無關，是
另一個早就不存在的舊屬性的殘留斷言；`test_stock_charts.py` 的註解已經改寫見上）。

**未做**／**沒有**：
- 沒有刪除 `data/history.db` 裡實際的 `journal_meta`／`journal_entries`／
  `portfolio_snapshots`／`portfolio_snapshot_positions` 4 張表資料——只刪程式碼，不碰使用者
  真實資料檔，這 4 張表之後會變成沒有任何程式碼讀寫的孤兒表留在 DB 裡，之後真的要清理再另外
  處理（DROP TABLE 是破壞性操作，沒有被要求做，也不屬於這次「刪除功能」的字面要求）。
- 沒有打開真正的 GUI 視窗，用滑鼠確認側欄現在真的只剩五個項目、原本「交易週誌」的位置消失、
  其餘分頁切換正常——這次驗證完全停留在 `py_compile` + offscreen 自動化測試層級，沒有人眼看過
  實際畫面。
- 沒有重新驗證今天之前兩輪新增的功能（部位紀錄頁的整體績效面板、個股「歷史股價」圖的買賣點
  疊圖）——那兩輪本來就還沒做過實機視覺驗證，這輪沒有進一步處理，仍然是未驗證狀態。

---

## 2026-12-09（深夜）個股「歷史股價」圖疊加自己的買賣點

**動機**：user 問「在個股K線中加入我個人的買賣操作」。這個 repo 目前沒有任何真正的 K 線
（蠟燭圖／OHLC）實作，搜了 `tradingnote_technical.py`／`ui/charts/` 全部只有折線圖（收盤價、
均線、KD、MACD...）。最接近「個股 K 線」語意、使用者點開一檔股票最先看到的就是「歷史股價」
這張收盤價折線圖，所以疊在那上面，而不是另外做一張真正的蠟燭圖（範圍擴大很多，也不是使用者
原本要的）。
**改法**：`tradingnote_tradejournal.py` 新增 `list_executions_for_symbol(db_path, symbol)`——
跟既有的 `get_trade(trade_id)` 不同，這個是依「代號」查，一次拿到同一檔股票跨多輪進出場的全部
成交（例如光寶科(2301) 那組反覆加碼的交易，橫跨好幾個 trade_id），給「整個股票的價格走勢」
這張圖用，不是「這一筆交易」。`ui/charts/detail.py` 的 `_populate_price_chart` 新增
`executions` 參數，呼叫新的 `_add_trade_markers`：用 pyqtgraph 內建的 `arrow_up`／
`arrow_down` symbol（`ScatterPlotItem`，直接重用既有的 `bubble_scatter` helper 拿 hover
提示），買進紅色向上箭頭、賣出綠色向下箭頭——跟本專案既有的「紅漲綠跌」顏色慣例同一個方向
（買進＝加碼＝紅、賣出＝減碼＝綠），不是另外發明一套顏色語意。成交日期（`executed_at`）用
`date[:10]` 對應到 `price_history` 的 `dates` 清單找索引，找不到（通常是該股日線資料還沒往
前回補到那麼早）就跳過，不猜測要畫在哪裡。`DetailChartPanel.set_data(data, executions=())`
新增參數並存下來，只有 `_make_chart_build` 裡 `data_key == "price_history"` 的那個分頁會
拿到；`_DETAIL_CHART_SPECS` 其他 7 張圖／`_build_comparison_tab`／`_build_technical_tab`
都不受影響。兩個呼叫端：`ui/dialogs/stock_detail.py` 的 `StockDetailDialog` 在
`_build_full_detail_widgets()`（第一次按「顯示完整籌碼面資訊」才建立，跟原本「不點按鈕不會
多打查詢」的省流量邏輯一致）查一次存在 `self._trade_executions`，之後 3 個 `set_data` 呼叫點
都帶上；`ui/tabs/positions_tab.py` 的 `_render_position_detail` 新增 `ticker=` 關鍵字參數，
3 個呼叫點（`_load_position_detail` 的快取分支／`_on_position_detail_done`／
`_on_position_detail_error` 的快取分支）都傳 `pos.ticker`。
**驗證**：`py_compile` 全部四個改到的檔案；用 `QT_QPA_PLATFORM=offscreen` 拿正式
`data/history.db` 的 2301 真實 22 筆成交，配一份自己造的、涵蓋整段日期範圍的假
`price_history`（確保每個成交日都有對應的交易日，不會被「找不到」跳過）餵給
`_populate_price_chart`，確認畫出的 `ScatterPlotItem` 剛好有 22 個點；另外測了「完全沒有
成交」「完全沒有股價資料」兩個邊界情況都不會丟例外。
**沒有**：沒有在真正的 PySide6 視窗裡打開「個股」或「部位紀錄」頁、用滑鼠親眼看過這個疊圖的
實際排版／顏色／hover 效果——原本想透過 computer-use 開真正的 app 視覺驗證，但那條路徑被
user 中斷（access 請求被拒絕），所以目前只做過上面這種 offscreen 的程式邏輯驗證；也沒有用
「price_history 剛好缺某個成交日」的真實資料驗證跳過邏輯（理論上 `date_index.get()` 回傳
`None` 就會跳過，但沒拿真的缺口資料測過）。

---

## 2026-12-09（晚上）部位紀錄頁新增整體績效統計面板

**動機**：前面幾輪分析（勝率／賺賠比／淨利集中度）都是在對話裡手動算、每次補資料都要重算一次。
user 問「這些在 tradingnote 中如何量化整合」，決定做成常駐面板，資料每次更新（匯入新交易、
手動收盤舊部位）都自動反映，不用再手動跑。
**改法**：`tradingnote_tradejournal.py` 新增 `PerformanceStats` dataclass 跟
`compute_performance_stats(trades, top_n=2)` 純函式——只依賴既有的 `Trade.status`／
`Trade.net_pnl`，不需要新的資料表、不用持久化（已平倉交易量還很小，每次現算即可）。賺賠比的
公式跟 `tradingnote_backtest.py` 的 `compute_summary_metrics`（給模擬回測用）幾乎一樣，但
沒有直接共用：回測那份還要處理 equity curve／CAGR／Sharpe，混在一起會讓單純的「交易日誌
整體績效」函式背上不相關的參數。`ui/tabs/positions_tab.py` 的 `refresh_table()` 新增
`performance_stats_label`（放在工具列下面、表格上面），不管「顯示歷史」勾選框有沒有打勾，
都固定抓全部 `status="CLOSED"` 的交易去算——這個統計跟勾選框控制的「表格要不要顯示已收盤/
已取消的列」是兩件不同的事，不應該因為使用者只想看 OPEN 部位的表格、連帶把整體績效也藏起來。
**驗證**：`py_compile` 兩個檔案；用 `QT_QPA_PLATFORM=offscreen` 建立一個最小假物件（只塞
`performance_stats_label`）去呼叫 `_render_performance_stats`，確認輸出的 HTML／顏色（用
既有的 `gain_loss_color`）在「有資料」跟「完全沒有已平倉交易」兩個路徑都對；拿正式
`data/history.db` 的 30 筆已平倉交易跑 `compute_performance_stats`，勝率 63.3%／賺賠比 3.74
跟手動算的一致，但「淨利集中度」的前 2 名口徑跟上一輪分析不同——上一輪是以代號聚合（2308＋
8299 三輪合計佔 99.6%），這裡是以單筆交易聚合（只有 8299 最大的那一輪＋2308，佔 81.9%，
8299 另外兩輪沒排進前 2 名），是刻意選的較簡單實作。
**沒有**：沒有在真正的 PySide6 視窗裡用滑鼠實際點開「部位紀錄」頁驗證排版（只驗證了
`_render_performance_stats` 產生的 HTML 字串），這個 repo 目前似乎沒有針對
`tradingnote_tradejournal.py` 的 pytest 測試檔，`compute_performance_stats` 沒有寫自動化
測試，只手動跑過一次驗證數字。

---

## 2026-12-09（傍晚）補第四份對帳單＋改進分組演算法，找回被錯殺的交易

**動機**：user 又存了 `data/250201-0630.xls`（2025-02-01～06-30）。把它跟前三份一起用
`--dry-run` 試跑時發現，舊的 `find_incomplete_codes()`（整個代號只要「這批檔案裡淨賣出 > 淨
買進」就整個排除）邏輯過於粗糙：手動追查台積電(2330) 的原始成交紀錄才發現，它在 2025-06-10
有一筆賣出 480 股，但這批資料裡只查到 270 股的買進（代表另外 210 股的倉位建立在 2025-02-01
之前）——結果整個 2330 代號被排除，連後面 2025-08-07～09-11 那一輪完全乾淨、可以正確算出成本
的進出場也被一起丟棄。逐一檢查新排除清單裡的 `00679B`／`00687B`／`2330`／`6274`／`6509`／
`6997` 六個代號的原始紀錄，確認全部都是同一種模式：早期一筆（或幾筆）賣超，後面接著至少一輪
乾淨的買賣。
**改法**：改寫 `scripts/import_order_history.py` 的 `group_into_trades()`（移除 `find_incomplete_codes`
這個全域預篩選函式）：逐筆模擬多空時，遇到「賣出數量 > 目前追蹤到的持倉」不再整個排除該代號，
而是只拿追蹤到的那部分平倉（手續費／證交稅按股數比例分攤，因為原始資料只有整筆的合計金額，
沒有逐股分解），差額記錄到 `skipped` 清單（印出來、不寫入資料庫）、代表資料範圍外的舊倉位，
平倉後照常回到空手，後面同代號若有全新一輪買賣仍會正確分組；這批「部分回填」的交易會在
`notes` 標註金額是估算值。完全查不到任何成本基礎的賣出（空手狀態下的 SELL）才整筆跳過。
**驗證**：先用 `--dry-run` 確認新邏輯對已經驗證過的乾淨代號（0050／1519／2301／2308／2330
第二輪／2351／2881／6196／6548／00631L）分組結果完全不變；再確認 2330 現在正確分成「部分回填
的早期一輪」＋「完全乾淨的 2025-08-07～09-11 一輪」兩筆，跟手動追查原始紀錄的結果一致。
正式匯入前備份 `data/history.db`，刪掉上一輪匯入的 `trade_id` 11～24，把四份檔案一起重新
匯入成 `trade_id` 25～55（31 筆交易，比舊邏輯多救回 8 筆）。
**分析結果**：30 筆已平倉交易合計淨利 +1,265,486、勝率 63.3%、賺賠比約 3.74；但集中度極高——
2308（+417,742）跟 8299／群聯 三輪交易（合計 +842,673）兩個代號加起來佔了總淨利的 99.6%，
其餘交易整體幾乎打平打平，光寶科(2301) 那組「追價加碼沒停損」仍是單一代號最大虧損（三筆合計
-325,618）。
**沒有**：`006208` 那筆完全查不到任何買進的賣出沒有解開；沒有找 2025-02-01 之前的對帳單；
`scripts/import_order_history.py` 的程式碼改動還沒跟上次匯入腳本的 commit（b8a2f4d）一起處理，
是否要再開一個 commit 要跟 user 確認。

---

## 2026-12-09（下午）補第三份對帳單後重新匯入，結論翻盤

**動機**：上午那次匯入（見下一則）因為只有 2026 年的兩份對帳單，台達電(2308) 被排除（賣出
1,700 股但查到的買進只有 100 股），算出來的「整體績效」是不完整的。user 後來又存了
`data/250701-1231.xls`（2025-07-01～12-31），補上了這段缺口。
**改法**：`scripts/import_order_history.py` 本身沒有改——它原本就支援一次餵多份檔案、跨檔案合併
後再分組，所以不用改程式，只要重新呼叫。但因為上午已經把舊的匯入（`trade_id` 3～10，8 筆交易）
寫進使用者正式的 `data/history.db`，直接把新檔案跟舊檔案一起再匯入一次會造成同一批成交重複兩份，
所以先 `DELETE FROM trades WHERE trade_id BETWEEN 3 AND 10`（schema 的 `ON DELETE CASCADE`
會連 `trade_executions` 一起清掉），確認剩下的只有使用者自己原本測試用的 2 筆（trade_id 1、2）
之後，再把三份檔案一起餵給腳本重新匯入。
**結果**：148 筆成交→排除 `00675L`／`2454`／`2610`／`2646`／`6509`／`6997`／`8299` 共 34 筆
（這批代號的倉位更早、2025-07-01 之前就建立，還是不在這三份檔案裡，一樣不猜進場價）→分組成
14 筆交易（trade_id 11～24，13 筆平倉、1 筆未平倉）。最關鍵的變化：台達電(2308) 這次正確分組成
一筆完整交易（2025-11-20 進場～2026-01-30 出場，均價 962.24→1214.71，**+417,742／+26.2%**），
是全部 14 筆交易裡最大的一筆獲利。整體結論因此翻盤：13 筆已平倉交易合計淨利 **+385,448**
（上午只用 2026 資料算出來的是淨虧 -182,536）、勝率從 57% 變成 69%、賺賠比從 0.51 變成約 2.0。
光寶科(2301) 那三筆「追價加碼、沒有停損、分批認賠」的分析結論不受影響（那三筆都發生在 2026，
這次補的資料跟它們無關），但「整體績效不佳」這個結論完全是上午資料不完整造成的錯誤印象。
**驗證**：先用 `--dry-run` 把三份檔案一起跑過一次，確認分組結果（14 筆，2308 變成一筆完整的
CLOSED）跟預期一致，再正式匯入；匯入前後都備份了 `data/history.db` 到 scratchpad。
**沒有**：那 7 個還缺進場資料的代號（`00675L` 等）更早的對帳單沒有找到，這部分績效仍然不完整；
沒有把這次的分析結論寫回 app 裡的任何畫面，只是口頭／對話裡跟使用者說明。

---

## 2026-12-09（上午）下單歷史匯入腳本

**動機**：user 有券商匯出的全部下單時間資料（成交回報），想匯入既有的交易日誌並分析整體績效跟
進出場點位有沒有一個綜合的意義。問清楚後確認資料是券商/下單軟體匯出的 CSV 或 Excel，user 放進
`data/` 後發現實際是兩份 `.xls`（`260101-0630.xls`／`260701-1209.xls`，涵蓋 2026 全年），`file`
指令顯示其實是 Big5 編碼的 HTML 表格（台灣券商常見的匯出格式，不是真的 Excel 二進位檔）；欄位是
成交日期／類別（現股買進／現股賣出）／股票「名稱(代號)」／股數／單價／成交金額／手續費／代繳
交易稅／…／客戶應收付金額。
**改法**：新增 `scripts/import_order_history.py`。核心是兩段：
①`group_into_trades`：依代號逐筆模擬多空，空手時遇到 BUY 開一筆新交易，之後同代號 BUY 視為加碼、
SELL 視為減碼，減到 0 視為平倉，之後再出現同代號 BUY 會開全新一筆交易——「一次完整進出場週期＝
一筆交易」，不是「每一天」或「每一筆成交」。
②`find_incomplete_codes`：自動找出「賣出股數 > 檔案裡查到的買進股數」的代號（代表這部分倉位是
檔案時間範圍之前就建立的，不在這批資料裡），直接排除、不猜測進場價——這次資料裡台達電(2308)
賣出 1,700 股但只查到 100 股買進，被自動排除。
分組完後呼叫既有的 `tradingnote_tradejournal.open_trade`／`record_execution`／`close_trade`，
讓 `_recalculate_rollup`（加權平均成本法）去算 avg_entry_price／avg_exit_price／net_pnl，不自己
重算一套邏輯。`initial_stop_loss`（schema NOT NULL）用進場價當佔位值，notes 寫明「無原始停損規劃」，
避免誤會成真的有設過停損。`record_execution` 平倉時把 `closed_at` 設成「現在」而不是真正收盤日，
額外呼叫一次 `close_trade(closed_at=最後一筆成交日)` 修正，否則之後算持有天數會是錯的。
**驗證**：`--dry-run` 跑過一次確認分組（51 筆成交→排除 2308 共 5 筆→分組成 8 筆交易，7 筆平倉、
1 筆未平倉）跟手動解析比對完全一致；用 `--db` 指向一個全新的暫存資料庫實際匯入一次，8 筆交易的
`avg_entry_price`／`avg_exit_price`／`net_pnl`／`opened_at`／`closed_at` 跟之前手動呼叫
`tradingnote_tradejournal` API 匯入正式 `data/history.db` 時的結果逐欄位比對完全相同（包含一筆
`net_pnl` 用加權平均成本法手動重算驗證過：6548 這筆因為第一次部分出場時用的是當時的均價 57.81，
不是全部出光時的均價 52.72，實際算出 net_pnl=18,191 而不是用「總買進現金流 vs 總賣出現金流」算
出的 77,035——後者沒有正確反映分批出場當時的成本基礎）。正式匯入已寫進使用者的 `data/history.db`
（匯入前備份了一份到 scratchpad）。
**沒有**：自動去重——同一份檔案跑兩次會建立兩份重複的交易，使用時要注意不要對同一個日期範圍重複
匯入；沒有寫自動化單元測試（判斷是一次性/偶爾用的匯入工具，不是常駐 app 功能，`--dry-run`＋手動
比對已經覆蓋了分組邏輯跟資料庫寫入兩個風險點，沒有另外補 `test_*.py`）；沒有處理台達電(2308) 這類
資料範圍外建立的倉位（需要使用者自己找更早的歷史，或接受那段績效不完整）；沒有自動偵測券商匯出
格式的版面差異（換券商可能要調整 `_ROW_PATTERN`／欄位順序）。

---

## 2026-11-29 資金流向泡泡圖縮放會自己彈回去

**動機**：user 回報「資金流向模組象限放大後會自己彈回去原本的大小」。追查發現 `tradingnote_gui.py`
啟動時建了 `_flow_revision_timer`（`QTimer`，每 1000ms 跑一次 `_refresh_flow_on_revision`），只要
`get_data_revision(HISTORY_DB_PATH)` 跟上次不同（任何背景同步寫入資料庫都會動），就呼叫
`refresh_flow_tab()` → 背景重新分析 → `_apply_flow_dashboard` → `populate_flow_chart` 整張重畫。
而 `populate_flow_chart`（`ui/charts/flow_chart.py`）收尾原本無條件呼叫 `chart.enableAutoRange()`；
pyqtgraph 的 `ViewBox.setRange`（滾輪／觸控板捏合縮放最終都會呼叫到）預設會 `disableAutoRange`，
所以使用者放大某個象限後 autoRange 其實已經關閉——但只要背景的 1 秒輪詢剛好偵測到修訂號變化，
下一次重畫又會重新 `enableAutoRange()`，把視圖貼回完整範圍，使用者放大的象限就「自己彈回去」。
**改法**：只動 `populate_flow_chart`。在函式最前面用 `vb.autoRangeEnabled()` 判斷使用者是否已手動
縮放（兩軸都是 `False` 代表有），並把這次呼叫的座標語意（`mode`／`valuation_metric`／`avg_days`／
`classification_label`／`overlapping_groups`）存成 `chart._flow_signature`，跟上次比較。語意不變
（代表只是背景revision刷新同一張圖）且使用者已手動縮放時，重畫後改用 `vb.setRange(xRange=.., yRange=.., padding=0)`
還原原來的視圖範圍，而不是 `enableAutoRange()`；語意改變（使用者主動切換模式／估值指標／天數／
分類）時維持原行為，重新 `enableAutoRange()` 貼合新資料。沒有資料（`empty_hint` 分支）維持原本
`clear_zoom_limits`，不受影響。
**驗證**：`/opt/homebrew/bin/python3.12 -m py_compile ui/charts/flow_chart.py` 通過；寫一個
offscreen 驗證腳本（monkeypatch `compute_industry_flow` 回傳假的 `IndustryFlow` 清單，模擬
`vb.scaleBy` 放大後，用相同參數再呼叫 `populate_flow_chart` 一次確認 `viewRange()` 不變，
再換 `avg_days` 呼叫一次確認 autoRange 重新打開、範圍回到貼合全部資料），結果符合預期（腳本為
一次性驗證，未留在 repo）；`test_chart_style.py`／`test_stock_charts.py`／`test_tradingnote_flow.py`
（`unittest`，`QT_QPA_PLATFORM=offscreen`）全過。
**未做**：實機用滑鼠滾輪／觸控板捏合在真正的資金流向頁面操作驗證（這台機器開發環境沒有
GUI 互動權限，只能跑 offscreen）；沒有檢查其他也呼叫 `enableAutoRange()`／背景 timer 重畫組合的
圖（`ui/pages/institutional_flow_page.py` 等）是否有同類隱患，只修了 user 回報的這一張圖。

---

## 2026-10-21 啟動／切頁卡頓：耗時 DB 查詢移出 GUI thread

**動機**：user 回報啟動與切頁不順；原則是 GUI thread 不做耗時工作。用 offscreen 載入真實資料庫副本、5ms QTimer 量 GUI thread 最大停頓＋cProfile，找到最大兩個同步瓶頸。
**量測（改前→改後，副本、含 cProfile 開銷）**：視窗建構阻塞 6.3s→1.1s；啟動後與切分類時 GUI 最大停頓約 3.5s→0.15~0.27s。
**改法**：①`_refresh_screener_if_stale`（`ui/tabs/flow_tab.py`）每次 dashboard 套用都在 GUI thread 跑 `screen_dates`（百萬列 GROUP BY，約 3s）→ 日期掃描、重篩、讀取結果全進背景（`_start_screener_task`，`_fill_screener_dates` 可吃預讀結果）；
②`screen_dates`、`get_available_dates` 以 `get_data_revision`（daily_prices 任何寫入都遞增）為鍵快取；③設定頁 `_refresh_history_status`（`get_history_status` 約 1.8~5s）改背景，重疊呼叫合併成跑完再算一次。
**驗證**：screener／flow／chips／institutional_history／tasks／journal_gui 單元測試 67 項通過；`test_tradingnote_flow_gui` 與改前同一行失敗（`flow_list` 無資料，已用 HEAD 副本確認），失敗收尾時多一個 temp 資料庫被背景執行緒佔住的 PermissionError。
**未做**：①`_connect` 每次跑 DDL／trigger、`get_data_revision` 每秒輪詢（單次約 4ms，量測上不是主因）；②`group_big_holder_changes`／`big_holder_changes`／`stock_net_for_dates` 仍在 GUI thread（各約數十 ms）；③`positions_tab.refresh_table` 與 `flow_tab._open_tdcc_backfill`（取 `get_industry_map`）在產業對照超過 7 天未更新時會在 GUI thread 連網（啟動預載通常已更新，我在未預載的副本量到 35s）；④實機操作未驗證。

---

## 2026-10-14 前 50 名顯示每週大戶走勢

`big_holder_changes` 回傳每檔 `trail`（基準週到最新週每週占比），前 50 名新增「大戶占比走勢%」欄與 tooltip，讓它與每日選股一樣能看趨勢。驗證：單元測試、offscreen 真實 app（國巨 68.87 → 68.45）。**未做**：族群清單、成分股明細的走勢。

---

## 2026-10-14 選股名單顯示每週大戶占比

**動機**：user 覺得國巨的大戶變化不對；查證資料與集保官網一致（CSV 與官網查詢逐檔對過），原因是兩週淨增加掩蓋最近一週下降，且前 50／族群清單與選股的比較基準不同。
**改法**：維持條件；`screener_results` 加 `big_trail`（基準週到最新週每週占比），名單新欄「大戶占比走勢%」與 tooltip。另新增 `scripts/backfill_tdcc.py`，
`TdccQueryClient` 補接 `http.client.HTTPException`（補上櫃時遇到 IncompleteRead 整批中斷）。
**驗證**：單元測試；真實資料 3105／2327 走勢正確。

---

## 2026-10-14 每日選股

**動機**：user 要每天資料更新後產生一份名單，條件為兩週內大戶增加、融資連續減少、增量比>1、MFI<80，且條件日後要能用程式調整並留下紀錄。
**改法**：`tradingnote_screener.py`（參數常數＋`RULES` 清單，全部通過才入選）、兩張結果表、排程掛上、GUI「每日選股」分類，文件 `docs/SCREENER.md`。
資料庫沒有高低價，MFI 用收盤價當典型價、成交金額當資金流；融資連減預設 3 日；增量比＝量比（前 5 日均量）。補集保視窗快速選項改為最近 3 週（需最新週與兩週前）。
**驗證**：單元測試、offscreen 真實 app（1974 檔母體 → 1 檔入選；各條件單獨通過 4／259／911／1769 檔）。**未做**：回測、實機操作；集保 3 週資料尚未補齊。

---

## 2026-10-14 成分股明細加大戶占比Δ

雙擊族群的成分股對話框新增「大戶占比Δ(pp)」欄，tooltip 顯示兩週占比與日期；沒資料顯示「—」。驗證：offscreen 建對話框，以真實資料確認數值。**未做**：實機點擊。

---

## 2026-10-14 族群層級大戶占比Δ

**動機**：user 要把個股大戶占比變化彙總到族群。
**改法**：族群占比用股數加權（不是個股占比平均，避免小型股權重過大）；只用前後兩週都有資料的成分股，防止成員不同造成假變化；覆蓋不足標 *。
**驗證**：單元測試（加權、同批成員、缺基準週排除）；offscreen 真實 app 清單有數字。**未做**：進強度分數、概念分類的覆蓋率檢查。

---

## 2026-10-14 前 50 名新增「大戶占比Δ」欄

**動機**：user 要把集保大戶占比的變化放進資金流向頁。
**改法**：`big_holder_changes`：400 張以上（級別 12–15）占比，區間結束前最新週 − 區間開始前最新週，單位百分點；缺任一週回傳空。
**驗證**：單元測試；offscreen 開真實 app 確認欄位與 2330 數值。**未做**：族群層級、強度分數；多數股票尚未補歷史所以多為「—」。

---

## 2026-10-14 集保歷史回補對話框

**動機**：CSV 只有最新一週，大戶占比變化需要歷史；FinMind 對應資料集要付費等級（免費帳號回 400）。
**改法**：集保官網 `qryStock` 可查約一年（51 週），逐檔逐週 POST，表單 token 一次性、每次回應帶下一個，故請求循序、間隔 1 秒。
`tdcc_checked` 記錄已完成（含查無資料）的組合，讓回補可中斷續跑；連續失敗 5 次停止。UI 為不擋主視窗的對話框，暫停用自己的 Event
（`BackgroundTask.cancel` 會丟掉完成回呼）。
**驗證**：解析／中斷續跑單元測試；offscreen 對真實官網驅動對話框完成開始→暫停→續跑→完成。**未做**：實機操作、全市場完整長跑。

---

## 2026-10-14 籌碼資料儲存（融資融券、集保）

**動機**：user 想用集保與更多籌碼資料輔助資金流向；決定先存資料、之後再接分析。
**改法**：新增 `tradingnote_chips.py` 與兩張表。融資融券來自 TWSE `MI_MARGN`＋櫃買 `margin/balance`（可帶日期、單位張），
以 `daily_prices` 日期為交易日曆，上市櫃都成功才寫入；集保來自 TDCC open data CSV（`id=1-5`），只保留 `daily_prices` 出現過的代號，
同一週不重複寫。排程與回補腳本一併更新。
**驗證**：`test_tradingnote_chips`（欄位解析、集保存檔與大戶占比）；實際打 TWSE／櫃買／TDCC 端點確認欄位，上市融資餘額合計與官方「合計」列吻合。
**未做**：沒有接進分析／畫面；沒有檢查 ETF／權證在融資表裡的處理；集保歷史尚無法回補。

---

## 2026-10-13 資金流向「最強族群排行」

**動機**：user 想先看哪些族群最強，並用它輔助理解散佈圖；問到淨流入是否為真實數據。
**查證**：`directional_flow_value`＝成交額×加權當日漲跌幅，是量價推估（程式碼註解亦寫明）；法人金額＝淨股數×當日收盤，為公布數據換算。
**改法**：新增強度排行長條圖（法人 50／動能 30／量能 20，百分位加權），置於散佈圖上方；hover 看明細、點擊開成分股。
**驗證**：offscreen 合成資料渲染截圖、新增單元測試。**未做**：實機操作；法人強度分母為近似值。

## 2026-10-13 資金流向象限圖易讀性改版

**動機**：user 覺得象限圖不夠明顯、顏色意義太多（分類雜湊填色＋方向外框＋紅綠象限底色）、標籤重疊或缺漏。

**改法**：象限底色加濃、名稱釘在視窗角落；泡泡填色＝方向、大小＝資金比重、移除分類雜湊色與清單色塊；
共用 `select_bubble_labels` 碰撞過濾並優先標重點象限，其餘泡泡淡化；估值模式象限不用紅綠；同步模式 X 加抖動；
新增「今日重點」清單；法人泡泡圖補象限底色與名稱。

**驗證**：offscreen 合成資料渲染三模式並截圖檢視；`test_chart_style`、`test_stock_charts` 通過。
**未做**：實機操作；趨勢軌跡（RRG 式尾巴）與頁面重整（本次範圍外）；`test_tradingnote_flow_gui` 既有失敗未處理。

## 2026-10-11 「更新法人資料」區分「抓失敗」與「已是最新」

**動機**：user 回報更新後看不到結果。查到 `history.db` 法人資料停在 9/24，9/28～10/8 先前每次更新都抓失敗被略過，
但狀態列只會顯示「已是最新」，看不出是失敗。當下端點已恢復，手動跑 `ih.backfill` 補了 8 天（9/29～10/8），
9/28 被標成非交易日（沒確認是否颱風休市）。

**改法**：`ih.backfill` 新增選用參數 `failures`（list），抓取失敗被略過的日期會 append 進去，回傳值不變；
`InstitutionalFlowPage._start_update` 收到後用 `_update_summary` 在狀態列分開顯示「已更新 N 天」／「N 天抓取失敗（最近：…）」／「已是最新」。

**驗證**：新增 2 個測試（`failures` 回報、`_update_summary` 文案），`test_tradingnote_institutional_history` 34 題通過。
**未做**：沒有實機點按鈕看狀態列。根本原因（為何先前更新失敗）沒查到，推測是端點暫時擋住。

## 2026-10-11 「法人資金流去哪？」併進「資金流向」頁

**動機**：user 要求把獨立的「法人資金流去哪？」導覽頁整合進「資金流向」。

**改法**：`InstitutionalFlowPage` 整頁原樣嵌入 `ui/tabs/flow_tab.py` 的分類按鈕列，新增第 6 個按鈕
「法人資金流去哪？」（`_build_institutional_flow_page_section`，內頁最小高度 780）；`tradingnote_gui.py`
`_page_specs` 移除該項，左側導覽由 7 頁變 6 頁。`showEvent` 的自動 reload 照常運作。

**驗證**：`test_tradingnote_flow_gui` 的頁數斷言改為 6，並確認內頁掛在 `flow_section_stack` 下，這兩個斷言通過；
該測試後段仍有既有的 `+21.00%` 失敗（跟這次無關）。**未做**：沒有實機開 GUI 看版面（內嵌後外層與內頁各有一個捲動區）。

---

## 2026-10-10 製圖統一化：`ui/charts/base.py`

（2026-10-13 rebase 到 `964f945` 之後才 push；同期另一個 session 的併頁 `fd9a70d` 保留，這邊的重複併頁捨棄。）

**動機**：所有圖都是 pyqtgraph，但 7 個檔案各自 setBackground／showGrid／mkPen：背景有 `COLOR_SURFACE`／`COLOR_CARD_BG`
兩種；`ui/charts/detail.py`、`ui/dialogs/futures.py` 用 matplotlib tab10 hardcode hex（違反 `ui/theme.py` 的規則）；
同一個法人在個股明細（外資 `#1f77b4`、投信綠、自營商紅）跟「法人資金流去哪？」頁（外資 accent、投信琥珀）顏色不同，
而且紅綠跟漲跌語意撞色；縮放限制、auto-range 按鈕、觸控板捏合、hover 提示各圖有的有有的沒有；歷史股價圖點擊會
同時出現兩套查值（StockChart readout＋`_setup_price_chart_click` 浮動標籤）。另外「法人方向」發散圖
（`_populate_institutional_direction_chart`）用 hardcode RGB 畫買超綠／賣超紅，是 2026-09-15 改「正紅負綠」時漏改的。

**改法**：
1. `ui/theme.py` 新增圖表 token：`CHART_BG`（＝`COLOR_CARD_BG`）、`CHART_GRID_ALPHA`、`CHART_LINE_WIDTH`、
   `CHART_TITLE_SIZE`、四個新分類色、`SERIES_PALETTE`（避開紅綠）、`ENTITY_COLORS`（外資藍／外資自營商青／投信琥珀／
   自營商紫／自營商(避險)粉、融資融券、VPT、MFI…；前10大買方／賣方沿用紅買綠賣）。
2. 新增 `ui/charts/base.py`：`ChartWidget`（從 `FlowChartWidget` 抽出的觸控板捏合縮放）、`style_plot`／`new_plot`
   （背景、格線、軸線／刻度色、隱藏 auto-range 按鈕、圖例；互動只有 `"zoom"`／`"static"` 兩種）、`series_color`、
   `signed_bars`、`line`、`ref_line`、`set_title`、`set_axis_label`、`empty_state`、`bubble_scatter`（兩個泡泡圖共用）、
   `limit_zoom_to_data`、`fit_series`（原本 detail.py 每張圖重複的 setRange 區塊）、`set_date_ticks`／`apply_chart_theme`
   （從 `ui/stock_charts.py` 搬來，舊位置保留 re-export）。
3. 各檔改用：`detail.py`（8 張圖＋技術分析；三大法人／法人分別合併成 `_populate_cumulative_flow_chart`，借券兩張合併成
   `_populate_single_series_chart` 並補上原本沒有的縮放下限；刪 `_setup_price_chart_click`）、`flow_chart.py`、
   `institutional_flow_page.py`（刪 `_new_plot`；買賣榜／土洋圖改 static；泡泡圖、類股資金流圖補縮放下限）、
   `flow_tab.py`（方向圖改 static，原本可 x 縮放）、`futures_tab.py`、`dialogs/futures.py`、`tradingnote_gui.py` 全域背景。
4. 新增 `test_chart_style.py`：掃 `ui/`＋`tradingnote_gui.py` 不得有 hex 字面值與 `pg.PlotWidget(`（theme.py／base.py 除外），
   並驗證背景、實體色、正負長條色、static 鎖滑鼠。

**行為差異**（刻意的）：圖背景全部變成卡片底色；個股明細各線條顏色改變；方向圖紅綠對調（修 bug）；標題字級統一 11pt
（泡泡圖原本 13pt、期貨 10pt）；軸標籤統一 muted 色；圖例統一右上角；歷史股價圖點擊只剩虛線＋上方 readout。

**驗證**：`unittest discover` 83 題，只剩既有的 `test_tradingnote_flow_gui` 1 個失敗（改動前同樣失敗）。offscreen 用合成資料
渲染個股 8 張圖、技術分析、雙資料比較、方向圖、期貨趨勢、類股資金流截圖檢查；另用 HEAD 版本渲染方向圖，確認原本確實是
買超綠。**未做**：沒有實機開 GUI 用滑鼠／觸控板操作過縮放、hover、點擊；泡泡圖（需要 dashboard／DB 資料）只跑過 import
與單元測試，沒有截圖。

---

## 2026-10-01 結構整理：拆 tradingnote_gui.py、整理 repo 根目錄

**動機**：`tradingnote_gui.py` 5,421 行（helper、10 個對話框、約 40 個圖表函式、約 100 個方法的
`TradingNoteWindow`）是 ARCHITECTURE.md 列的頭號架構債務；每個新功能都改同一個檔案，diff／review／
Claude 與 Codex 交接成本都高。repo 根目錄另外混著跟專案無關的個人檔案（推薦信 .docx）與已停用的 `HANDOFF.md`。

**改法**（分支 `refactor/gui-split`，每一步一個 commit，純搬移不改行為）：
1. repo 整理：刪 `Recommendation_Letter_*.docx`×3、`HANDOFF.md`（AGENTS.md 改指向 STATUS.md／CHANGELOG.md）；
   `CONCEPT.MD`／`GEMINI.md` → `docs/`；`refresh_concepts.py`／`generate_concept_md.py`／`bench_chart_loading.py`／
   `claude.bat` → `tools/`（加 `tools/_bootstrap.py`，同 `scripts/` 的做法；`generate_concept_md.py` 輸出改到
   `docs/CONCEPT.MD`；`claude.bat` 改 `cd` 到上一層）。
2. 葉節點 helper → `ui/widgets.py`／`ui/format.py`／`ui/badges.py`／`ui/workers.py`；`data/` 路徑常數 →
   `ui/app_paths.py`，所有用到的地方改寫成 `app_paths.X`（呼叫當下讀屬性）。
3. 圖表 → `ui/charts/flow_chart.py`、`ui/charts/detail.py`。
4. 對話框 → `ui/dialogs/*.py`；9 個對話框改繼承新的 `ui/widgets.DialogBase`（放大鈕 flag 收成一處）。
5. `TradingNoteWindow` 的六個分頁 → `ui/tabs/*_tab.py` mixin（settings、futures、journal、positions、stocks、
   flow 各一個 commit）。`COLUMNS` 跟著搬到 `positions_tab.py`、`FUTURES_COLUMNS` 等類別屬性跟著期貨 mixin。

搬移用一支一次性腳本做（依 AST 切出定義、依原檔全域名稱自動產生每個新模組的 import），不是手動剪貼。
測試只改 import／patch 目標，assertion 沒動：`test_stock_charts.py` 改 import `ui.charts.detail`、
`test_tradingnote_chip_badges.py` 改 import `ui.badges`、兩個 GUI 測試改覆寫 `ui.app_paths`，
`test_tradingnote_flow_gui.py` 新增 `_patch_gui_name()`，把同一個函式在 `tradingnote_gui` 與所有 `ui.*`
模組裡的參照一起 patch。

**驗證**：
- 每一步都跑完整 `discover`：77 題，結果跟拆檔前完全相同（只剩既有的 `test_tradingnote_flow_gui`
  `flow_list.topLevelItem(0)` 為 None 那 1 個失敗）。
- pyflakes（裝在暫存目錄，沒有加進 requirements）對 `tradingnote_gui.py`＋`ui/` 零警告。
- 拿原始 `tradingnote_gui.py`（`128e204`）跟拆檔後逐一比對 170 個函式／類別／視窗方法的 AST：除了
  `X_PATH`→`app_paths.X_PATH` 與 `DialogBase` 兩項刻意改動外完全一致；`TradingNoteWindow` 的方法集合沒有多也沒有少。
- `tools/bench_chart_loading.py` 拆檔後可正常跑，數字跟先前同量級。

**未做**：沒有實機開 GUI 逐頁點擊驗證（測試只涵蓋視窗建立＋部分頁面）；mixin 還沒改成獨立 page widget；
`_` 前綴的函式名稱跨模組 import 後語意上已不是「私有」，這次刻意不改名，避免一次動太多。

---

## 2026-09-28 修 Windows tzdata 依賴缺漏＋測試跨檔污染（journal_gui 卡片高度）

**動機**：pull 完 9/26 的法人歷史功能後在 Windows 上跑測試套件，`tradingnote_institutional_history.py`
模組層級的 `ZoneInfo("Asia/Taipei")` 直接 `ModuleNotFoundError: No module named 'tzdata'`——Windows
沒有內建 IANA 時區資料庫（macOS/Linux 通常有系統時區資料庫，所以先前開發時沒發現），擋掉約 6 個測試檔
的 import。

**改法**：
- `.venv` 裝 `tzdata`，`requirements.txt` 加一行 `tzdata; sys_platform == "win32"`（只在 Windows 裝，
  其他平台裝了也無害但沒必要）。
- 修完後重跑全套 `discover`，剩 `test_tradingnote_journal_gui` 一個新失敗
  （`journal_cards[0].height()` 92≠132）；單獨跑這個檔沒事，只有 `test_stock_charts.py` 跑在它之前
  時才發生。追查發現 `test_stock_charts.py` 的 `StockChartTests`/`DetailChartPanelTests.setUpClass()`
  對整個 test process 共用的 `QApplication` 呼叫 `setStyleSheet(STYLESHEET)`/`setFont(...)`，沒有對應
  `tearDownClass()` 還原——QSS 的 `QPushButton{padding:...; min-height:...}` 讓 journal 分頁整體內容
  高度超過測試視窗（760×600），Qt layout 過度擁擠時連 `setFixedHeight()` 鎖定的 widget 都會被壓縮到
  小於指定值。寫了一次性重現腳本（未保留）確認：套用該 stylesheet 後即使視窗給到 1200×700，卡片高度
  也從預期的 164 掉到 59；不套用則精準等於 164/132。
- 修法：`StockChartTests`/`DetailChartPanelTests` 各加 `tearDownClass()`，還原
  `setStyleSheet("")`/`setFont(QtGui.QFont())`，讓後面才跑的測試檔看到乾淨的共用 `QApplication`。

**驗證**：`test_stock_charts test_tradingnote_journal_gui` 單獨跑、以及完整 `discover`（77 題）都
確認只剩 1 個既有失敗（`test_tradingnote_flow_gui`，在 pull 前的 `215f9a4` 就已經用不同錯誤訊息
失敗，跟這兩批改動都無關，未修——超出本次範圍）。

**未做**：`test_tradingnote_flow_gui` 那個既有失敗沒有一併修；沒有順手清掉 `test_stock_charts.py`
以外其他測試檔可能存在的類似共用狀態污染（沒有逐一排查每個測試檔是否也修改了 process 全域狀態）。

---

## 2026-09-26 「法人資金流去哪？」GUI 頁＋三大法人逐日歷史

**動機**：user 要一個仿 CMoney 主力動向頁的功能，每天盤後看三大法人在各類股的買賣超。
先盤點既有程式碼：T86／TPEx 法人抓取、股數×收盤價的族群聚合、`industry_map`、上市 402 天
`daily_prices` 都已經有了，缺的是「法人歷史」（STATUS.md 原本就列為已知缺口：主力同步買超只有
最新一筆）。一開始依原始規格做成獨立的 Next.js `web/`（只唯讀 history.db），user 看完指出
「這個功能要整合進 tradingnote」，改成 GUI 頁、移除 `web/`（連同 Node 依賴）。

**端點實測（2026-09-24 資料）**：
- T86 `rwd/zh/fund/T86?date=YYYYMMDD` 可查歷史；非交易日 `stat` 為「很抱歉，沒有符合條件的資料!」。
- BFI82U 五列＋合計；外資＝「外資及陸資(不含外資自營商)」＋「外資自營商」，自營＝自行＋避險。
- 櫃買新版 `/www/zh-tw/insti/dailyTrade?type=Daily&sect=EW&date=YYYY/MM/DD`（24 欄：外資合計
  第 10 欄、投信第 13 欄、自營合計第 22 欄）、`/insti/summary`、`/afterTrading/dailyQuotes`
  都可帶日期；非交易日 `stat=ok` 但表格為空。openapi 版只能拿最新一天。

**改法**：
- 新 `tradingnote_institutional_history.py`：6 張自有表、解析／回補（3 秒間隔、非交易日記在
  `institutional_calendar`、某市場資料不齊就整天不寫）、純函式指標（加速流入、連續買賣、5/20 日
  累計、等權 5 日漲跌）預先算進 `sector_metrics`／`stock_metrics`；讀取函式與盤後摘要句
  （`summary_text`）、土洋判斷（`tu_yang_tag`）也在這裡，GUI 不做計算。
- 新 `ui/pages/institutional_flow_page.py`（`ui/pages/` 第一個頁面，沒有再往 5400 行的
  `tradingnote_gui.py` 裡塞）：左側導覽第 2 頁，沿用 SectionCard／StatCard／InsightCard／
  SignalBadge 與 `flowSectionButton` 分類按鈕慣例；`tradingnote_gui.py` 只加 import 與
  `_page_specs` 一列。
- `tradingnote_history.fetch_tpex_historical_day()`：上櫃歷史收盤改走櫃買 dailyQuotes，不再只能靠
  FinMind 額度；寫入仍走 `upsert_daily_prices`。
- `tradingnote_flow.FlowAnalysisService`：流向區間每天都有法人歷史時，「主力同步買超」改用區間加總，
  否則退回原本的最新快照。
- `scripts/`（backfill／fetch_daily／recompute／launchd 範本＋README）、`sector_overrides.json`。

**驗證**：
- `test_tradingnote_institutional_history.py` 32 項全過（加速流入、連續天數、窗口、解析器、類股覆寫、
  端到端 compute_metrics、讀取函式、摘要句、土洋判斷、區間聚合、回補跳過假日）。
- 回補 60 個交易日（2026-07-02～09-24，7/10、9/25 正確判定為休市）。9/23 全部 18,134 檔個股股數
  跟既有 `institutional_cache.json`（openapi 快照）逐檔一致；9/18 類股外資加總 +1,049 億 vs
  交易所公布 +1,085 億（差額為 ETF）。
- GUI 頁用 offscreen 腳本以真實 history.db 建立、切換四個分類與法人、開類股明細，逐張截圖目視：
  泡泡標籤重疊（改成只標最突出且不互相重疊的 6 個）、累計線被柱子蓋住（右軸 ViewBox 提高 Z）
  兩個問題已修；熱力圖依數值排序（非字串）已驗證。
- **未做**：沒有實機開完整 `tradingnote_gui.py` 用滑鼠操作；`test_tradingnote_flow_gui` 頁數斷言已從
  6 改 7，但該測試在 HEAD 版本就有另一個既存失敗（`flow_list` 為空），不是這次造成；launchd 排程
  只提供範本沒有實際載入。

---

## 2026-09-24 期貨頁：股票期貨標的清單／大額部位抓取失敗改為可見警示

**動機**：user 回報「期貨連動個股查詢失效」——「期貨」分頁搜尋框可以用股票
代號／名稱找對應的股票期貨（例如輸入「2330」或「台積電」找到 `CDF`），這個
比對完全靠 `_filter_futures_table`（`tradingnote_gui.py:5170`）讀
`self._futures_ssf_map`。查證：

1. 直接打 `https://openapi.taifex.com.tw/v1/SSFLists`（TAIFEX 股票期貨標的
   清單端點），回傳格式／欄位名稱（`Contract`／`StockCode`／`StockName`／
   `UnderlyingStock`）跟 `build_ssf_map()`（`tradingnote_taifex.py:273`）
   預期的完全一致，320 筆全部能正確解析——排除「TAIFEX 改版把解析邏輯弄
   壞」的假設。
2. 找到 `refresh_futures_tab`（`tradingnote_gui.py:5117`）裡 `ssf_map` 的
   抓取包在 `try/except PriceFetchError` 裡，失敗時退回空字典
   `{}`，**完全沒有任何提示**（沒有 log、沒有畫面警告）——這是刻意設計
   （股票期貨標的清單是輔助資訊，抓失敗不該讓整個期貨表格跟著壞），但代價
   是使用者完全看不出「搜尋找不到股票期貨」是暫時性的抓取失敗，還是功能
   真的壞了，看起來就是「失效」。`large_traders_rows`（大額交易人未沖銷
   部位）的抓取有一模一樣的靜默 fallback 模式。
3. 推論根因是某次抓取遇到網路瞬斷／TAIFEX 端點暫時打不到（實測當下端點
   本身正常），不是永久性壞掉——但因為完全靜默，使用者跟之後除錯的人都
   沒有任何線索可以判斷。

**改法**：`refresh_futures_tab` 的 `fetch()` 內層兩個 `try/except
PriceFetchError` 各多記一個 bool（`ssf_failed`／`large_traders_failed`），
隨結果一起傳給 `on_done`；`on_done` 組出 `futures_status_label` 文字時，
任一為真就在既有的「資料日期：...」後面附加「⚠ 股票期貨標的清單載入失敗，
暫時無法用股票代號／名稱搜尋股票期貨」／「⚠ 大額交易人未沖銷部位載入失敗，
暫無資料」（兩者可同時出現，用「；」分隔）。沒有改動 fallback 的行為本身
（仍然退回空 map／空清單，不讓整個表格壞掉），只是把原本完全靜默的失敗
變成使用者看得到的警告，跟既有 `on_error`（完全抓不到期貨盤後行情時的
錯誤訊息）共用同一個 `futures_status_label`。

**驗證**：`python3.12 -m py_compile tradingnote_gui.py` 過；
`python3.12 -m unittest discover -p "test_*.py"` 全部既有測試沒有新增
失敗（跟改動前的既有失敗項目一致，見 2026-09-23 條目的驗證方式）。**未做**：
沒有幫這支函式寫專屬單元測試（`refresh_futures_tab` 是 `TradingNoteWindow`
主視窗的方法，高度耦合一整批 `self._futures_*` instance 屬性，跟現有期貨
頁其他邏輯一樣沒有專屬測試覆蓋，屬於既有的測試缺口，不是這次新增的債）；
也沒有實機真的觸發一次「抓取失敗」（網路瞬斷難以本地穩定重現）去目視確認
警告文字實際顯示效果，只用程式碼審閱＋型別／流程確認過邏輯正確。

---

## 2026-09-23 個股「量價背離」與「籌碼動能」徽章

**動機**：user 問「MFI 指數的盲點」，討論出 MFI／既有量價徽章（`_stock_trend_
badges`）雖然放在「個股籌碼」分頁裡，其實只是純價量指標、不代表真正的三大
法人／融資籌碼方向；而既有的趨勢／量能兩個徽章又刻意不互相參照，導致「量價
背離」（價漲量縮、價跌量增）這個最有用的訊號從沒被標出來。接著討論個股籌碼
資料（三大法人 120 日、融資融券 120 日）雖然都已經抓下來，卻只有原始折線圖
＋最新一天快照，沒有任何動能/連續性判斷（只有族群層級的 `_institutional_
sync_score` 有同步分數，個股層級沒有）。user 要求一起規劃並實作這兩項。

**改法**：
- **量價背離（Feature A）**：`_stock_trend_badges(technical)` 新增第 4 個
  條件式標籤，用函式內本來就算好的 `diff_pct`（收盤 vs MA20）與
  `volume_ratio`（今量 vs 均量20）交叉判斷——趨勢偏多（≥1%）且量能萎縮
  （≤0.8x）→「量價背離：轉弱」（negative）；趨勢偏空（≤-1%）且量能放大
  （≥1.2x）→「量價背離：留意止跌」（info，刻意不用 positive/negative，
  因為可能是止跌訊號也可能是逃命賣壓，方向不明確）；其餘情況不附加標籤，
  維持函式一貫「沒有明顯訊號就不下結論」的原則。沒有新增資料或網路呼叫，
  兩個既有呼叫點（`StockDetailDialog`、「個股查詢」`stock_preview`）都自動
  拿到這個新標籤。
- **籌碼動能（Feature B）**：新增 `_chip_momentum_badges(institutional_
  history, margin_history)`，三項指標：(1) 籌碼方向——沿用族群層級
  `_institutional_sync_score` 同一套「三家各自取正負號加總」演算法，套用在
  個股最新一天的外資／投信／自營商淨買賣超（股數），+3／-3 才算「同步」，
  其餘算「分歧」，跟既有定義一致；(2) 籌碼動能——從最新一天往回數三大法人
  合計淨額連續同號的天數，未達 3 天不顯示；(3) 融資動向——最新融資餘額 vs
  10 個交易日前的變化率，未達 ±1% 不顯示，tone 用 info（融資增加可能是
  追價也可能是加碼，方向不假設）。資料來自 `fetch_institutional_investors_
  history(lookback_days=60)`／`fetch_margin_short_sale_history(lookback_
  days=20)`，併入 `StockDetailDialog` 既有的 background fetch（跟
  `fetch_valuation`／`fetch_institutional_investors` 同一個 thread），沒有
  新增執行緒、沒有改變既有的「開視窗才查、不用等按鈕」的非同步時機。新增
  `chip_row`（`StockDetailDialog.status_label` 下方），沒有資料（沒設定
  FinMind token）時顯示空狀態文字，跟其餘籌碼 UI 的既有 degrade 方式一致。
- **重構**：`_populate_trend_badge_row(layout, technical, empty_text)` 改成
  `_populate_badge_row(layout, badges, empty_text)`——不再自己呼叫
  `_stock_trend_badges` 計算，改成接受呼叫端已經算好的 badges 列表，讓
  `_chip_momentum_badges` 的結果也能共用同一個 render helper，不用另外寫一份
  幾乎一樣的 widget 填充邏輯。兩個既有呼叫點（`tradingnote_gui.py:768` 附近
  的 `StockDetailDialog.__init__`、`_load_stock_trend_badges`）都已更新成
  `_populate_badge_row(row, _stock_trend_badges(technical), empty_text=...)`
  的呼叫形式。

**驗證**：這個環境系統 `python3` 是 3.9.6，沒有 PySide6，也不支援專案用到的
`X | None` 型別語法（`tradingnote_technical.py` 用了），改用
`/opt/homebrew/bin/python3.12`（已裝好 PySide6 0.14／pyqtgraph）執行。新增
`test_tradingnote_chip_badges.py`（13 項測試，涵蓋量價背離兩個方向＋無背離
＋空資料、籌碼方向同步買/賣/分歧、連買連賣天數達標/未達標、融資餘額變化
達標/未達標/資料不足），全部通過。跑 `python3.12 -m unittest discover -p
"test_*.py"`：新增測試全過，其餘既有測試套件跟改動前（`git stash` 到乾淨
`215f9a4`）比對，失敗項目完全一致（`test_tradingnote_flow_gui.
test_full_window_six_pages_and_revision_refresh`、`test_tradingnote_
journal_gui.test_responsive_density_and_larger_icons`），確認是這個環境本來
就有、跟本次改動無關的既有失敗（前者是資料斷言錯誤，後者疑似字型/DPI
環境差異造成的 flaky 測試，兩者都不在本次改動的檔案範圍內）。**未做**：
這個環境沒有設定 FinMind token（`data/settings.json` 不存在），`chip_row`
只驗證了空狀態文案跟純函式單元測試，沒有拿真實 FinMind 資料、也沒有實機
開 GUI 目視確認排版與徽章換行/間距是否符合預期。

---

## 2026-09-17（續4）反覆閃退根因追查與修復＋順便修掉的兩個小 bug

**動機**：user 問「有剛剛的閃退紀錄嗎」。查了 `%LOCALAPPDATA%\CrashDumps`，
找到 `python.exe.11036.dmp`（7 分鐘前產生），解析後是 `0xC0000409`
（fail-fast）、當機位置在 `ucrtbase.dll`（native 層級，非一般可 catch 的
Python 例外）。把資料夾裡另外 9 筆歷史 dump 也解析一遍，發現**同樣的簽章從
2026-09-01 就開始重複出現**（09-01、09-02、09-06、09-08、09-09×2、09-15×2、
今天兩次），是長期存在、反覆發生的問題，不是今天才有的。

**重現**：user 同意後，直接用 `.venv` 的 python 跑真正的 `tradingnote_gui.py`
（不經過 `啟動TradingNote.bat`），設定 `PYTHONFAULTHANDLER=1`＋
`PYTHONUNBUFFERED=1`，輸出導到 `data/crash_debug.log`（未進 git）。**第一次
就重現成功**，拿到完整 Python 堆疊：`Fatal Python error: Aborted`，背景
daemon thread（`run_background_task`）正在跑
`FlowAnalysisService.analyze()` 的 SQLite 查詢
（`tradingnote_history.load_analysis_history`），當下主執行緒正在
「Garbage-collecting」，位置是 `main()` 執行完、直譯器開始收尾的階段。

**第一版修法（不夠）**：加 `tradingnote_tasks.wait_for_background_tasks()`，
追蹤所有 `BackgroundTask` 開的執行緒，`app.aboutToQuit` 觸發時等它們收尾
（bounded join，預設 5 秒）。重新用同一套流程跑真正的 app 驗證，**又當機了
一次**——這次是 `backfill_twse_history`（TWSE 歷史回補，網路請求）還在跑，
超過 5 秒逾時，代表只 wait 不夠：網路任務可能撐過任何合理的逾時時間。
**加碼**：逾時後如果還有執行緒沒結束，直接 `os._exit(0)` 跳過 Python 的
GC／finalize，不要放行讓它跟還在跑的執行緒互撞——sqlite3 的 WAL／rollback
journal 設計成禁得起行程被砍掉，這個 app 的使用者資料也都是操作當下就同步
寫檔（不是留到關閉才寫），跳過收尾不影響已完成的操作。

**第三次驗證發現問題更大**：又重新跑一次，**這次當機發生在正常操作中**
（`_on_stock_capital_flow_double_clicked`，雙擊個股跳出 `StockDetailDialog`
那當下），不是關閉視窗。同一個「Garbage-collecting」訊號，代表只要背景
執行緒還在跑 C extension，CPython 週期性自動觸發的 GC 隨時都可能撞上，不
限關閉那一刻。**最終修法**：`main()` 最前面加 `gc.disable()`＋
`gc.freeze()`——這個 app 幾乎不會用到需要循環式 GC 才能回收的物件（正常
refcounting 就夠了），關掉自動 GC 換取穩定性是合理取捨；`gc.freeze()` 把
啟動時已存在的物件先凍結進 permanent generation。原本 `aboutToQuit` 的
`wait_for_background_tasks`／`os._exit` 修法保留，因為直譯器 finalize 自己
還是會強制跑一次 GC，`gc.disable()` 擋不掉那次。

**驗證**：`python -m py_compile` 全過；新增 `test_tradingnote_tasks.py`
（`patch.object` 掉 `os._exit`，驗證準時結束不會走 force-exit、逾時未結束
會走 force-exit，不會真的砍掉測試行程本身）；既有 `test_stock_charts`／
`test_tradingnote_flow`／`test_tradingnote_technical` 全過，共 24 項。用同一
套「真正的 app＋`PYTHONFAULTHANDLER=1`」流程**連續驗證 4 輪**（每次都是
獨立一次全新啟動＋實際操作，非離線腳本）：第 1 輪重現閃退（根因確認）、
第 2 輪重現閃退（第一版修法不足，發現逾時問題）、第 3 輪未閃退但發現正常
操作中也會撞上（找到 gc.disable() 這個更根本的修法）、第 4 輪完全乾淨
（`data/crash_debug.log` 0 行輸出，無任何錯誤/警告）。

**順便修的兩個獨立 bug**（在跑重現流程時，靠 stderr 輸出發現的）：
- **資金流向泡泡圖 hover 提示文字從沒真的顯示過**：目前裝的 pyqtgraph 版本用
  關鍵字引數呼叫 `tip(x=, y=, data=)`（`ScatterPlotItem.hoverEvent`），但
  `populate_flow_chart` 的 `tip=lambda _x, _y, data: ...` 參數名稱是
  `_x`/`_y` 不是 `x`/`y`，每次 hover 都會噴 `TypeError`（被 pyqtgraph 包成
  `RuntimeWarning`，不會讓程式崩潰，但提示文字永遠出不來）。改成
  `lambda x, y, data: ...`。
- **「雙資料比較」圖例項目會越切越多**：雙軸模式（兩個選取序列單位不同）
  那條線的圖例是手動塞進 `self.chart.plotItem.legend`，不是透過
  `self.chart.addItem()`，`StockChart.clear()` 看不到它，每切一次不同單位
  的資料就多留一筆殘留圖例。改成 `refresh()` 一開始先
  `self.chart.plotItem.legend.clear()`，兩條線都在下面重新加回來。新增
  `test_comparison_legend_does_not_accumulate_across_dual_axis_switches`
  鎖住這個行為。

**未做**：`gc.disable()` 是根據兩次實機重現證據（都停在「Garbage-collecting」）
歸納出的緩解措施，不是用原生除錯器（WinDbg 之類）逐行證實的根因，見
`STATUS.md`「已知缺口」；`_check_for_new_data` 背景輪詢跟 GC 觸發時機的精確
關係沒有進一步用工具量化（例如關掉輪詢單獨測試）；沒有做長時間（數小時）
穩定性測試，只驗證了 4 輪各自數分鐘的手動操作。

---

## 2026-09-17 增加圖表空間

- 部位與完整籌碼摘要使用 110px 高的獨立捲動區，長資料仍可完整閱讀，不再隨內容增長擠壓圖表。
- 共用圖表最低高度由 240 改為 320px，泡泡圖由 280 改為 420px；部位上下分隔預設 1:3、保留拖曳調整且避免整區收合，圖表分頁取得剩餘高度。
- 完整籌碼視窗偏好尺寸由 700×620 改為 1100×820，仍受可用螢幕大小限制。
- 驗證：`python -m unittest test_stock_charts` 8 項通過；offscreen 1000×650 容器從短摘要換成 150 行資料後，圖表維持 441px，摘要捲軸可瀏覽剩餘內容；`git diff --check` 通過。
- **未做**：未以實際桌面滑鼠操作／高 DPI 螢幕目視驗證。

## 2026-09-17 圖表架構統整第一~三階段：效能基準、共用小工具、延遲建立

**動機**：這個 session 前面幾輪對 `tradingnote_gui.py` 陸續做了背景執行緒／
debounce／泡泡圖配色等小幅效能補丁後，user 提出一份 7 階段圖表架構統整計畫，
目標是解決 GUI 圖表相關程式碼重複與「介面卡頓」的根本原因，而不是繼續逐一貼
OK 繃。雙方同意先做到第三階段（延遲建立／延遲繪製）就停下來重新量測，第四
階段以後（統一資料模型、搬移全部繪圖函式、納入泡泡圖/期貨圖表）先不做。完整
計畫存在 `C:\Users\Evan\.claude\plans\read-tradingnote-handoff-md-virtual-hopcroft.md`。

**第一階段（效能基準）**：新增 `bench_chart_loading.py`（`QT_QPA_PLATFORM=offscreen`
＋合成資料，不打任何 API），量到「個股完整籌碼」（`StockDetailDialog`）／
「部位紀錄」詳細資訊當時都是一次建立＋populate 全部 8 張明細圖＋技術分析＋
雙資料比較（10 個 `StockChart` 實例），其中 `TradingNoteWindow.
_build_position_detail_section` 完全沒有延遲，一開部位紀錄頁就建立，不管
使用者有沒有選取任何一筆部位；且光是 10 個空白 `StockChart()` 的建構就佔總
成本 7 成左右，填圖只佔約 3 成。

**第二階段（共用小工具）**：`ui/stock_charts.py` 新增 `apply_chart_theme()`／
`set_date_ticks()`，取代 `tradingnote_gui.py` 裡多處逐字重複的主題設定／日期
軸 tick 計算（純替換，輸出跟原本逐字相同）。新增 8 個
`_xxx_chart_series(data)`（比照既有 `_technical_comparison_sources()` 寫法），
直接從原始資料算「雙資料比較」可用的序列，不依賴對應的 `StockChart` 是否已
建立——這是階段三讓「雙資料比較」分頁能獨立於其他 8 個分頁的前提。

**第三階段（延遲建立＋延遲繪製）**：`ui/stock_charts.py` 新增通用
`LazyTabBuilder`（包裝 `QTabWidget`：分頁標籤一次建好，內容延遲到第一次切到
才建立；`reset()`＋`activate_current()` 讓換資料源時只重新 populate 目前
作用中的分頁，不強迫重建全部）。`tradingnote_gui.py` 新增 `DetailChartPanel`
（8 明細圖＋技術分析＋雙資料比較共 10 分頁，`StockDetailDialog` 與部位紀錄
詳細區塊共用），取代原本的 `_render_detail_block`（拆成純文字的
`_render_detail_summary` ＋ `DetailChartPanel.set_data()`）。

**效能結果**：完整籌碼／部位詳細單次「開啟並顯示資料」總成本從 335.03ms
降到 29.93ms（約 1/11）——`PositionRecordPage` 受益最大，原本不管有沒有選
部位都要付出約 335ms 建立全部 10 張圖，現在只有真的被選取、且使用者切到的
分頁才建立；如果使用者依序切過全部 10 個分頁，總成本 370.31ms，跟改前量級
相近（符合預期，只是把成本從「開啟當下」延到「使用者實際切過去的當下」，
沒有魔法省掉工作量）。數字詳見 `STATUS.md`「圖表架構統整」一節。

**驗證**：`python -m py_compile tradingnote_gui.py ui/stock_charts.py
bench_chart_loading.py` 全過；`test_stock_charts.py` 新增
`test_chart_series_helpers_match_populated_chart_series`（驗證 8 個
`_xxx_chart_series` 函式跟「先 populate 真正的 StockChart 再讀 `.series()`」
逐一比對完全一致）、`LazyTabBuilderTests`（只有作用中分頁建立、切分頁不重建、
`reset()` 後才會在下次切到時重新 populate）、`DetailChartPanelTests`（只有
作用中分頁建立 widget、`reset()` 後已建立的 widget 只重新 populate 不重建
同一個物件、「雙資料比較」在其他 8 個分頁都沒被造訪過的情況下依然正確、
`clear()` 讓目前分頁顯示空狀態）；另外用一支一次性 smoke script（monkeypatch
掉 FinMind 網路呼叫與快取檔案 I/O，未保留在 repo）以合成資料端到端跑過
`StockDetailDialog`（按鈕點擊→建立面板→背景資料回來→切分頁→雙資料比較），
確認真正接線沒問題。既有 `test_stock_charts`／`test_tradingnote_flow`／
`test_tradingnote_technical` 全過，無回歸。

**順便發現但確認無關的既有問題**：`python -m unittest discover` 跑全部測試檔時
`test_tradingnote_journal_gui.test_responsive_density_and_larger_icons` 會失敗
（92 != 132），單獨執行該檔案則通過——確認是共用 `QApplication` 單例＋跨測試
檔案 `setFont`/`setStyleSheet` 汙染（`test_stock_charts.py` 的 `setUpClass` 先
跑到會影響後面測試的字型量測）造成的既有測試隔離問題，跟這次改動無關（改動
前用 `git stash` 驗證過同樣會在 discover 模式下失敗）。`test_tradingnote_flow_gui.
test_full_window_six_pages_and_revision_refresh` 也是既有的日期相依 flaky 測試
（依 `date.today()` 判斷可用交易日數量），改動前後皆失敗，同樣跟這次改動無關；
`TradingNoteWindow.__init__`（含這次改過的 `_build_position_detail_section`）
在這個測試裡有成功完整建構，沒有拋例外，只是後面的資料斷言因為日期而失敗。

**未做**：沒有在這個環境用滑鼠實際操作驗證主觀「順不順」；`PositionRecordPage`
在同一次視窗開啟期間反覆切換部位的長時間穩定性（記憶體／殘留物件）沒有驗證；
第四階段以後（統一資料模型、搬移繪圖函式、納入泡泡圖/期貨圖表）維持原樣。

---

## 2026-09-16（續3）修正上市（TWSE）股票完全沒有本益比資料的 bug

**動機**：user 回報點擊泡泡圖「數位雲端」分類，伊雲谷（6689）等成分股沒有本益比資料，要求檢查資料庫架構。

**根因**（追查到具體到一行程式碼，不是憑空臆測）：`get_group_top_stocks_range()`（[tradingnote_history.py:1176-1179](tradingnote_history.py:1176)，被點擊泡泡彈出的 `IndustryTopStocksDialog` 使用）只查 `valuation_observations` 表，不查舊的 `valuation_history` 表。實際查本地 `data/history.db` 發現 `valuation_observations` 裡**完全沒有任何一檔上市（TWSE）股票**，只有 887 檔上櫃（TPEX）股票；`valuation_history`（舊表）裡雖然有 1084 檔上市股票的資料，但**全部 `retrieved_at IS NULL`**——這些是更早期、現在的程式碼已經不會再寫入的舊資料，日期停在 2026-09-15，之後不會再更新。追查發現 `compute_valuation_flow()`（[tradingnote_history.py:1067-1072](tradingnote_history.py:1067)，泡泡圖「估值」模式）同樣只查 `valuation_observations`——也就是說這個 bug 不只影響點泡泡看成分股的本益比欄，**整個「估值」泡泡圖模式先前對全部上市股票（族群）都是啞的，只能顯示上櫃股票**，影響範圍比一開始看到的「伊雲谷沒有本益比」更大。

往回追：唯一寫入路徑 `_record_valuation_snapshot_best_effort()`（[tradingnote_gui.py:412-426](tradingnote_gui.py:412)）呼叫 `record_valuation_snapshot(HISTORY_DB_PATH, fetch_twse_valuation_all(), "TWSE")`，**沒有傳 `as_of_date`**；而 `record_valuation_snapshot()`（[tradingnote_history.py:369-375](tradingnote_history.py:369)）的邏輯是 `if v.get("date") or as_of_date` 才收這筆資料——`fetch_twse_valuation_all()`（[tradingnote_core.py:266-282](tradingnote_core.py:266)）原本只讀 `Code`/`PEratio`/`PBratio`/`DividendYield`，**沒有讀 `Date` 欄位**，所以每一筆上市股票的 `v.get("date")` 恆為 `None`，篩選條件恆假，**這條路徑從 2026-09-15 的 `7a6b19a`（`fix: unify flow analysis periods...`）commit 以來，上市股票的估值資料就從來沒有寫進資料庫過**。

那個 commit 的訊息記錄了一句「TWSE's valuation reader still doesn't expose a source date... This is a known limitation, not fixed here」——**這個前提是錯的**：實際直接打一次 `https://openapi.twse.com.tw/v1/exchangeReport/BWIBBU_ALL` 端點，回傳的每一筆資料本來就有 `"Date": "1150915"`（ROC 格式，等同 2026-09-15），跟 `fetch_tpex_valuation_all()` 已經在用的 `"Date"` 欄位是同一種格式、同一個 `_roc_to_iso()` 轉換方式——只是先前寫 `fetch_twse_valuation_all()` 的人沒有去讀這個欄位，不是端點真的沒提供。

**改法**：`fetch_twse_valuation_all()`（tradingnote_core.py）比照 `fetch_tpex_valuation_all()` 加一行 `"date": _roc_to_iso(rec.get("Date", ""))`。不需要改 `record_valuation_snapshot()`／呼叫端的 `as_of_date`，既有的過濾邏輯本來就是為了「等有真正來源日期才收」設計的，現在給它真正的來源日期即可，不是用今天日期去猜。

**驗證**：
- `py_compile tradingnote_core.py` 過關；`python -m unittest test_tradingnote_flow test_tradingnote_technical test_stock_charts`（15 個測試）全過。
- 對真實 TWSE 端點即時測試：`fetch_twse_valuation_all()` 回傳 1080 檔，全部 1080 檔都有 `date` 欄位（例：`6689` → `{'date': '2026-09-15', 'per': 31.64, ...}`）。
- 在暫存複本資料庫上跑 `record_valuation_snapshot()`：`valuation_observations` 的上市股票數從 0 → 1080；6689 正確寫入 `(date='2026-09-15', per=31.64, retrieved_at=...)`。
- 端到端呼叫 `get_industry_top_stocks_range(db, snapshot, '數位雲端', days=5, top_n=30)`：6689 正確回傳 `per: 31.64`（原本是 `None`）；「數位雲端」30 檔成分股中 25 檔有本益比（其餘 5 檔虧損公司本來就算不出本益比，是正常的空值，不是 bug）。
- **已對使用者本機真實 `data/history.db` 執行同一次修正過的 `_record_valuation_snapshot_best_effort()`**（不是只在暫存複本測試）：上市股票數從 0 → 1080，立即生效，不用等下次「重新整理」或重開程式；之後每次自然的背景快照（`_record_valuation_snapshot_best_effort` 既有呼叫點，見 [tradingnote_gui.py:505,533](tradingnote_gui.py:505)）都會繼續正常累積。

**未做**：沒有處理 `valuation_history`（舊表）裡那 23,803 筆 `retrieved_at IS NULL` 的舊資料——確認過現有分析程式碼（`get_group_top_stocks_range`／`compute_valuation_flow`）只讀 `valuation_observations`，不會讀到 `valuation_history`，這批舊資料純粹是歷史殘留，不影響修好後的行為，這次沒有刻意清除（維持現狀比較保守，之後如果確定不再需要可以另外清）。也沒有在真正跑起來的桌面 App 裡用滑鼠實際點開「數位雲端」泡泡確認畫面文字——用的是直接呼叫 `get_industry_top_stocks_range` 驗證回傳資料，邏輯跟畫面呼叫的是同一個函式，風險低。

---

## 2026-09-16（續2）資金流向泡泡圖：分類配色、卡頓修正、新增「主力同步買超」模式

**動機**：user 對泡泡圖提出四點——(1) 介面順暢是第一守則、(2) 泡泡圖分類不清楚、顏色區分要明顯、清單要明顯、(3) 泡泡圖本身容易卡頓、(4) 新增「主力同步買超」泡泡圖模式。派三個 Explore agent 平行調查確認：泡泡顏色原本只有 3 種（紅=偏流入/綠=偏流出/灰=中性，依當日漲跌%），跟產業分類完全無關，圖例也只解釋這 3 色，只有前 5 大泡泡有文字標籤；卡頓根因是全域 `antialias=True` 套用到泡泡 `ScatterPlotItem` 疊加 `hoverable=True` 造成滑鼠移動時逐點重繪抗鋸齒圓形；三大法人資料（`InstitutionalGroupFlow`，逐族群 `foreign_value`/`trust_value`/`dealer_value`）已經透過 `FlowAnalysisService.analyze()` 無條件算好放在 `dashboard.institutional_flow`，足以支撐新模式，不需要新的抓取邏輯。配色方案（泡泡填色＝分類、外框＝方向）先用 `AskUserQuestion` 跟使用者確認過再動工。

**改法**（分三步驟，每步都個別驗證）：
1. **卡頓**：`populate_flow_chart` 建立泡泡 `ScatterPlotItem` 時加 `antialias=False`（只針對這一個 widget，不動全域 `pg.setConfigOptions`，風險跟先前刻意不動全域設定的顧慮不同）。
2. **分類配色**：新增 `_category_color(name)`（`hashlib.md5` 雜湊取色相 0-359°，固定飽和度/明度，同一分類名稱永遠同一顏色、不依賴當次畫面上還有哪些其他分類，因此泡泡圖跟清單用同一個名稱查到的顏色保證一致，支援任意分類數量）。泡泡 `brush`（填色）改用 `_category_color(f.industry)`，原本的 3 色邏輯改放到 `pen`（外框，加粗到 width=2.5，不再用 `.darker(125)` 淡化）。圖例／hint 文字同步更新說明新的填色/外框語意；「資金動向清單」（`refresh_flow_list`）不新增欄位，改用 `item.setIcon(1, _color_swatch_icon(...))` 在「分類」欄加色塊，跟泡泡圖共用同一個 `_category_color()`。
3. **新增「主力同步買超」模式**：`tradingnote_flow.py` `FlowAnalysisService.analyze()` 驗證清單加入 `"institutional_sync"`；把 `if bubble_mode == "momentum": return cached` 改成 `if bubble_mode != "valuation": return cached`（`institutional_flow` 本來就無條件算好，新模式不需要 `valuation_flow`，這個條件自然涵蓋）。`populate_flow_chart` 新增 `elif mode == "institutional_sync":` 分支：X＝三大法人方向一致性分數 `sign(foreign_value)+sign(trust_value)+sign(dealer_value)`（-3～+3，新增 `_institutional_sync_score()` helper）、Y＝三大法人合計買賣超金額（億元）、泡泡大小沿用其他模式的「資金比重%」語意。外框顏色改依一致性分數（≥2 主力同步買超／≤-2 主力同步賣超／其餘方向不一致），不沿用當日漲跌；`_flow_quadrant_specs()` 新增這個模式的四象限名稱與底色；圖例徽章文字依模式切換（`_on_flow_bubble_mode_changed` 呼叫 `SignalBadge.set_text_and_tone()`）；tooltip 改顯示外資/投信/自營商個別金額＋合計＋涵蓋檔數＋資料日期，並註明「僅反映最新一筆三大法人資料，不受流向區間影響」（這份資料沒有歷史 DB 表，`get_cached_institutional_snapshot` 只有 30 分鐘 TTL 的最新一筆快照）。

**驗證**：
- 每步驟 `py_compile tradingnote_gui.py tradingnote_flow.py` 過關；`python -m unittest test_tradingnote_flow test_tradingnote_technical test_stock_charts`（15 個測試）全過，確認 `analyze()` 的早退條件改寫沒有回歸既有 momentum/valuation 行為。
- 用真實本地資料驗證（`QT_QPA_PLATFORM=offscreen` + 真實 `QEventLoop.exec()`，從本地 `price_cache.json` 直接讀快取建構真實 snapshot，不需要網路）：
  - `_category_color`：同名稱兩次呼叫顏色一致；官方產業 35 個分類中 34 個顏色可區分（1 組撞色，屬於雜湊配色的已知取捨，已記在 STATUS.md「已知缺口」）。
  - 動能模式：35 顆泡泡，填色跟清單色塊一致、外框正確對應漲跌方向（例：半導體業 外框 `#ef4444` COLOR_GAIN、電腦及週邊設備業 外框 `#22c55e` COLOR_LOSS）；`flow_list` 35/35 列都有色塊 icon。
  - 主力同步買超模式：切換後 35 顆泡泡正確 populate，X/Y／象限／tooltip 內容跟 `InstitutionalGroupFlow` 實際數值吻合（例：半導體業三大法人同步方向 +3、合計買超 88.31 億，外框正確顯示 COLOR_GAIN；電子零組件業一致性分數 -1，落在「賣超」象限但外框正確顯示 MUTED 灰色，因為只是 2 比 1 而非三家全部同向，象限用粗略的正負號分界、外框用較嚴格的 ≥2/≤-2 門檻，兩者故意不同精細度，tooltip 有完整數字不會誤導）；圖例徽章文字正確切換成「主力同步買超/主力同步賣超/方向不一致」。
  - 截圖（`window.flow_chart.grab()`／`window.flow_list.grab()`）三張畫面（動能模式泡泡圖、主力同步買超泡泡圖、清單色塊）已傳給使用者目視確認。

**未做**：沒有在真正跑起來的桌面 App 裡用滑鼠實際操作驗證主觀「順不順、看不看得清楚」——這次驗證用離線腳本斷言＋截圖，使用者收到截圖後如果覺得配色/易讀性不理想，可以再迭代調整 `_category_color()` 的飽和度/明度參數或撞色處理方式。「主力同步買超」模式沒有歷史回補，僅最新一筆快照，已在畫面文字跟 STATUS.md 明確標註這個限制。

---

## 2026-09-16（續）「雙資料比較」加入全部 24 類技術分析指標

**動機**：`ui/stock_charts.py`（先前工作，未 commit）已經有 `ComparisonWidget`——「個股」詳細資訊彈窗新增的「雙資料比較」分頁，可選兩項既有資料（股價／三大法人累計／法人分別累計／融資融券／VPT／MFI／借券餘額／借券成交）畫在同一張圖比較。但「技術分析」分頁另外算的 24 類本地指標（KD／MACD／均線／RSI／布林通道／乖離率…，見 `tradingnote_technical.build_chart_catalog`）完全沒被納入可比較的來源——user 要求把這些也加進去。

**改法**：
1. `ui/stock_charts.py` `ComparisonWidget.set_sources(sources)`：原本假設每個來源都是「已經畫好資料的 `StockChart`」、用 `.series()` 讀出目前畫的曲線。改成 duck-typing：有 `.series()` 就照舊呼叫，沒有的話直接把該項目當成已經算好的 `[(name, unit, values), ...]` 序列清單用——因為技術分析的 24 種指標畫面上同一時間只會顯示使用者選的其中一種（`TechnicalAnalysisWidget.chart` 是單一 `StockChart`），沒辦法像其他 8 種資料一樣「從畫出來的曲線讀」，只能直接從 `calculate_indicators()` 的計算結果取。
2. `tradingnote_gui.py` 新增 `_technical_comparison_sources(technical_data)`：把 `technical_data["charts"]`（24 個指標類別）逐一轉成 `(組名, 序列清單)`。**每個指標類別各自成一組**（組名帶類別標題，例如「技術分析－KD（9／3／3）」），不是全部塞進同一組「技術分析」——不同類別常常剛好用同樣的序列名稱（例如「均線」跟「布林通道」都有「收盤」、「乖離率」跟「量比」都可能撞名的風險），全部塞同一組會在 `set_sources` 內部的 `{組／名稱: ...}` dict 建構時互相蓋掉，分開組別才能讓全部 24 種、加總 46 條序列都選得到，一個都不漏。
3. `_render_detail_block`：原本 `technical_widget.set_data(calculate_indicators(...))` 算完就丟掉那份結果，只拿去畫技術分析分頁；改成先存到區域變數 `technical_data` 再分別用於 `technical_widget.set_data(...)` 跟 `comparison.set_sources([..., *_technical_comparison_sources(technical_data)])`，不重複計算。

**驗證**：
- `py_compile` 兩檔（`tradingnote_gui.py`／`ui/stock_charts.py`）過關。
- `python -m unittest test_tradingnote_flow test_tradingnote_technical test_stock_charts`：15 個測試全過，包含 `test_stock_charts.py` 既有兩個測試（純圖表來源、不含技術指標）確認沒有因為 `set_sources` 改寫而回歸。
- 用真實本地資料（`load_local_technical(HISTORY_DB_PATH, "2323")`）呼叫 `_technical_comparison_sources`：正確產出 24 組來源；接上 `ComparisonWidget.set_sources` 後下拉選單共 47 個選項（8 種既有資料裡股價的「收盤價」1 條＋技術指標 24 類共 46 條序列，數字跟 `build_chart_catalog` 逐類別序列數手算加總一致，沒有因為同名互相蓋掉而漏選項）；選「股價／收盤價」vs「技術分析－RSI（Wilder）／RSI14」畫出來雙軸正確切換（RSI 是 0-100 的「數值」，跟股價的「價格」單位不同，右軸正確顯示）。
- 端到端模擬 `_render_detail_block` 完整呼叫路徑（比照 `StockDetailDialog`／部位詳細資訊實際呼叫方式，傳入真實技術指標資料而非假資料）：`comparison.catalog` 正確產出 47 筆、其中包含 RSI 相關選項，跟前一步的獨立測試結果一致。

**未做**：沒有在真正跑起來的桌面 App 裡手動點開「雙資料比較」分頁、用滑鼠實際選兩個技術指標比較後截圖確認畫面——這次驗證都是離線腳本直接呼叫 `ComparisonWidget`／`_render_detail_block`，不是走 GUI 點擊路徑。`ui/stock_charts.py`／`test_stock_charts.py` 本身（`StockChart`／`ComparisonWidget`／`chart_page` 這個模組抽出＋雙資料比較分頁的完整功能，不是這次新增的 24 類指標整合）從先前工作沿用，其餘部分沒有重新一併驗證。

---

## 2026-09-16 修正介面卡頓：高頻互動路徑改走背景執行緒

**動機**：user 回報 GUI「非常卡頓」，要求檢查架構文件跟實際執行之間的矛盾點。派 Explore agent 檢查後確認：`ARCHITECTURE.md:107` 明文規定「GUI 一律用 `run_background_task()`」，但好幾處會被高頻觸發的重運算（個股選取即時查技術指標、資金流向全市場約1700檔聚合）完全繞過這條路徑，直接同步跑在 Qt 主執行緒——選取股票、打字篩選、甚至每秒一次的 `_flow_revision_timer` 都可能讓主執行緒卡住。

**改法**（分四階段，逐階段驗證）：
1. `_filter_stocks_tree`（搜尋框逐鍵觸發、對約1700個 `QTreeWidgetItem` 做 `setHidden`）：加 150ms debounce（`QTimer.singleShot`），迴圈包 `setUpdatesEnabled(False)` 批次更新；`refresh_stocks_tab`（建樹）同樣包 `setUpdatesEnabled`。
2. `_on_stock_selected`：原本同步呼叫 `load_local_technical`（SQLite 查詢＋全歷史技術指標運算），改成 120ms debounce＋`run_background_task` 背景執行緒，並用 `tradingnote_cache.TTLCache`（5分鐘）依 ticker 快取。背景完成時比對 `_stock_trend_expected_ticker` 是否仍是目前選取的股票，避免使用者已切換到別檔時舊結果覆蓋畫面。
3. `refresh_flow_tab`：`self.flow_service.analyze()`（全市場約1700檔聚合）改走 `run_background_task`。因為 `FlowAnalysisService` 內部快取字典不是 thread-safe，改成「同一時間只讓一份分析在跑，跑的期間若又有新請求就只記下最新一份、等目前這份跑完再接著跑」（`_flow_refresh_in_flight`／`_flow_refresh_pending_request`），不讓多個背景執行緒同時呼叫 `analyze()`。`_refresh_flow_on_revision` 每秒輪詢維持不變，但觸發的 `refresh_flow_tab()` 已經不會卡住主執行緒。
4. `_on_futures_row_selected`：`get_large_traders_history_series`（SQLite 查詢）改成 100ms debounce＋背景執行緒，仿照 `_on_position_row_selected` 既有的背景化模式。

**過程中發現的真實 bug（不是這次才引入，是 `tradingnote_tasks.run_background_task` API 的既有陷阱）**：實作階段2時，用 `QT_QPA_PLATFORM=offscreen` + 真實 `QEventLoop.exec()` 寫獨立驗證腳本，發現我自己新增的三個呼叫點全部沒有把 `run_background_task()` 的回傳值存起來（`run_background_task(self, work, on_done, on_error)`，沒有 `xxx = `）——結果就是背景執行緒明明跑完了，`on_done` 卻永遠不會被呼叫，且完全不拋例外、不留任何錯誤訊息，純靜默失敗。回頭檢查發現：現有全部 5 處既有呼叫點（`tradingnote_gui.py` 內 `self._xxx_timer = run_background_task(...)` 或 `run_task_in_thread(...)`）無一例外都有存回傳值，是一個必須遵守但沒被明文寫進 `ARCHITECTURE.md` 的隱性慣例。已補上 `self._stock_trend_task`／`self._flow_refresh_task`／`self._futures_trend_task` 三個屬性存住回傳值，並在 `ARCHITECTURE.md`「跨模組共用慣例」補一筆說明這個陷阱。

**驗證**：
- `python -m py_compile tradingnote_gui.py` 每階段都過關。
- `python -m unittest test_tradingnote_flow test_tradingnote_technical`：13 個測試全過（這次只改 `tradingnote_gui.py`，核心模組邏輯不受影響，用來確認沒有意外波及）。
- 用 `.venv` python、`QT_QPA_PLATFORM=offscreen`，實際 `import tradingnote_gui` 並建構 `TradingNoteWindow`，寫獨立驗證腳本（真實 `QEventLoop.exec()`，不是手動 `processEvents()` 忙輪詢——後者在這個 Qt 版本下對「重複觸發」的 `QTimer` 表現不穩定，會誤判成「卡住」，改用真正的事件迴圈才量得準）：
  - `setCurrentItem`（觸發 `_on_stock_selected`）本身在 0.0000s 內回傳（原本同步查詢會卡在這一行）；trend badges 於 0.234s 後透過背景執行緒正確填入 4 個徽章 widget。
  - 連續快速切換 5 檔股票（模擬方向鍵快速瀏覽），debounce 正確只在最後一檔穩定後才觸發一次背景查詢。
  - `refresh_flow_tab()` 呼叫本身 0.0000s 回傳；背景分析於 2.562s 後完成並正確套用到畫面（`flow_list`／`stock_capital_flow_list`／`volume_outliers_list`／泡泡圖）。
  - 連續呼叫 5 次 `refresh_flow_tab()`（模擬使用者快速切換日期／分類），驗證只有最新一份請求真正被執行、`_flow_refresh_pending_request` 最後正確清空成 `None`，沒有多個背景執行緒同時呼叫 `analyze()`。
  - 「期貨」頁選列同樣驗證 debounce＋背景執行緒觸發正確。

**未做**：沒有在真正跑起來的桌面 App（有實體視窗、真人滑鼠鍵盤）裡手動操作驗證主觀「有沒有感覺變不卡」——這次驗證都是離線腳本＋計時斷言，量到的是「主執行緒呼叫本身是否近乎瞬間回傳」跟「背景結果最終有沒有正確套用」，不是真人操作的主觀流暢度；且測試用的 `snapshot={}`（沒有真實報價），`flow_service.analyze()` 在真實約1700檔非空 snapshot 下的實際背景運算時間可能比測試量到的 2.5 秒更長，但無論多長都不會再卡住主執行緒，這是這次修正的核心目標。全域 `pg.setConfigOptions(antialias=True, ...)` 沒開 `useOpenGL` 這點（會放大每次圖表重繪的成本）這次刻意沒動，風險較高（深色主題才剛調好，改動全域繪圖設定有連帶視覺風險），留待後續視情況評估。

---

## 2026-09-15（續10）融資／借券歷史趨勢圖（借券賣出餘額、借券成交量）

**動機**：user 要求「融資、借券、券賣要有歷史紀錄顯示」。先評估現況：融資餘額／融券餘額其實已經有 120 天歷史＋趨勢圖（`fetch_margin_short_sale_history`），真正缺的是借券賣出餘額（SBL，證券商辦理有價證券借貸的餘額）跟借券成交（借券市場實際成交量／費率）——這兩個原本只顯示最新一天文字，沒有歷史圖。

**改法**：
1. `tradingnote_finmind.fetch_short_sale_balance()`／`fetch_securities_lending_summary()`：兩者原本就用 `_fetch_dataset(..., lookback_days=10)` 抓多天資料，只是最後只取最新一天、把其餘天數丟掉——**不用新增任何 API 呼叫**，只要把丟掉的資料留下來即可。改法：`lookback_days` 預設從 10 拉長到 120（比照 `fetch_margin_short_sale_history`），回傳值新增 `"dates"`/`"series"` 兩個 key，原本 `"date"`/`"balance"`/`"change"`（或 `"volume"`/`"avg_fee_rate"`）維持不變、只是不再拿掉——現有讀取「最新一天」文字摘要的呼叫端完全不用改。動手前先實測 FinMind 免費額度在 120 天窗口內兩個資料集分別給了 85／84 個交易日，確認資料深度足夠畫趨勢圖，不是憑空假設。
2. `tradingnote_gui.py`：新增 `_populate_short_sale_balance_chart()`／`_populate_lending_volume_chart()`，跟既有的 `_populate_margin_chart`／`_populate_vpt_chart`／`_populate_mfi_chart` 同一種寫法（各自一個小函式，不是抽一個通用 helper——這批函式本來就是已知的重複模式，這次維持現狀一致，不在無關的功能改動裡順便重構）。兩者分開兩個獨立分頁，不是合併成一張雙軸圖：借券賣出餘額（股）是累積餘額，借券成交量（張）是當日流量，量級跟性質都不同，合併成一張圖容易誤導。
3. `_render_detail_block()`（「個股」頁 `StockDetailDialog` 的「顯示完整籌碼面資訊」跟「部位紀錄」頁的個股明細共用同一份畫面邏輯）簽名新增 `sbl_chart`／`lending_chart` 兩個參數，這兩個地方原本就各自有一份重複的「建立六個 `pg.PlotWidget`、加進 `QTabWidget`」樣板碼（已知架構債務），這次一併各加兩個新分頁「借券賣出餘額」「借券成交」——沒有讓債務變嚴重，但也沒有趁機解決它，維持現有慣例，這次只加內容不重構結構。連帶找到並更新 6 處 `_render_detail_block(...)` 呼叫、`StockDetailDialog`／`TradingNoteWindow` 兩邊各自的 3 處 `.clear()` 清空區塊，全部同步加上新的兩個圖表 widget。

**驗證**：`.venv` python `import tradingnote_gui` 成功、`py_compile` 過關。用真實 `fetch_position_detail("2330", "")`（無 token，公開額度）拿到的真實資料直接呼叫 `_render_detail_block()`（不透過背景執行緒，跳過 UI 事件迴圈的等待），截圖確認「借券賣出餘額」分頁顯示 85 個交易日的真實趨勢線、數值走勢跟同一份文字摘要顯示的最新一筆（16,618,514 股）吻合；「借券成交」分頁顯示 84 個交易日的成交量趨勢，可以看到 6 月中旬有一次明顯放量的高峰。另外用全部欄位皆為 `None` 的假資料呼叫 `_render_detail_block()`、以及直接對兩個新的 `_populate_*_chart` 函式傳 `None`，確認資料不足或查詢失敗時不會拋例外、圖表正常留空——這對這個實際依賴 FinMind 免費額度（可能超額度、可能沒 token）的功能特別重要。**未做**：沒有在跑起來的完整 App 裡實際點「顯示完整籌碼面資訊」按鈕觸發背景執行緒＋UI 這條路徑（滑鼠座標/截圖已知 DPI 落差，見更早條目）——但背景執行緒／按鈕連線邏輯這次完全沒有改動，只有新增兩個參數傳遞跟兩個新函式，且已經用真實資料驗證過 `_render_detail_block` 本身，風險低。**額外發現**：這輪工作途中發現 working tree 裡有非本次改動產生的異動（`tradingnote_flow.py`／`tradingnote_history.py`／`tradingnote_institutional.py` 被修改，新增 `ANALYSIS_CONSISTENCY.md` 等檔案）——研判是 Codex 同時間在同一份共用資料夾工作，內容/進度不明，這次的 commit 刻意不包含這些檔案，見 `STATUS.md`「目前實際尚未 commit 的異動」。

---

## 2026-09-15（續9）趨勢徽章推廣到「個股查詢」分頁的 `stock_preview` 摘要面板

**動機**：續8 把「趨勢／動能／量能」徽章加到 `StockDetailDialog`，但續8 的 CHANGELOG 條目也記錄「個股查詢」分頁右側的 `stock_preview` 摘要面板這次沒有一起加。user 這輪直接要求推廣過去。

**改法**：
1. 把續8 寫在 `StockDetailDialog.__init__` 裡的「建立徽章列＋沒資料時顯示 muted 提示」邏輯抽成共用函式 `_populate_trend_badge_row(layout, technical, empty_text=...)`，`StockDetailDialog` 自己也跟著改成呼叫這個共用函式（原本是內嵌一段重複邏輯）——避免這次推廣變成再複製貼上一份一樣的 if/else。
2. 新增 `_clear_layout(layout)`：`stock_preview` 面板會隨使用者在清單上切換選取而重複更新，不像 `StockDetailDialog` 只在開啟時建立一次，所以需要「清空重繪」而不是「只建立一次」。
3. `_build_stocks_tab`：`stock_preview` 面板新增 `self.stock_preview_trend_row`（QHBoxLayout），放在股價 StatCard 跟 meta 文字之間。`_on_stock_selected`：清單上什麼都沒選取時呼叫 `_clear_layout` 清空（不顯示「資料不足」，因為根本還沒選股票，語意不同）；選到股票時呼叫 `_populate_trend_badge_row(self.stock_preview_trend_row, load_local_technical(HISTORY_DB_PATH, ticker))`，跟股價/meta 一起同步更新。

**驗證**：`.venv` python `import tradingnote_gui` 成功、`py_compile` 過關。用獨立測試腳本原樣複製 `stock_preview` 面板的容器建構程式碼，模擬三種切換情境截圖比對：
- 未選取 → 選 2330：徽章正確顯示「趨勢：偏空／動能：中性／量能：萎縮」。
- 選 2330 → 未選取：**第一次測試時發現真的 bug**——`_clear_layout` 原本只呼叫 `widget.deleteLater()`，但 `layout.takeAt()` 只是讓 layout 不再排版這個 widget，widget 本身仍是同一個 parent 的子物件，`deleteLater()` 排的是之後才執行的真正刪除，所以舊徽章會先「脫離 layout 版面控制、但還留在畫面上原地」，跟新的 meta 文字疊在一起變成一團亂碼。修法：`setParent(None)` 立刻把 widget 從父子關係拔掉（畫面立刻消失），`deleteLater()` 才負責之後真正釋放物件，兩者都要做。修完後重新截圖確認清空狀態乾淨、沒有殘影。
- 2330 → 另一個不存在的假 ticker 9999：確認會正確清掉 2330 的徽章、顯示「歷史資料不足...」，不是疊加或殘留舊徽章。

這個 bug 也回頭檢查過 `StockDetailDialog` 那邊沒有同樣風險——它的徽章列只在 `__init__` 建立一次、不會重複重繪，沒有「清空舊 widget」這個步驟，所以沒有受影響，不需要額外修正。**未做**：沒有在跑起來的完整 App 裡用滑鼠實際點選清單項目觸發（已知 DPI 落差，見更早條目），但獨立測試已經是原樣複製容器建構程式碼＋呼叫真實的 `_on_stock_selected` 會呼叫的同一批函式（`_populate_trend_badge_row`／`_clear_layout`／`load_local_technical`），不是另外寫一套簡化邏輯測試。

---

## 2026-09-15（續8）`SignalBadge` 推廣到「個股概覽」（`StockDetailDialog`）

**動機**：續6/續7 都把「`SignalBadge` 推廣到個股概覽」列為候選但沒做，理由是當時程式裡沒有任何「趨勢判斷」邏輯可以驅動徽章內容。這輪 user 直接要求做這件事，所以先補上最小可行的 rule-based 判斷，再接上徽章。

**改法**：
1. `tradingnote_gui._stock_trend_badges(technical)`：純函式，輸入是 `tradingnote_technical.calculate_indicators()`（透過 `load_local_technical` 取得）既有的輸出，**沒有新增任何指標計算**，只是解讀已經算好的數字：
   - 趨勢：最新收盤價相對 MA20 的乖離（≥1% 偏多、≤-1% 偏空，中間留一段中性帶過濾貼線雜訊）。
   - 動能：RSI(14) 最新值（≥55 偏強、≤45 偏弱）。
   - 量能：今日成交量 ÷ 均量20（≥1.2x 放大、≤0.8x 萎縮）——量能本身沒有天生多空傾向（爆量可能噴出也可能出貨），tone 刻意不用 positive/negative，放大用 warning（提醒注意），萎縮用 neutral，避免暗示「量增=好事」這種沒有根據的判斷。
   任一項所需資料不存在（例如新股不到 20 個交易日）就跳過該項，不用預設值假裝有結論；三項都不足時回傳空 list。
2. `StockDetailDialog.__init__`：原本 `load_local_technical(...)` 的結果只丟給 `TechnicalAnalysisWidget`，這次改成先存成區域變數 `technical`，同一份資料同時餵給徽章邏輯跟技術分析元件（不重複查兩次 DB）。在 hero（股價/漲跌）下方、狀態文字上方插入一列 `SignalBadge`；`_stock_trend_badges` 回傳空 list 時顯示 muted 文字「歷史資料不足，暫無法判斷趨勢／動能／量能。」而不是留白——跟已有的技術分析圖表本身的「尚無足夠歷史價格資料」空狀態文字風格一致。

**驗證**：`.venv` python `import tradingnote_gui` 成功、`py_compile` 過關。用 `load_local_technical` 對真實 `2330`（`data/history.db` 既有資料）跑一次 `_stock_trend_badges`，人工核對算出來的門檻判斷（收盤 2385.0 vs MA20 2410.25，乖離 -1.05% → 偏空；RSI 46.7 → 中性）是對的，不是憑感覺看結果"順眼"就通過。用獨立測試腳本建構真實 `StockDetailDialog`（`fake_parent` 帶 `.snapshot`）截圖驗證兩種情境：(a) `2330` 真實資料 → 三個徽章「趨勢：偏空」「動能：中性」「量能：萎縮」都正確顯示且顏色跟同一列的漲跌%（同樣是綠色，續7 翻轉後負值＝綠）一致；(b) 一個不存在於 `history.db` 的假 ticker `9999` → 正確顯示「歷史資料不足...」的空狀態文字，沒有拋例外或顯示錯誤數字。**未做**：沒有在跑起來的完整 App 裡雙擊真實清單項目觸發這條路徑（滑鼠座標/截圖已知 DPI 落差，見更早條目）——但這條路徑只在 `__init__` 內部新增程式碼，沒有動任何事件連線邏輯，風險低；「個股查詢」分頁右側的 `stock_preview` 摘要面板這次沒有一起加徽章（規格裡沒明確要求那裡也要，且該面板空間較小，之後有需要再加）。

---

## 2026-09-15（續7）`SectionCard`＋`InsightCard`＋正紅負綠拍板，一次做完

**動機**：user 對「接下來做 SectionCard、InsightCard、還是先決定紅漲綠跌」的提問回答「都做」，一次把三件事都做完並要求 push 到遠端。

**改法**：

1. **正綠負紅 → 正紅負綠**：續4/續6 都有提到現有 `COLOR_GAIN`(綠)/`COLOR_LOSS`(紅) 其實是西式慣例，跟台灣「漲紅跌綠」不一致。這輪直接拍板改成台灣慣例。因為 `ui/theme.py` 是唯一色彩來源、所有呼叫端都透過 `gain_loss_color()` 或常數名稱取色（沒有任何地方寫死 RGB 判斷「這是綠色」），修法極簡：只把 `COLOR_GAIN`/`COLOR_LOSS` 兩個 hex 值對調（`#22C55E`↔`#EF4444`），連帶對調 `COLOR_GAIN_TINT`/`COLOR_LOSS_TINT`。個股漲跌、三大法人買賣超、大額交易人淨部位、資金流向 StatCard／SignalBadge／InsightCard／泡泡圖四象限，全部自動變成紅漲綠跌，**沒有改任何一處呼叫端程式碼**——這正是先前把顏色收斂進 `ui/theme.py` 這筆投資的回報。順便把 `tradingnote_gui.py` 裡兩處「正綠負紅」的中文註解（三大法人前10大淨、期貨大額前10淨）文字改成「正紅負綠」，避免註解跟實際行為對不上。
2. **`ui/components/section_card.py`（`SectionCard`）**：標題（＋可選描述、`header_row` 讓呼叫端加右側附加 widget）＋`body_layout`（呼叫端自由塞內容），沿用 `StatCard` 同一套 `summaryCard` QSS，不另外發明卡片樣式。第一個用法：`_build_institutional_direction_section`（「法人方向」子頁）整段（標題＋提示＋三張法人買賣超圖）包進一張 `SectionCard`——原本這段是直接鋪在頁面背景上，沒有卡片邊界，跟規格「所有主要 Dashboard 區塊盡量包成統一的 section card」對不上。過程中把 `_CARD_BG`（原本 theme.py 內部私有、只有 QSS 自己用）升級成公開的 `COLOR_CARD_BG`，因為 `pg.PlotWidget.setBackground()` 需要實際色值而不是 QSS 屬性——把三張法人圖表的背景從 `COLOR_SURFACE`（頁面底色）改成 `COLOR_CARD_BG`（卡片底色），不然圖表背景會跟卡片背景不同深淺、看起來像圖表沒貼齊卡片。
3. **`ui/components/insight_card.py`（`InsightCard`）**：headline（依 tone 上色）＋detail（muted），純顯示用元件。tone 對照表抽成 `ui/theme.py` 的 `TONE_COLORS`（`SignalBadge` 原本自己有一份 `_TONE_COLORS`，這次一併搬過去共用，避免兩個元件各自維護一份一樣的對照表）。第一個用法：`tradingnote_gui._flow_momentum_insight(rows)`——rule-based（規格明確要求不接 LLM）從 `dashboard.industry_flow` 找當天最極端的一筆量價訊號：只挑 `turnover_ratio`（今日量比）與 `daily_change_pct`（當日漲跌%）都存在、且量比 ≥1.5、漲跌幅 |%| ≥0.5 的族群，取量比最高者，依漲跌正負生成「資金動能增強」或「放量下跌需留意」；沒有夠格的族群時回傳中性的「暫無明顯資金訊號」文案（規格「Loading/Error/Empty State 要一致，不要留白」），不是留白也不是報錯。放在「資金流向」分頁 StatCard 下方、圖例徽章上方，在 `_refresh_flow_summary` 裡跟三張 StatCard 一起更新，沒有額外多打 API 或多查 DB。

**驗證**：`.venv` python `import tradingnote_gui` 成功；`py_compile` 過一遍所有新增/修改的 `.py`；用合成的 `IndustryFlow` 資料單元測試 `_flow_momentum_insight` 三種情境（有正向候選/沒有候選/正負都有但選最極端那個），寫成檔案用 UTF-8 讀回確認中文字串正確（不是只看終端機亂碼判斷"看起來對"）。**實機啟動整個 GUI**（`main()`），視窗帶到前景截圖確認「資金流向」分頁：`COLOR_GAIN`/`COLOR_LOSS` 確實對調（今日偏流入變紅、偏流出變綠）、`InsightCard` 顯示「資金動能增強／資訊服務業...」且跟「成交最活躍」StatCard 挑到同一個族群（互相印證邏輯正確，不是巧合湊出來的假數字）、泡泡圖四象限底色也跟著對調（原本紅的象限變綠、綠的變紅）。`SectionCard` 因為「法人方向」子頁要多切一次分類按鈕，這台機器滑鼠座標跟截圖有已知 DPI 落差（見更早 CHANGELOG 條目），改用獨立測試腳本原樣複製 `_build_institutional_direction_section` 的容器建構程式碼＋真正的 `SectionCard`／三個 `pg.PlotWidget` 截圖驗證，確認標題／右側日期標籤／描述／三張圖背景都正確且圖表背景跟卡片背景無縫接軌。全部驗證後關閉測試程序、確認無殘留 process。**未做**：沒有在跑起來的完整 App 裡實際切到「法人方向」分頁用肉眼看過（原因同上，滑鼠點擊風險）——但 `_build_institutional_direction_section` 這次只改了容器（`layout.addWidget/addLayout` 換成 `card.header_row/body_layout`），沒有動 `_refresh_institutional_direction` 的資料邏輯，風險低。

---

## 2026-09-15（續6）新增 `SignalBadge`，第一個用法：泡泡圖圖例

**動機**：user 要求先做 `SignalBadge`（規格原文：統一分析狀態顯示，不要讓各頁自行建立不同 badge style，例如 強勢/偏多/中性/偏空/風險/資金流入/資金流出）。跟先前的 `StatCard` 不一樣，目前程式裡沒有現成的「重複的徽章 widget」可以直接替換——app 目前還沒有任何地方計算「趨勢判斷」這種質化狀態（那是規格後面 Dashboard／個股頁 phase 的事），所以這輪是先把 reusable 元件建好，同時找一個現有、真的能馬上受益的地方換掉，而不是憑空生出一個沒人用的元件。

**改法**：
1. `ui/components/signal_badge.py`：`SignalBadge(text, tone)`，`tone` 是 `positive`/`negative`/`info`/`warning`/`special`/`neutral` 六種，對應顏色都是 `ui/theme.py` 既有的語意色（`COLOR_GAIN`/`COLOR_LOSS`/`COLOR_INFO`/`COLOR_WARNING`/`COLOR_SPECIAL`/`COLOR_NEUTRAL`），底色用同一組低透明度 tint token（沿用續4已經做好的 `COLOR_*_TINT`，這次補了原本沒有的 `COLOR_INFO_TINT`/`COLOR_SPECIAL_TINT`），畫成小圓角藥丸徽章。文字內容本身不猜測、由呼叫端決定——這元件只負責「同一個狀態到處長一樣」，不做關鍵字判斷之類的隱性邏輯。
2. 第一個實際用法：「資金流向」分頁泡泡圖原本用一句純文字說明顏色代表什麼（「綠色＝當日量價偏流入，紅色＝偏流出，灰色＝中性」），換成三個 `SignalBadge`（偏流入/偏流出/中性）排成一列，放在原本文字說明的位置；剩下「標示成交佔比前五大族群，滑鼠移至泡泡查看數值」的部分留著，只是不再需要用文字描述顏色。
3. 過程中發現泡泡本身的顏色（`_populate_flow_bubble_hover` 附近，`daily_change`／`direction_text` 那段）是另外三個手寫 hex（`#8290A3`／`#2E9B65`／`#D95852`），跟 `COLOR_MUTED`／`COLOR_GAIN`／`COLOR_LOSS` 意思一樣但數值不同（應該是舊淺色主題時代各自調的，沒跟著 theme token 走）。這次順手改成直接用 `COLOR_MUTED`/`COLOR_GAIN`/`COLOR_LOSS`，這樣新加的圖例徽章顏色才能保證跟泡泡本身顏色完全一致，不是「看起來差不多」。

**驗證**：`.venv` python `import tradingnote_gui` 成功；獨立測試 `SignalBadge` 六種 tone 與一個不存在的 tone（確認 fallback 成 neutral、不丟例外）。**實機啟動整個 GUI**（`main()`），視窗帶到前景截圖確認「資金流向」分頁：StatCard 下方三個徽章（綠色「偏流入」、紅色「偏流出」、灰色「中性」）正確渲染成圓角藥丸樣式，跟下方泡泡圖的顏色一致；關閉程序、確認無殘留 process。**未做**：`SignalBadge` 目前只有這一處用法，還沒推廣到其他頁面——`SectionCard`/`InsightCard`／個股概覽的「技術面：偏多」之類的質化摘要，需要規格後面 phase 才會有對應的「趨勢判斷」邏輯可以驅動徽章內容，這次不硬套。

---

## 2026-09-15（續5）`StockDetailDialog` hero／交易週誌 stock_preview 換成 StatCard

**動機**：上一輪（續3）先換掉「資金流向」分頁的三張卡，另外兩處手刻「大數字＋漲跌」樣式（`StockDetailDialog` 的股價 hero、「個股」分頁交易週誌旁的 `stock_preview_price`）當時刻意留著沒動（規格「每次不要一次改太多」）。這輪 user 直接要求把這兩處也換掉。

**改法**：
1. 這兩處跟先前那三張卡不一樣——它們是嵌在既有 `stockHero` 屬性的 `QFrame` 裡面（`stockHero` 本身已經有背景／邊框），如果直接塞一個完整 `StatCard`（自己也畫 `summaryCard` 背景／邊框）進去，會變成卡片疊卡片。所以先幫 `StatCard` 加兩個參數：`bordered=False`（不套 `summaryCard`、不留卡片內距，讓外層容器自己負責背景/邊框）、`title` 允許 `None`/空字串（不顯示標題那行——這兩處原本都沒有獨立小標題）。
2. `StockDetailDialog`：原本 `hero_price_label`＋`hero_change_label` 兩個手動建立、右對齊的 QLabel，換成一個 `StatCard(bordered=False)`，`value`＝股價、`change`＝漲跌%、`status` 依漲跌正負推導，另外對 `value_label`/`change_label` 呼叫 `setAlignment(AlignRight)` 保留原本的靠右對齊。
3. 交易週誌旁「個股摘要」面板：原本 `stock_preview_price` 是單一 QLabel（股價與漲跌%合併成一行文字，整行上色），換成 `StatCard(bordered=False)`（不帶 change，用「整行上色」那條路徑，跟原本行為一致），`_on_stock_selected` 裡三處 `.setText()+.setStyleSheet()` 都改成 `.set_value(text, status=...)`。

**驗證**：`.venv` python `import tradingnote_gui` 成功。兩處都不方便用滑鼠在真實視窗裡點出來看（`StockDetailDialog` 要雙擊「個股」分頁清單、`stock_preview` 要點選清單項目觸發 `_on_stock_selected`，這台機器滑鼠座標跟截圖有已知 DPI 落差，見更早的 CHANGELOG 條目），改用獨立測試腳本直接呼叫真實 class／真實程式碼路徑截圖驗證：`StockDetailDialog(fake_parent, "2330", "台積電", "", market="TWSE")` 真的建構整個對話框（`fake_parent` 是一個帶 `.snapshot` 的 `QWidget` 子類，模擬真實 parent），`.grab()` 存圖確認 hero 區「台積電 2330 / TWSE」在左、「1,080.00 / +2.86%」右對齊在右且是綠色，跟改之前的樣式一致，沒有卡片疊卡片的視覺瑕疵；`stock_preview` 那塊因為建構邏輯掛在 `_build_stocks_tab`（依賴整個 `TradingNoteWindow` 初始化），改成在測試腳本裡原樣複製那幾行容器建構程式碼＋真正的 `StatCard` 元件呼叫 `set_value("1,080.00　+2.86%", status="positive")`，截圖確認同樣正確。**未做**：沒有在跑起來的完整 App 裡用滑鼠實際雙擊/點選觸發這兩個路徑——上述截圖驗證的是真實 class/真實元件本身的渲染結果，但沒有驗證「使用者實際點擊清單項目」這個互動路徑本身有沒有問題（例如事件連線）；不過這條路徑（`_on_stock_double_clicked`／`_on_stock_selected`）這次完全沒改動連線邏輯，只改了被呼叫函式內部怎麼更新畫面，風險低。

---

## 2026-09-15（續4）Dark Mode 拍板並套用

**動機**：user 的 GUI 規格明確要 dark-mode-first，給了 6 個錨點色（background/card/hover/border/primary text/secondary text）；上一輪（續3）先建立 `ui/theme.py` 時刻意保留原本淺色配色，只做「搬家」，把「要不要換色」跟「怎麼搬」分開決定，避免混在一起。這輪 user 明確說「先做 dark mode 決定，你直接建議一個配色方案」，於是直接拍板。

**改法**：
1. 在 user 給的 6 個錨點色基礎上，補齊缺的角色：accent 藍（深色底下用更亮的 `#3B82F6`／hover `#5B9DF9`，方向跟淺色主題相反——淺色主題 hover 是變暗），以及 `COLOR_GAIN`/`COLOR_LOSS` 提亮成 `#22C55E`/`#EF4444`（沿用既有「正綠負紅」語意，只換色階不換語意——**發現一個既有的潛在問題**：這組語意其實是「正值＝綠、負值＝紅」的西式慣例，連 `StockDetailDialog` 的個股漲跌 `change_pct` 也套用同一組，這跟這次規格寫的「台灣市場習慣上漲紅下跌綠」不一致；程式裡有中文註解「正綠負紅」明確顯示這是刻意的統一規則，不是筆誤，所以這輪只換色階、不動語意，要不要整個翻轉是另一個獨立決定，留給 user）。
2. 這不只是換 8 個 `COLOR_*` 常數——`ui/theme.py` 的 QSS 樣板裡原本還散落約 20 處直接寫死的淺色 hex（側欄選中底色、按鈕 hover/pressed/disabled、輸入框與表格背景「white」、下拉選單選取色、表格格線、tooltip 等），這次全部改成新增的 token（`COLOR_GAIN_TINT`/`COLOR_LOSS_TINT`/`COLOR_WARNING_TINT`/`COLOR_NEUTRAL_TINT`、`COLOR_SELECTED_BG`/`COLOR_SELECTED_TEXT`/`COLOR_SELECTED_BORDER`、`COLOR_DISABLED_BG`/`COLOR_DISABLED_TEXT`），不然會變成「深色外殼包白色內容」。
3. 順帶抓到並修正兩處原本 hardcode 淺色 hex、繞過 `ui/theme.py` 的地方：`tradingnote_gui.py` 的泡泡圖四象限底色（`_flow_quadrant_specs`，原本是不透明淺粉/淺綠 `#E9F6EF` 等，改成新的半透明 tint token，`QColor` 吃 `#AARRGGBB` 格式）；泡泡圖象限標題文字（`#344054`/`#667085` 深色文字，深色底下幾乎看不見，改用 `COLOR_TEXT`/`COLOR_MUTED`）；交易週誌已選日期卡片的 `setStyleSheet()`（繞過全域 QSS 直接寫死 `#E7F0FC`/`#F0F3F7`/`#8793A4`，改用新 token）。
4. 下拉選單箭頭圖示（`assets/chevron-down.svg`/`chevron-up.svg`）原本 stroke 是 `#617187`（舊淺色 muted），深色輸入框背景下太暗看不清楚，新增 `chevron-down-dark.svg`/`chevron-up-dark.svg`（stroke 改 `#9DA5B4`）給深色主題用，`ui/theme.py` 的 QSS 改指到新檔案。

**驗證**：`.venv` python `import tradingnote_gui` 成功；寫了一個獨立的 widget gallery 測試腳本（`QDialog` 包 `QTableWidget`/`QLineEdit`/`QComboBox`/`QSpinBox`/一般按鈕/accent 按鈕/disabled 按鈕/checkbox/progress bar，套用 `ui.theme.STYLESHEET`）用 `widget.grab()` 存成截圖檢查——過程中發現 `QHeaderView::section` 沒蓋到表頭最後一欄之後的空白區域，補了一條 `QHeaderView { background: ... }` 規則修掉。**實機啟動整個 GUI**（`main()`），把視窗帶到前景截圖確認「資金流向」分頁：側欄選中態、三張 `StatCard`（綠/紅/中性）、泡泡圖四象限底色與文字、下拉選單，全部在深色底下清楚可讀，沒有殘留白色/淺色區塊；關閉程序、確認無殘留 process。**未做**：其餘分頁（部位紀錄/交易週誌/個股查詢/期貨行情/設定）沒有逐一用滑鼠點過去實機截圖驗證——這台機器已知有滑鼠座標跟螢幕截圖的 DPI 不一致問題（見更早的 CHANGELOG 條目），這次選擇用獨立 widget gallery 側面驗證同一份全域 QSS，而不是冒險亂點滑鼠；泡泡圖／VPT／MFI／融資融券等 pyqtgraph 資料序列色（`#1f77b4` 之類）沒有跟著改，這些是分類資料色不是介面底色，deferred。是否要把「正綠負紅」翻轉成「正紅負綠」符合台灣慣例，還沒決定。

---

## 2026-09-15（續3）GUI Design System 啟動：`ui/theme.py` + `StatCard`

**動機**：user 提出一份完整的 GUI 重構／視覺美化規格（progressive disclosure、design system、`ui/theme.py`／`ui/components/`／`ui/pages/`／`ui/widgets/` 拆分、StatCard/SectionCard/SignalBadge/InsightCard/StockHeader 等 reusable component），目標是把 `tradingnote_gui.py`（約 4700 行）拆小、統一視覺語言，同時完全不動核心計算邏輯／API layer／SQLite schema。規格明確要求「不要一次全部重寫」，第一輪只做 design system + 基礎 reusable components。

**掃描發現**（先讀 code 才動手，見規格 Phase 1）：
- 現有 GUI 其實已經有半套 design system——`COLOR_*` 常數＋單一 `STYLESHEET` QSS 字串集中在檔案開頭，widget 靠 `setProperty("summaryCard"/"metricValue"/"muted"/"header"/"accent", True)` 套樣式，不是到處 `setStyleSheet()` 各寫各的。目前是**淺色**主題（冷灰藍白），跟規格要的 dark-mode-first 不同——這次刻意先不換色，避免把「搬家」跟「改視覺」混在一起，dark mode 留給之後單獨確認。
- `run_background_task` 已經是唯一的背景執行緒路徑，規格要求的「不要另外發明 threading」已經滿足，不用動。
- 找到 3 處手刻的「標題＋大數字」卡片（`_build_flow_chart_section` 的今日偏流入/偏流出/成交最活躍、`StockDetailDialog` 的 hero 價格、交易週誌 `stock_preview`），視覺完全相同、各自手刻 layout——對應規格要的 `StatCard`。
- `COLOR_GAIN if x >= 0 else COLOR_LOSS` 這個二元三元式在 13 處逐字重複（另外 2 處是三元＋`COLOR_MUTED`／`None` 的三段式邏輯，語意不同，這輪不動）。

**改法**（規格 Phase 2＋3 的安全子集）：
1. 新增 `ui/theme.py`：把 `COLOR_*`／`FONT_FAMILY`／`STYLESHEET` 從 `tradingnote_gui.py` **逐字搬過去**，`tradingnote_gui.py` 改成 `from ui.theme import ...`，內容不變（純搬家，不是重新設計）。順便加了 `COLOR_INFO`/`COLOR_WARNING`/`COLOR_SPECIAL`/`COLOR_NEUTRAL` 四個語意色 token，給之後的 `SignalBadge`/`InsightCard` 用，目前尚未在任何畫面使用。
2. 新增 `ui/format.py`：`gain_loss_color(value)` helper，取代那 11 處單純二元的 `COLOR_GAIN if x >= 0 else COLOR_LOSS`（`tradingnote_gui.py` 的 665/730/941/1018/3012/3101/3202/3429/3927/4208/4474 行，含改前行號），三段式的那兩處（原 3876/4440 附近）刻意不動。
3. 新增 `ui/components/stat_card.py`：`StatCard(title, value, unit=None, change=None, status=None)`，視覺對齊既有 `summaryCard`/`metricValue` QSS，`set_value()` 供背景重新整理完成後更新數值不用重建整張卡。有 `change` 文字時色彩套在 change 那行（大數字維持中性色）；沒有 `change` 時色彩直接套在大數字本身——對齊 `_build_flow_chart_section` 原本「整行上色」的用法。
4. 把 `_build_flow_chart_section` 的手刻卡片迴圈換成 `StatCard` 實例（`self.flow_summary_cards`，原本叫 `flow_summary_labels`），`_refresh_flow_summary` 改呼叫 `card.set_value(..., status=...)`。**沒有**動 `StockDetailDialog` hero、交易週誌 `stock_preview`——這兩處雖然視覺相同，但這輪先只換一處驗證元件本身沒問題，其餘留給下一輪（規格十八「每次不要一次修改太多」）。

**驗證**：`.venv` python `import tradingnote_gui` 成功（無 import error／無 circular import）；獨立實例化 `StatCard` 四種參數組合（有/無 change、positive/negative/預設）並檢查 `value_label`/`change_label` 的文字與 `styleSheet()` 字串符合預期；**實機啟動整個 GUI**（`main()`），截圖確認「資金流向」分頁三張卡片渲染跟改動前的手刻版本像素級一致（今日偏流入＝綠字、今日偏流出＝紅字、成交最活躍＝無色），確認沒有回歸後正常關閉程序。**未做**：其餘兩處 stockHero 手刻卡片、`SectionCard`/`SignalBadge`/`InsightCard`/`StockHeader` 等元件、sidebar 分組、dashboard／個股頁重做，全部照規格留到後續 phase，這輪刻意不碰。

---

## 2026-09-15（續2）ARCHITECTURE.md 重寫

**動機**：`ARCHITECTURE.md` 描述的是 4 分頁、僅 Mac、PySide6 剛換完 Tkinter 那個時期的版本（沒有期貨、週誌、法人方向、`tradingnote_flow/taifex/institutional/technical/journal/cache/http/paths/tasks/api_config` 任何一個模組），跟現在約 9600 行、15 個核心模組的專案完全對不上。

**改法**：整份重寫，改變寫法策略以避免重蹈覆轍——舊版本用「每個函式一張表」的方式鉅細靡遺記錄，導致每加一個函式就要跟著改，沒人跟得上而放著爛掉。新版本只記錄「為什麼這樣設計」的穩定架構決策（模組邊界、依賴方向、SQLite schema 慣例、跨模組共用模式），檔案清單／GUI 現況指去 `STATUS.md`（本來就會隨時更新），某次改動細節指去 `CHANGELOG.md`——加一個新函式、新分頁通常不需要動 `ARCHITECTURE.md`。新增「已知架構債務」一節收斂前次架構審查發現的問題清單。同步把 `STATUS.md` 裡「`ARCHITECTURE.md` 過時」的已知缺口拿掉、改成指向新文件。

**驗證**：核對新文件裡列的 15 個模組、SQLite 4 張表擁有權（`daily_prices`/`industry_map`/`valuation_history`→history.py、`large_traders_history`→taifex.py、`journal_*`→journal.py）、`tradingnote_tasks.BackgroundTask` 的實際程式碼，逐項讀原始檔確認敘述無誤後才寫進去，不是憑印象重寫。**沒有**：這只是文件更新，沒有連帶跑測試（不影響任何 `.py` 行為）。

## 2026-09-15（續）拿掉左側導覽列圖示 + 實測全部 API 端點 + 實機執行驗證

**動機**：使用者要求「gui多餘的圖示拿掉」+「測試各api是否有用」。圖示範圍問過使用者確認是左側導覽列（六個分頁圖示，語意跟文字不太搭，例如「期貨行情」配 `SP_ArrowUp`、「設定」配 `SP_DesktopIcon`）。

**改法**：`tradingnote_gui.py` 的 `_page_specs` 從 4-tuple（含 `QStyle.SP_*` 圖示常數）改成 3-tuple，`QListWidgetItem` 建構不再帶圖示，連帶拿掉兩處現在無意義的 `main_navigation.setIconSize(...)` 呼叫；週誌頁上一週/本週/下一週/儲存按鈕的圖示不在這次範圍內，維持原樣。

**API 測試**：寫一次性腳本直接呼叫專案實際在用的 14 個抓取函式（不是重寫一套 HTTP 呼叫），涵蓋 TWSE（5）／TPEX（3）／TPEx 產業鏈平台（1）／TAIFEX（4）／FinMind（1，匿名無 token）。**全部 14 個成功**，端點都還活著。過程中發現：用系統內建 `python`（Windows Store 別名，3.14.6）測會有 8 個 TWSE/TPEX 端點噴 `SSL: CERTIFICATE_VERIFY_FAILED（Missing Subject Key Identifier）`，換成專案 `.venv`（3.12.10，App 實際用的直譯器）重測後穩定全過——這是 Python 3.14 對 TLS 憑證鏈驗證變嚴格、跟 TWSE/TPEX 憑證缺 Subject Key Identifier 擴充欄位的已知不相容，**不是 API 本身壞了**，純粹是測試時要用對直譯器。

**實機執行**：直接用 `.venv` python 跑 `tradingnote_gui.py`（不是 offscreen），約 20 秒完成啟動 preload、視窗正常顯示、stdout/stderr 全程乾淨無例外。截圖確認：①左側導覽列六個項目圖示已清乾淨（`icon().isNull()` 全 True，且截圖目視乾淨）；②資金流向頁四象限泡泡圖、族群數摘要、日期選擇器格式都跟 `STATUS.md` 描述一致；③狀態列價格更新時間與總損益正常顯示。**沒有**：嘗試用 `SetCursorPos`/`mouse_event` 點擊切換到「交易週誌」分頁失敗——這台機器 `CopyFromScreen` 截圖用的原生像素座標（4096×1152）跟 `SetCursorPos` 的座標系統對不上（DPI 縮放），跟 `CHANGELOG.md` 好幾則舊記錄的環境限制是同一個問題，沒有繼續盲猜座標硬點，避免誤觸旁邊開著的其他視窗；因此分頁切換這次仍未能用滑鼠實機驗證。跑完後已 `taskkill` 乾淨關閉，沒留下背景行程。

**驗證**：`ast.parse` 語法檢查過；離屏建構 `TradingNoteWindow` 確認 6 個導覽項目文字與圖示狀態；既有 10 項單元測試全過；14 個 API 端點實測全通過；實機執行截圖驗證（見上）。

## 2026-09-15 架構重複整理（API 端點集中化、大額交易人歷史歸位、快取 fallback 共用化）

使用者要求檢查架構冗餘，做了三項改動：

1. **API 端點集中化**：新增 `tradingnote_api_config.py`，把原本散在 `tradingnote_core.py`／`tradingnote_history.py`／`tradingnote_institutional.py`／`tradingnote_taifex.py`／`tradingnote_finmind.py`／`refresh_concepts.py` 六個檔案裡的 TWSE／TPEx／FinMind／TAIFEX 端點網址集中到一個檔案，六個檔案改成 import 常數，之後官方端點改版只需要改一個檔案。
2. **`large_traders_history` 歸位**：原本這張表（期貨大額交易人未沖銷部位歷史）的 schema 與讀寫函式放在 `tradingnote_history.py`（股票歷史模組），`tradingnote_taifex.py` 卻反過來 import 回來用——依賴方向是反的。已搬到 `tradingnote_taifex.py`，新增獨立的 `_connect()`（仍指向同一個 `history.db` 實體檔案，只是各自管各自的表，兩邊互不影響）。
3. **快取 fallback 共用化**：`tradingnote_cache.py` 新增 `fetch_with_file_cache()`，把「讀新鮮快取→過期重抓→失敗退回舊快取」這套流程收斂成一個 helper（可自訂 serialize/deserialize 處理不同 payload key 或 dataclass 轉換）；套用到 `tradingnote_taifex.py` 的 3 個期貨端點與 `tradingnote_institutional.py` 的法人快照，取代原本 4 處幾乎一樣的手刻邏輯。**刻意沒有**套用到 `tradingnote_core.get_market_snapshot`——它的 `on_progress` 是「並行抓 TWSE／TPEX 兩階段各自報告進度」，跟其他 4 處單純的 fetch/cache 二態不同，硬套只會讓 helper 多出一堆只為了這一個呼叫端存在的 hook 參數。

**驗證**：AST 語法檢查全過；逐一 mock 測試 fresh-hit／force-refresh／過期失敗回退舊快取／查無快取直接拋錯 4 種路徑；`large_traders_history` 搬家後用暫存 DB 驗證兩個模組各自開同一檔案寫入/讀取不衝突；既有 10 項單元測試全過；完整 `TradingNoteWindow` offscreen 建構成功。**未做**：沒有實機開 GUI 用滑鼠走一次「期貨」頁大額交易人趨勢圖／法人方向頁，確認畫面顯示跟改動前一致（邏輯測試涵蓋了，畫面沒有）。

同時發現但**沒有動**、留給之後處理的架構問題（詳見對話紀錄，或重新問一次「協助檢查架構」）：GUI 內部 9 個 QDialog 重複視窗樣板碼、紅綠漲跌上色邏輯重複 13 次、`finmind_token`/`backfill_target_days` 設定讀取重複 4-5 次、`tradingnote_history.py` 內 5 個函式重複「載入N天歷史+算cutoff日期」的 SQL 查詢邏輯、SQLite 連線 schema 建立邏輯在 `tradingnote_history.py`／`tradingnote_journal.py` 重複、`tradingnote_institutional._http_get_json_retry` 應該併入 `tradingnote_http.http_get_json`。

## 2026-09-14 左側主導覽與 GUI 版面整理

主視窗六個上方分頁改為 Codex 風格的左側導覽列，右側使用頁面堆疊並顯示目前功能名稱與簡短說明；資金流向、部位、週誌、個股、期貨、設定的功能內容與頁內圖表分頁維持原行為。標準視窗側欄 218px，小於 1080px 寬或 700px 高時縮為 164px、隱藏側欄副標並收緊選單高度，保留主要表格空間。新增側欄、選中／hover 狀態、內容卡片與頁首的統一樣式；既有 10 項測試通過，另以離屏主視窗驗證六個選單與頁面切換。

## 2026-09-11 響應式介面比例

主視窗最低尺寸降為 680×480，初始尺寸改用螢幕可用範圍的 88%。全域文字縮小一級，表格、分頁與控制項同步收緊；主要分頁、更新、部位操作、週誌導覽／儲存及搜尋加入 22–24px Qt 系統圖示。視窗小於 1080px 寬或 700px 高時自動切換緊湊版面：縮短週誌導覽文字與日期格式、壓縮邊距和週卡高度、隱藏個股頁長提示；七張週卡可忽略文字 size hint 等比分配寬度。圖表最小高度／寬度也降低，避免小解析度被固定尺寸撐破。新增離屏測試驗證緊湊與標準版面切換，目前全套 10 項測試通過。

## 2026-09-10 交易週誌與持股週曆

新增 `tradingnote_journal.py` 與主視窗「交易週誌」分頁：週一至週日七張卡片顯示持股合計金額變化、絕對變動最大的前三檔與日誌摘要，選取日期後可看全部持股並編輯單一自由文字日誌。提供前／後週、本週、日期跳轉、儲存按鈕、Ctrl+S，以及切換日期與關閉程式時自動保存；未來日期不能編輯。

日誌與完整持股快照新增在既有 `history.db` 的獨立資料表。首次啟用記錄日期與當日快照，之後啟動、刷新及部位 CRUD 都覆寫當日快照；啟用後用最近快照延續，啟用前依目前持股與進場日回推並標示估算。每檔金額變化為股數乘以當日與前一交易日收盤價差，休市或缺價顯示 N/A。測試在暫存 DB 執行，涵蓋 schema、估算／快照／空手、週一跨週末、缺價、日誌往返與離屏 GUI。

## 2026-09-10 個股本地技術線圖

個股彈窗直接讀取 SQLite 收盤價、成交量、成交金額，合併已有個股快取 OHLCV；新增查圖不呼叫 API。技術分析共24類：MA、EMA、KD、MACD、RSI、布林通道、帶寬、BIAS、ROC、MOM、成交量與均量、成交金額、日報酬、年化波動率、量比、回落、每日成交均價、OBV、VPT、VWMA、Williams %R、CCI、ATR、MFI。全部／60／120／240筆視窗在完整計算後裁切，暖機與缺欄位保留缺值。SQLite沒有開高低價，因此KD、%R、CCI、ATR、MFI依賴已有OHLCV；沒有合成K棒。這是現有日線資料的常用指標目錄，不代表所有可能的技術分析公式。日線未還原權息。

驗證：test_tradingnote_technical.py；真實2330共401筆資料；離屏GUI 24指標×4區間×4資料情境。離屏截圖文字呈方框，尚未驗證實際Windows視窗字型；圖線及互動切換通過。py_compile遇既有pyc覆寫權限問題，改以AST解析與實際import驗證語法。

## 2026-08-27：資金流向頁改用分類按鍵切換
- **介面**：將產業泡泡圖、產業熱度排行、資金流入前 50、個股爆量四個區塊改成四個按鍵與單一內容頁，避免所有大型表格同時垂直堆疊，縮短主頁捲動距離。
- **區間口徑**：所有小分類統一使用最上方「流向區間」；移除產業排行內重複的資料區間選擇器，個股爆量的均量天數也跟隨同一區間。
- **穩定性**：資金流向兩張新增表格改用標準 `QTreeWidgetItem`，由核心計算結果先排序並停用原生自訂數值排序，避開部分 Windows Qt/PySide6 環境初始化時的原生崩潰。

## 2026-08-27：個股技術分析（KD／MACD／均線／RSI）
- **資料與架構**：新增 `tradingnote_technical.py` 純本地計算層；個股明細與部位紀錄共用一次 FinMind `TaiwanStockPrice` 150 日 OHLCV，從同一份資料計算 KD、MACD、MA5／20／60、RSI，以及既有 VPT／MFI。
- **介面**：個股完整明細與部位紀錄各新增「技術分析」分頁，可切換 KD、MACD、均線並顯示最新值；沒有足夠資料時顯示明確提示。
- **額度**：技術指標不增加 API 存取次數；上市個股完整明細目前最多 8 個不同 FinMind 資料集請求，`TaiwanStockPrice` 實測因行程內快取只請求 1 次。上櫃估值走原有 TPEX 官方端點，FinMind 請求數少 1。
- **驗證**：已通過語法 AST 檢查、80 日合成資料指標計算、技術分析元件三模式切換、完整主視窗無網路建構，以及完整個股明細的 8 次資料集／1 次價格查詢快取測試。
- **架構**：新增無 UI 相依的 `tradingnote_flow.py`，以 `FlowPeriod` 統一期間、`FlowDashboardData` 統一結果、`FlowAnalysisService` 統一分析與最近結果快取；GUI 刷新時只建立一次儀表板資料，四個子分類共用同一批結果。估值泡泡圖的短期窗口由選定區間限制，長期窗口使用選定流向區間。
- **爆量清單**：新增「族群」欄位，使用既有產業分類；表格欄位排序與雙擊股票查詢位置同步調整。
- **驗證**：`.venv` headless 建立完整 `TradingNoteWindow` 成功；產業清單可渲染 35 筆，個股排行可渲染 50 筆；語法檢查通過。

## 2026-08-26：產業人氣／動能／量能量化排行與個股資金流入前50名
- **動機**：單看產業成交金額會偏向半導體等大型產業，無法分辨「最有人氣」「最有動能」與「突然放量」是否是同一批族群；需要把資金流向拆成可解釋、可排序的指標。
- **產業分數**：`IndustryFlow` 新增三個 0～100 的同批產業橫斷面百分位與一個綜合分數：人氣分數＝今日資金比重百分位、動能分數＝選定區間加權漲跌百分位、量能分數＝今日量比百分位；綜合熱度＝三者等權平均。先轉百分位再平均，避免成交金額／百分比／倍數不同單位互相主導。分數是當次查詢的相對排名，不代表跨日期固定的絕對分數。
- **GUI**：資金動向清單新增熱度排名、今日資金比重、人氣／動能／量能／綜合熱度欄位，預設按綜合熱度由高到低；欄位可正確依原始數值排序。原本的產業點擊行為保留。
- **個股排行**：新增 `compute_stock_capital_flow()` 與「個股資金流入前50名」表格，依選定區間累積成交金額排序，顯示區間漲跌、量比與全市場比重，雙擊沿用 `StockDetailDialog`。這是成交金額代理，不是法人淨買超，UI 已明確註記。
- **驗證**：語法檢查與 `git diff --check` 通過；真實 `data/history.db`／`price_cache.json` 驗證 35 個產業、33 個產業有完整三分數，所有分數落在 0～100，綜合分數等於三者平均；個股排行仍能產生 50 筆且排序正確。當前 bundled Python 缺少 PySide6，因此未能完成 GUI headless smoke test。

## 2026-08-21：「產業成分股」彈窗表格新增 EPS 欄位
- **動機**：使用者要求「泡泡圖以及各股列表 本益比後面顯示 eps」——「資金流向分析」頁的產業泡泡圖（點擊泡泡）跟下方「資金動向清單」（點擊清單列）共用同一個彈窗 `IndustryTopStocksDialog`，本益比欄後面接著看 EPS。
- **改法**：全專案的估值資料來源（TWSE/TPEX bulk 端點、FinMind `TaiwanStockPER`）都沒有現成 EPS 欄位，改用 `EPS = 現價(close) ÷ 本益比(per)` 純本地換算（`per` 為 `None`／`0` 時顯示 `N/A`，避免除以零），不新增任何 API 呼叫。只改 `tradingnote_gui.py` 的 `IndustryTopStocksDialog.__init__`：表格欄位數 8→9、表頭本益比後加「EPS」、填值與置中對齊邏輯同步加上新欄。
- **已驗證**：`ast.parse`／語法檢查通過。**未實機開 GUI 目視驗證**。

## 2026-08-19：「歷史股價」趨勢圖新增滑鼠點擊查看當日股價
- **動機**：使用者要求「歷史股價圖用滑鼠點擊能夠顯示該日股價」——原本 `_populate_price_chart` 只能把滑鼠移到線上目測，沒有明確標出點擊那天的確切數值。
- **改法**：`tradingnote_gui.py` 新增 `_setup_price_chart_click(chart)`，接 `chart.scene().sigMouseClicked`，用 `ViewBox.mapSceneToView()` 把場景座標轉成資料座標後四捨五入取最接近的交易日索引，畫一條垂直虛線（`pg.InfiniteLine`）＋文字（`pg.TextItem`）標「日期｜收盤價」；點擊前會先 `removeItem` 掉上一次點擊留下的標記，避免疊加。`_populate_price_chart` 每次重繪（含 `chart.clear()`）時把當下的 `dates`／`closes` 存到 `chart._price_dates`／`chart._price_closes` 供 handler 讀取，並重置 `chart._click_marker_items = []`，讓 handler 不會 remove 到已經被 `clear()` 清空、不存在的舊物件。`_setup_price_chart_click()` 只在 PlotWidget 建立時呼叫一次——`StockDetailDialog._build_full_detail_widgets` 的 `full_detail_price_chart`、`PositionsTab._build_position_detail_section`（部位紀錄頁）的 `position_price_chart`——不會因為 `_populate_price_chart` 多次重繪而重複連線、疊加 handler。只動「歷史股價」這一張圖，其他趨勢圖（三大法人／法人分別／融資融券／VPT／MFI）不受影響。
- **已驗證**：`py_compile` 過；headless（offscreen platform）用假資料建立 `PlotWidget`，透過 `chart.scene().sigMouseClicked.emit()` 模擬點擊事件（自製假 event 物件提供 `scenePos()`），確認點擊場景座標正確換算回資料索引、文字標籤顯示的日期與收盤價跟資料吻合、連續點擊兩次只保留最新一組標記（不累加）、`_populate_price_chart` 重繪後標記正確歸零不殘留。**未實機用滑鼠目視點擊驗證**（沿用先前螢幕自動化不穩定的結論）。

## 2026-08-18：修正泡泡圖「近N日」（尤其近2日）股價漲幅算錯的 bug
- **動機**：使用者反映「泡泡圖選擇近2日沒有股價漲幅」。
- **根因**：`compute_industry_flow`／`compute_valuation_flow`／`get_industry_top_stocks_range`／`compute_volume_ratio_outliers` 這幾個「近N日流向」函式，原本都用 `date.today()`（系統時鐘的今天）當「歷史資料」跟「即時 snapshot」的分界；但 snapshot 代表的是「TWSE/TPEX 目前實際發布的最新收盤」，不一定等於今天日曆日期（一早、假日、或個股資料延遲發布時會落後）。當 snapshot 落後、且 avg_days 很小（近2日最明顯）時，算出的「N 天前」基準日會剛好撞到 snapshot 本身那天，變成同一天收盤價互相比較，結果幾乎是 0%。更深一層：即使用「snapshot 眾數日期」當分界，個別權值股（實測台積電 2330）自己的 snapshot 日期可能比多數股票還舊，一樣會撞期、算出剛好 0.0%。
- **修法**：新增 `_snapshot_today(snapshot)`（用眾數日期取代 `date.today()`）＋在四個函式的逐檔迴圈裡改用**該檔股票自己的 snapshot 日期**過濾歷史列（不是只看全域眾數），徹底避免撞期。
- **已驗證**：`py_compile` 過；用真實即時 TWSE/TPEX snapshot 重現問題（修正前台積電 2330 近2日漲跌% = 0.0，跟即時 snapshot 本身落後於多數股票同一天精確對應）、修正後 = -1.64%（合理非零值）；`compute_industry_flow` 近2日全市場35產業漲跌%範圍從修正前 -2.67%~+2.19%（明顯偏窄、失真）變成 -5.93%~+9.07%（跟近5日/近20日級距合理遞增一致）；四個函式＋泡泡圖端到端 headless（`populate_flow_chart`，momentum／valuation 兩種模式，avg_days=2）皆正常渲染無例外。**未實機開 GUI 目視驗證**。

## 2026-08-17：個股詳細資訊新增「借券賣出餘額」與「融資成本（估算）」
- **動機**：使用者原始要求還包含「融券餘額」（已存在，既有「融資融券」文字行本來就有）跟「融資維持率」；後者查遍 FinMind／TWSE OpenAPI（143 端點）都沒有逐股公開的「融資成數」資料，無法算出可信維持率，跟使用者確認後**不做**（見 `tradingnote_finmind.py` 模組開頭 docstring 的完整說明）。
- **改法**：實際新增兩項：①`fetch_short_sale_balance()`（新，`TaiwanDailyShortSaleBalances` 的 `SBLShortSalesCurrentDayBalance`）——這個資料集之前完全沒查，是因為誤判成跟既有融券餘額重複；重新比對後發現只有 `MarginShortSales*` 半組重複（單位不同的同一件事，繼續不查），`SBLShortSales*`（有價證券借貸，另一個信用管道）是真正沒查過的新資料。②`fetch_margin_cost_estimate()`（新）——融資成本非公開資料，用「移動加權平均法」從 `TaiwanStockMarginPurchaseShortSale` 歷史融資餘額日增減 × 當日收盤價反推估算值，UI 上明確標「估算」；`margin_lookback_days=120`／`price_lookback_days=150` 故意跟 `fetch_margin_short_sale_history`／`fetch_vpt_mfi_history` 預設值一致，讓 `fetch_position_detail` 命中同一份 `_fetch_dataset` 快取、不多打 API。兩者都加進 `POSITION_DETAIL_FIELDS`／`fetch_position_detail`，`_render_detail_block` 用 `data.get(...)` 讀（舊快取沒有這兩個 key 時顯示「查無資料」、不 crash）。
- **已驗證**：`py_compile` 過；headless 對真實 2330 呼叫兩個新函式（借券賣出餘額 16,079,514 股；融資成本估算 2207.60 元，跟同期實際收盤價 2400 附近同量級，方向合理）；`_render_detail_block` 實際渲染文字含兩行新資訊；模擬舊快取（缺新 key）不 crash、正確顯示「查無資料」。**未實機開 GUI 目視驗證**（沿用先前螢幕自動化不穩定的結論，這次未再嘗試）。

## 2026-08-17：所有視窗／對話框自動符合螢幕大小
- **改法**：`tradingnote_gui.py` 新增 `_screen_fit_size()`／`_center_on_screen()` 兩個共用 helper（用 `widget.screen().availableGeometry()`），取代原本寫死的像素尺寸：主視窗 `TradingNoteWindow` 從固定 `resize(1040,720)` 改成螢幕可用工作區 85% 等比縮放＋置中；`StockDetailDialog` 完整籌碼面資訊視窗從固定 `700x620` 改成偏好尺寸與螢幕 90% 兩者取小；`IndustryTopStocksDialog`／`FuturesLargeTradersDialog` 表格高度上限從寫死 `760` 改成螢幕可用高度 80%。其餘小型進度/表單對話框內容本來就小，未受影響。
- **已驗證**：`py_compile` 過；headless（offscreen platform）呼叫 helper、實際建立 `IndustryTopStocksDialog`／`FuturesLargeTradersDialog` 均無例外；**實機screenshot 驗證主視窗**確實開啟在螢幕可用工作區 85%、置中、非最大化（過程中發現用 `Start-Process` 啟動會被 Windows 自動最大化、用一般前景啟動才正確，跟程式本身邏輯無關，是啟動方式的環境雜訊）；兩個對話框（`StockDetailDialog` 完整籌碼面資訊／`IndustryTopStocksDialog`）**未能在實機完成滑鼠互動目視驗證**——這台機器螢幕有 125% DPI 縮放，桌面上同時開很多其他視窗，PowerShell 模擬滑鼠座標一度誤觸/截到別的視窗（Steam 分頁），怕誤觸使用者其他應用而中止，改以 headless 檢查＋建議使用者自行點開確認。

## 2026-08-17：所有對話框（QDialog）標題列加放大鈕，支援雙擊標題列填滿螢幕
- **改法**：主視窗 `TradingNoteWindow`（`QMainWindow`）本來就有這個能力（Windows 原生行為），但 Qt 對話框預設不給標題列放大鈕。在 9 個 `QDialog` 子類別（`PositionFormDialog`／`PriceLookupDialog`／`StockDetailDialog`／`IndustryTopStocksDialog`／`FuturesLargeTradersDialog`／`BackfillDialog`／`TpexBackfillDialog`／`RefreshDialog`／`TradingDateDialog`）的 `__init__` 開頭各加一行 `self.setWindowFlags(self.windowFlags() | QtCore.Qt.WindowMaximizeButtonHint)`。`StartupProgressDialog`（啟動載入畫面）刻意不動——它本來就故意拿掉包含關閉鈕在內的所有按鈕，是有意設計。
- **已驗證**：`py_compile` 過；headless 建立 6 個代表性對話框，逐一確認 `windowFlags() & WindowMaximizeButtonHint` 為 True；**未實機目視點擊驗證**（原因同上，這台機器目前不適合做滑鼠自動化）。

## 2026-08-17：VPT／MFI 圖加上「最新一天」數值標註
- **改法**：`tradingnote_gui.py` 新增 `_mark_latest_value()` helper，在 `_populate_vpt_chart`／`_populate_mfi_chart` 各加一條貫穿全圖寬的水平虛線（高度＝最後一筆資料值）＋左側文字「數值｜日期」，方便一眼看到今天的值，不用把滑鼠移到線最右端對。VPT 用千分位整數格式，MFI 用一位小數；顏色沿用各自線本身的顏色（VPT `#17becf`、MFI `#bcbd22`）。只動這兩張圖，其他趨勢圖不變。
- **已驗證**：`py_compile` 過，**未實機開 GUI 目視驗證**。

## 2026-08-14：期貨頁新增「大額交易人未沖銷部位」（TAIFEX OpenInterestOfLargeTradersFutures）
- **動機**：使用者要求把 TAIFEX `OpenInterestOfLargeTradersFutures` 端點加進「期貨」模組（大額交易人未沖銷部位＝期貨版籌碼面，類比股票的三大法人）。
- **端點特性（先實測）**：`https://openapi.taifex.com.tw/v1/OpenInterestOfLargeTradersFutures`，免金鑰、一次回傳最近一交易日全市場（實測 1386 筆），欄位 `Contract`／`ContractName`／`SettlementMonth`／`TypeOfTraders`（0＝所有交易人、1＝特定法人）／`Top5Buy`／`Top5Sell`／`Top10Buy`／`Top10Sell`（前5／前10大交易人買賣方未沖銷部位，口數）／`OIOfMarket`（全市場未沖銷）。`SettlementMonth` 特殊值：`999912`＝所有契約合計（692 筆、多數商品都有）；另有極少數 `666666`（實測僅 TX 兩筆、`OIOfMarket=1` 的佔位資料，語意不明，原樣顯示不臆測）。**契約碼跟日盤行情端點不完全一致**：大額端點 346 個契約、日盤 374 個，且大額端點**沒有 MTX**（小型臺指併入 `TX`，其 ContractName 就叫「臺股期貨(TX+MTX/4)」），許多日盤商品在大額端點查無對應。
- **改法**：
  - `tradingnote_taifex.py`：新增常數 `TAIFEX_LARGE_TRADERS_FUTURES_URL`／`LARGE_TRADERS_TYPE_LABELS`（0→所有交易人、1→特定法人）／`LARGE_TRADERS_ALL_CONTRACTS_MONTH="999912"`；新增 `fetch_large_traders_futures_report()`、`_normalize_large_traders_row()`、`get_large_traders_for_product(product, rows)`（依 `SettlementMonth` 分組、每組收齊兩種 trader_type、真實月份由近到遠、999912 排最後，機制／快取模式全比照既有 `get_front_month_sessions`／`get_cached_daily_futures_report`）、`get_cached_large_traders_futures_report(cache_path, force_refresh)`（獨立快取檔、同一套 `FUTURES_CACHE_TTL_SECONDS` 與失敗退回舊快取邏輯）。
  - `tradingnote_gui.py`：新增 `FUTURES_LARGE_TRADERS_CACHE_PATH`（`data/futures_large_traders_cache.json`，`data/` 已 gitignore）；新增 module 層級 `_futures_date_to_iso()`／`_format_settlement_month()`（999912→「所有契約」、6碼→「YYYY/MM」、其他原樣）；新增 `FuturesLargeTradersDialog`（表格式彈窗，機制比照 `IndustryTopStocksDialog`，欄位：到期月份／交易人類別／前5大買賣／前10大買賣／前10大淨〔買-賣，正綠負紅〕／前10大買佔比〔Top10Buy÷OIOfMarket〕／全市場未沖銷）。`refresh_futures_tab` 的背景 `fetch()` 多抓一次大額端點（**用 try/except PriceFetchError 包住、失敗退空清單，不讓主行情表跟著壞**），回傳從 2-tuple 擴成 3-tuple，存進 `self._futures_large_traders_rows`。期貨表格接上 `cellDoubleClicked` → `_on_futures_row_double_clicked`：就地 `get_large_traders_for_product` 篩出該商品資料開彈窗（不另打 API）；查無資料時區分「整份還沒載入（提示重新整理）」vs.「已載入但 TAIFEX 沒單獨提供此商品（如 MTX，重新整理也不會有）」兩種訊息。期貨頁 hint 補一句「雙擊某列可查大額交易人」。
- **驗證**（專案 `.venv` Python 3.12.10）：`py_compile` 兩檔過。真實網路：`fetch_large_traders_futures_report` 1386 筆；`get_large_traders_for_product('TX')` 3 組（202608／666666／999912）各含兩 trader_type，`FuturesLargeTradersDialog` headless 建構後表格 6 列 9 欄、數值與格式正確（例：所有交易人 202608 前10大買 65,915／淨 +696／佔比 72.1%／全市場 91,453）；`get_cached_...` 首打寫檔、二打命中快取（皆 1386）；`_on_futures_row_double_clicked` 三路徑（TX→開彈窗、MTX→「未單獨提供」訊息、rows 空→「尚未載入」訊息）皆正確；格式函式 202608→2026/08、999912→所有契約、666666→原樣、20260814→2026-08-14 皆正確。**沒有**：用滑鼠實際雙擊（終端機無 Accessibility，走程式碼路徑＋stub 綁定 method 驗證）；沒有建構完整 `TradingNoteWindow` 跑一次 `refresh_futures_tab`（會觸發網路 preload；fetch closure 的回傳 tuple 形狀與 on_done 解包已對齊、大額抓取包在 try/except 內不影響主表）。

## 2026-08-14（續3）：期貨大額交易人未沖銷部位「歷史」自動回補（綁定回補天數）＋趨勢圖
- **動機**：使用者要「自動補、綁定回補天數、並做趨勢圖」。先前只有 openapi 最新一天（`OpenInterestOfLargeTradersFutures` 無日期參數），沒有歷史可畫趨勢。
- **資料源（實測）**：openapi 端點確認**無任何參數、只回最新一天**，無法回補。改用 TAIFEX 網站歷史 CSV 下載端點 `https://www.taifex.com.tw/cht/3/largeTraderFutDown`（POST `queryStartDate`／`queryEndDate`、Big5 編碼、免金鑰、`.venv` 3.12 預設 SSL 可連）。**單次查詢跨度有上限**：90 天可、120 天被擋回 HTML 錯誤頁 → 回補時分段（保守用 60 曆日／塊）。CSV 的「所有契約合計」到期月別是 **`999999`**（跟 openapi 即時端點的 `999912` 不同，別搞混）。
- **改法**：
  - `tradingnote_http.py`：新增 `http_post_text(url, data, encoding, timeout)`（POST 表單→解碼文字，例外包裝同 `http_get_json`）。
  - `tradingnote_history.py`：`_connect` 新增表 `large_traders_history(date, contract, settlement_month, trader_type, contract_name, top5/10_buy/sell, market_oi, PK(date,contract,settlement_month,trader_type))`＋索引；新增 `upsert_large_traders_history`／`get_large_traders_history_date_range`／`get_large_traders_history_series`。`contract` 是大額端點代碼（TX／CD／BRF；股票期貨去尾 F），日期存 ISO。
  - `tradingnote_taifex.py`（**新 import `tradingnote_history`**，無循環）：新增 `fetch_large_traders_history_range(start,end)`（打 CSV、解析成可 upsert 的 tuple）、`_date_chunks`、`backfill_large_traders_history(db_path, target_days, delay_seconds, on_progress)`——冪等/可續跑：以已存最新日「之後」往今天補（forward，資料已最新時 `forward_start>today` 整段跳過不發請求）、只有缺的舊資料超過期望起點 >7 曆日才往前延伸（backward，避免 desired_start 落在非交易日每次無謂重抓），每段再切 ≤60 天塊下載。
  - `tradingnote_gui.py`：啟動時（`auto_check_continuity` 開關內、緊接 `_sync_history_continuity()` 之後）呼叫新的 `_sync_large_traders_history()`——`run_task_in_thread` 背景跑 `backfill_large_traders_history(HISTORY_DB_PATH, backfill_target_days)`，狀態列顯示「期貨大額交易人歷史回補中...」（新增 `self.large_traders_note`，接進 `_update_status_bar`），補到資料後刷新目前選取商品趨勢圖。**趨勢圖**：`_build_futures_lt_panel` 的明細面板改成 `QSplitter(Horizontal)`：左明細表、右新增 `futures_lt_trend_chart`；新增 module 層級 `_populate_large_traders_trend(chart, series)`（畫「所有契約合計・所有交易人」前10大買/賣方未沖銷部位兩條線，比照 `_populate_margin_chart` 直接畫原始口數；用所有契約合計而非近月，避免月換倉斷點）。`_on_futures_row_selected` 選取商品時一併查 `get_large_traders_history_series(HISTORY_DB_PATH, lt_code, 999999, '0')` 畫趨勢。「設定」頁把「回補天數」「每次啟動自動檢測」文案補上「期貨大額交易人歷史」也吃這兩個設定。
- **驗證**（`.venv` 3.12.10）：四檔 `py_compile` 過。真實網路＋暫存 DB：`backfill_large_traders_history(target_days=20)` 首次 1 塊 20,690 列、日期 07-27～08-14；**再跑同 target chunks 的 forward 段回 0 列**（冪等，只發一個空請求）、target 加大到 45 正確往前延伸到 07-01；`get_large_traders_history_series('TX',999999,'0')` 15 筆數值正確。Headless（綁定 method）：選 TX→趨勢圖 2 條線、標題「…近 15 日」、範圍正常、明細表 6 列；選 CDF（→CD）趨勢 2 線、明細 4 列；空歷史 `_populate_large_traders_trend([])` 顯示「尚無歷史…」不 crash。**沒有**：實機啟動跑一次完整自動回補（背景執行緒＋真實 `data/history.db`）；沒有實機滑鼠操作。**注意**：首次啟動 target=120 會抓約 2 塊（~11 萬列）約數秒，與 TWSE 股價同步併發寫 `history.db`（不同表、WAL、timeout=30，無虞）。

## 2026-08-14（續2）：期貨頁改成預設列全部、法人未沖銷部位直接顯示（摘要欄＋常駐面板）、文字搜尋
- **動機**：使用者三點要求——①預設直接呈現全部商品、用搜尋才篩掉不符的；②法人（大額交易人）未沖銷部位「直接顯示」不要只藏在雙擊；③可用文字（中文名）搜尋期貨商品。確認過②要「兩者都要」：主表格加近月摘要欄＋表格下方常駐明細面板。
- **改法（`tradingnote_gui.py` 為主，`tradingnote_taifex.py` 加兩個共用函式）**：
  - **①預設列全部**：`_filter_futures_table` 關鍵字為空時改成全部 `setRowHidden(False)`（原本只留 `DEFAULT_FUTURES_PRODUCTS`）。實測全部約 404 列（374 商品 × 有資料的時段）。
  - **②法人未沖銷直接顯示（兩者都要）**：
    - **主表格摘要欄**：`FUTURES_COLUMNS` 末尾加「大額前10買／大額前10賣／大額前10淨／大額買佔比」四欄；`_paint_futures_row` 用新的 `_large_traders_summary_entry(groups, contract_month)`（優先近月那組、其次所有契約合計、再不然第一組，取「所有交易人」）算摘要，前10淨正綠負紅。
    - **表格下方常駐面板**：`_build_futures_lt_panel`（label＋table，包在 `QSplitter(Vertical)` 裡，表格上、面板下，比照部位頁排版）；`futures_table.itemSelectionChanged` → `_on_futures_row_selected` 點選某列即用 `_populate_large_traders_table` 填該商品完整明細（各到期月份 × 所有交易人／特定法人）。雙擊彈窗 `FuturesLargeTradersDialog` 仍保留（較大檢視），改成跟面板共用 module 層級 `LARGE_TRADERS_TABLE_COLUMNS`／`_populate_large_traders_table`（把原本寫在 dialog 裡的填表邏輯抽出來）。
  - **③文字搜尋**：`tradingnote_taifex.py` 新增 `build_large_traders_name_map(rows)`（`{大額契約代碼: ContractName}`，如 BRF→布蘭特原油期貨、TX→臺股期貨(TX+MTX/4)）與 `group_large_traders_all(rows)`（一次分好 `{大額代碼: groups}`，避免逐商品重掃全表）。GUI `refresh_futures_tab.on_done` 建 `self._futures_lt_by_code`（大額分組索引）與 `self._futures_name_map`（日盤商品代碼→中文名，key 用 `large_traders_code_for_product` 換算）。「標的」欄與搜尋比對字串都吃這份名稱：股票期貨用 ssf 的「簡稱 代號」（台積電 2330）、其餘用中文契約名（布蘭特原油期貨）——所以指數／商品期貨現在也有名字可看、可搜。`_futures_display_name`／`_futures_groups_for_product` 兩個共用小 method 收斂重複邏輯。
- **驗證**（`.venv` 3.12.10）：`py_compile` 兩檔過。綁定 method 的 headless 整合測試（真實 daily／SSF／大額）：關鍵字空時 404 列 0 隱藏（預設全顯示）；TX 列摘要欄 65,915／65,219／+696／72.1%、CDF 列標的「台積電 2330」摘要 3,294／7,656／-4,362／30.1%、BRF 列標的「布蘭特原油期貨」摘要 57／55／+2／98.3%；搜尋「台積電」→CDF＋QFF、「布蘭特」→BRF（中文名搜尋有效）；點選 CDF 面板顯示「CDF 台積電 2330　大額交易人未沖銷部位」4 列（近月＋所有契約 × 兩類）、點選 MTX 面板顯示「未單獨提供」0 列。**沒有**：實機滑鼠點選／雙擊；沒建整個 `TradingNoteWindow`（走 stub 綁定 method＋真實資料，同前）。

## 2026-08-14（續）：期貨頁個股期貨顯示標的名稱、可用股票代號／名稱搜尋、大額支援
- **動機**：使用者反映「個股期貨也要能顯示」。日盤行情端點（`DailyMarketReportFut`）**沒有名稱欄位**，股票期貨只有不具名的契約代碼（如 CDF），使用者看不懂、也只能用代碼搜尋。
- **端點（依使用者給的 openapi 目錄找到）**：`https://openapi.taifex.com.tw/v1/SSFLists`（股票期貨交易標的，320 檔），欄位 `Contract`（CDF）／`StockCode`（2330）／`StockName`（台積電）／`UnderlyingStock`（全名）／`Type`。實測 319/320 個 SSF 代碼有在日盤行情裡（另 1 檔 KAF 當日無行情）。
- **大額端點代碼對照（實測發現）**：股票期貨在「大額交易人未沖銷部位」端點的代碼是**去掉結尾 F**（日盤 CDF → 大額 CD，全 320 檔吻合）；指數／商品期貨（TX、BRF…）沿用原碼。所以先前的大額雙擊對股票期貨查不到，是代碼差一個 F，不是沒資料。
- **改法**：
  - `tradingnote_taifex.py`：新增 `TAIFEX_SSF_LIST_URL`、`fetch_ssf_list()`、`get_cached_ssf_list()`（快取模式同其他期貨函式）、`build_ssf_map(rows)`→`{Contract: {stock_code, stock_name, underlying}}`、`large_traders_code_for_product(product, ssf_map)`（股票期貨去尾 F、其餘原碼）。
  - `tradingnote_gui.py`：新增 `FUTURES_SSF_CACHE_PATH`；`FUTURES_COLUMNS` 在「商品」後插入「標的」欄（欄寬陣列、`_paint_futures_row` 的 values 同步；著色欄從 (3,4) 位移到 (4,5)）；`_paint_futures_row` 用 `self._futures_ssf_map` 填標的「股票名 代號」（非股票期貨顯示 `-`）；`_filter_futures_table` 搜尋比對字串加入股票代號＋名稱；`refresh_futures_tab` 的 `fetch()` 多抓 SSFLists（同樣 try/except 包住、失敗退空 map 不影響主表），回傳 tuple 擴成 4 元素、`on_done` 存 `self._futures_ssf_map`；`_on_futures_row_double_clicked` 改用 `large_traders_code_for_product` 換算大額端點代碼再查。hint 補充可用股票代號／名稱搜尋。
- **驗證**（`.venv` 3.12.10）：`py_compile` 兩檔過。真實資料：`build_ssf_map` 320 檔、CDF→台積電 2330；`large_traders_code_for_product` CDF→CD、TX→TX、BRF→BRF；CDF 經 CD 查到大額 2 組（202608／999912）。綁定 method 的 headless 整合測試（真實 daily／SSF／大額）：CDF 那列「標的」欄顯示「台積電 2330」、行情數值正確；搜尋 `2330`／`台積電`／`CDF`／`TX` 各自篩出預期列（`2330`／`台積電` 命中 CDF＋QFF 兩檔台積電相關期貨）；雙擊 CDF 開出標題「CDF 台積電期貨　大額交易人未沖銷部位（2026-08-14）」的彈窗。**沒有**：實機滑鼠操作；沒有跑完整 `TradingNoteWindow`（同上，走 stub 綁定 method＋真實資料驗證）。

## 2026-08-14：個股／部位詳細資訊新增「法人分別（五細項）累計買賣超」圖；分點暫緩
- **動機**：使用者要在「個股」頁 `StockDetailDialog` 彈窗與「部位紀錄」頁詳細區塊各加兩個功能：①分點資訊（券商分點進出，可選日期、顯示前15名）；②法人分別資金流動（現有只有合併三大類的120日趨勢）。
- **①分點——確認免費資料源拿不到，這次沒做**：
  - FinMind `TaiwanStockTradingDailyReport`（券商分點）用免費 token 直接回 HTTP 400「Your level is free. Please update your user level.」，需付費 Sponsor 方案（跟既有 `tradingnote_finmind.py` docstring 記載的 `TaiwanStockHoldingSharesPer` 同一種 tier 限制）。
  - 依使用者指示改查 TWSE OpenAPI（`https://openapi.twse.com.tw/v1/swagger.json`，共 143 個端點全掃過關鍵字「分點／券商／進出／成交明細／買賣」）：只有 `/brokerService/brokerList`（券商總公司基本資料）、`/opendata/OpenData_BRK02`（券商分公司基本資料）、`/opendata/t187ap20`（各券商每月月計表）、`OpenData_BRK01`（營業員男女統計）等**公司層級**端點，**沒有**任何「個股 × 券商分點買賣超」的資料端點。TWSE 個股分點買賣超（e-service 那類）沒有公開的免費 JSON API。
  - 結論：免費管道確認做不到，等使用者提供付費 FinMind token（並一併補上「設定」頁的 token 輸入欄，見既有缺口）或找到其他來源再實作。
- **②法人分別——已做**：
  - `tradingnote_finmind.py`：新增常數 `INSTITUTIONAL_DETAIL_BUCKETS`（五細項：外資=Foreign_Investor／外資自營商=Foreign_Dealer_Self／投信=Investment_Trust／自營商(自行)=Dealer_self／自營商(避險)=Dealer_Hedging；舊制合併碼 `Dealer` 不納入，遇到只有舊碼的日期該天兩個自營商細項為 0，屬可接受邊角）。新增 `fetch_institutional_investors_detailed_history(ticker, token, lookback_days=120)`：資料來源／區間跟既有 `fetch_institutional_investors_history`（合併三大類）完全相同、走 `_fetch_dataset` 同一筆快取（lookback 120），只是不合併、五細項各自一條逐日淨買賣超序列；回傳 shape 跟三大類版本一致（`{"dates", "series"}`），累積由 GUI 端計算。接進 `POSITION_DETAIL_FIELDS`（插在 `institutional_history` 之後）與 `fetch_position_detail`（多這張圖**不會多一次 API**，同一 ticker 的三大類趨勢與五細項命中同一筆快取）。
  - `tradingnote_gui.py`：新增 module 層級 `_populate_institutional_detail_chart(chart, detail_history)`，畫法完全比照既有 `_populate_flow_chart`（逐日淨額 running sum 成累計曲線、加零軸虛線參考線、用算好的資料範圍 `setXRange`/`setYRange` 避開隱藏分頁 `enableAutoRange()` 陷阱），差別只是五條線五種顏色、標題「法人分別累計買賣超」。`_render_detail_block` 簽章在 `flow_chart` 後插入 `institutional_detail_chart` 參數、body 在 `_populate_flow_chart` 後呼叫新函式（用 `data.get("institutional_detail_history")`，舊快取缺 key 時空白不 crash，比照 `price_history` 慣例）。`StockDetailDialog._build_full_detail_widgets` 與 `TradingNoteWindow._build_position_detail_section` 各新增一個 `pg.PlotWidget`（`full_detail_institutional_detail_chart`／`position_institutional_detail_chart`）＋在「三大法人」分頁後 `addTab` 一個「法人分別」；四處 `_render_detail_block` 呼叫（StockDetailDialog 三處：cached／done／error；部位頁 `_render_position_detail` 一處）與三處清空圖表（`_on_position_row_selected`／`_load_position_detail` else／`_on_position_detail_error`）同步補上新 widget。**注意**：`_render_detail_block` 呼叫與清空圖表區塊在不同 method 裡縮排不同（12 空格 vs 16／8 空格），批次取代時要逐一確認每一處都補到，本次改動就踩過一次「replace_all 只換到同縮排的、漏掉不同縮排的那處」。
- **驗證**（專案 `.venv` Python 3.12.10，非系統 3.14）：`py_compile` 兩個改動檔過。Headless（`QT_QPA_PLATFORM=offscreen`）真實網路對 2330：`fetch_institutional_investors_detailed_history` 回傳 5 條 series（外資最新三日約 +3.5M/+2.6M/+4.0M 股，數量級合理）；`fetch_position_detail` 含 `institutional_detail_history` 且非 None。`_render_detail_block` 用真實 `fetch_position_detail` 結果實際渲染六張圖無例外：法人分別圖 5 條曲線、x/y range 非退化、標題正確；回歸確認三大類圖仍 3 條；刪掉 `institutional_detail_history` key 模擬舊快取，`_populate_institutional_detail_chart` 收到 None 不 crash。`StockDetailDialog` 建構後 `full_detail_tabs` 6 頁順序正確（歷史股價／三大法人／法人分別／融資融券／VPT／MFI）。**沒有**：用真實付費 token 測分點（沒有 token）；沒有用滑鼠實際點分頁切換（終端機無 Accessibility，比照歷次改動走程式碼路徑驗證）；沒有建構完整 `TradingNoteWindow` 選部位跑一次（會觸發網路 preload／背景執行緒，部位頁與個股頁共用同一份 `_render_detail_block`，已由 render 測試涵蓋）。**目前沒有 FinMind token**（`data/settings.json` 不存在），全走匿名免費額度。

## 2026-08-13：產業成分股彈窗新增近日量／均量／本益比
- **動機**：使用者要求「泡泡圖點擊顯示的群組類股要顯示近日成交量以及均量、本益比，以及有在快取內的資料」——即點擊「資金流向分析」頁產業泡泡（或資金動向清單）彈出的 `IndustryTopStocksDialog`，明確要求只用本地快取（`daily_prices`／`valuation_history`），不額外打 API，跟這個彈窗原本「純本地資料」的原則一致。
- **改法**：
  - `tradingnote_history.py`：`get_industry_top_stocks_range(db_path, snapshot, industry, days, top_n=30, volume_avg_days=5)` 新增 `volume_avg_days` 參數（預設值跟既有「個股量比異常清單」`compute_volume_ratio_outliers` 的 `avg_days` 預設一致）。`daily_prices` 查詢加入 `volume` 欄位；新增第二個查詢抓該產業所有 ticker 在 `valuation_history` 的 `per`（`date DESC` 排序，比照 `compute_valuation_flow` 的「第一次出現即最新」寫法）。回傳的 dict 新增三個 key：`today_volume`（直接取自 snapshot）、`avg_volume`（近 `volume_avg_days` 天 `daily_prices.volume` 簡單平均，沒歷史則 `None`）、`per`（該股最新一筆本益比，沒資料則 `None`）。均量／本益比的天數語意跟 `days`（排序用的累積成交金額區間）無關，固定用 `volume_avg_days`。
  - `tradingnote_gui.py`：`IndustryTopStocksDialog` 表格從 5 欄擴到 8 欄，新增「近日量(張)」「均量(張)」「本益比」（股→張換算 `/1000`，寫法比照既有「個股量比異常清單」的 `today_volume(張)` 欄；本益比缺資料顯示 `N/A`，跟既有 FinMind 本益比顯示慣例一致，均量缺資料顯示 `-`）。
- **已驗證**：`python3 -m py_compile` 兩個改動檔案皆過。Headless 用真實 `data/history.db`／`data/price_cache.json` 呼叫 `get_industry_top_stocks_range`（電子零組件業，210 檔中前10大成分股），10 筆全部拿到非 None 的 `per`／`avg_volume`；抽查 2327（國巨）：`per=47.40` 對照 `valuation_history` 該股最新一筆（`date=2026-08-13, per=47.4`）吻合；`avg_volume=54329134.2` 手算近5日 `daily_prices.volume`（56066841/81650622/36354305/44277453/53296450）平均值吻合。GUI 對話框 headless（`QT_QPA_PLATFORM=offscreen`）實際 instantiate，確認 8 欄標題與數值格式（千分位張數、本益比小數兩位）正確顯示、無例外。

## 2026-08-12：泡泡圖「估值」模式改成「最新 PER/PBR」，拿掉整套歷史回補機制
- **動機**：使用者反映「泡泡圖看起來沒有覆蓋全部族群，找問題」。追查後發現上一輪（2026-08-11 續③）在這台機器背景跑的全市場 TWSE 估值回補（獨立腳本，~7 小時）雖然回報「done: 1094/1094」沒有任何錯誤，但實際查 `data/history.db` 只有 **44 檔**真的補到 `MIN_VALUATION_HISTORY_POINTS`（20 天）以上，其餘幾乎都只有個位數天數。根因：`fetch_twse_valuation_month` 把「連線逾時／中斷」（`PriceFetchError`）跟「伺服器明確答覆查無資料」（`stat != OK`）一視同仁，都回傳 `[]`——在長時間、大量請求下 TWSE 端點對這個連線出現間歇性逾時，導致大量股票被誤判為「本來就沒資料」，回補進度顯示正常但實際資料是空的。當時先加了重試（2次、1.5秒間隔）試圖緩解，重跑一次仍然很慢且再次於背景中途無聲消失（同一個對話環境背景行程壽命限制，非本次重點）。
  同一輪對話也評估了「改用 EPS／財報資料自行計算 PER/PBR」的可能性（使用者兩次提出）：實測 TWSE 開放資料的財報端點（`t187ap14_L`）一樣只回「最新一季」、不支援歷史查詢，且當季資料本身還沒收齊（Q2 2026 當下只有 435/1083 檔申報）；MOPS 的歷史財報批次查詢端點（`ajax_t163sb04`）對程式化請求直接回 WAF 阻擋頁。結論：沒有可行的自算路徑，用 EPS 重建 PER 只會疊加額外的計算誤差風險，沒有解決任何問題。
  也試了使用者提供的 `BWIBBU_d` 端點：實測後確認只是 `BWIBBU_ALL` 的同義端點（同一天、同樣的 1083 檔資料，只是日期格式與少數欄位不同），不是新的資料源，沒有加入。
  最後使用者直接要求改變設計方向：「估值泡泡圖只看最新本益比，配合近5/20天流入資金去做計算」——放棄「自身歷史百分位」，改成完全不需要深度歷史的設計。
- **改法**：
  - `tradingnote_history.py`：`compute_valuation_flow(db_path, snapshot, short_days=5, long_days=20, metric="per")`（原本簽章是 `avg_days=5, metric`）整個重寫：X 不再算百分位，改成每檔股票 `valuation_history` 裡「最新一筆」（`date DESC` 排序取第一筆）；Y 改成「近 `short_days` 日均成交金額 ÷ 近 `long_days` 日均成交金額」（原本是「今日單日 ÷ N 日均額」，換成兩段均額之比對單日爆量雜訊更不敏感）。彙總到產業層級時，X 從「成交金額加權平均」改成**成交金額加權中位數**（新增 `_weighted_median(pairs)` 共用函式）——這是實測抓出來的第二個問題：少數本益比被推到數百甚至數千倍的極端個股（例如稅後淨利趨近於零的公司），只要當天成交金額不算太小，加權平均就會被拉爆到脫離現實（半導體業原本算出 68.94，換成中位數後是 32.00，跟台積電當天真實 PER 完全吻合）。`IndustryValuationFlow.valuation_percentile` 欄位改名 `latest_valuation`。**整批刪除**不再有用途的深度回補機制：`TWSE_VALUATION_HISTORY_URL`、`_roc_dotted_date_to_iso`、`fetch_twse_valuation_month`、`get_ticker_valuation_day_counts`、`backfill_twse_valuation_history`、常數 `MIN_VALUATION_HISTORY_POINTS`。保留 `upsert_valuation_history`／`record_valuation_snapshot`（「最新一筆」資料靠這兩個逐日累積，仍然需要）。
  - `tradingnote_finmind.py`：**整批刪除** `fetch_valuation_history`、`backfill_tpex_valuation_history_via_finmind`（連帶移除對 `get_ticker_valuation_day_counts`／`upsert_valuation_history` 的 import，這個檔案不再需要它們）。
  - `tradingnote_gui.py`：**整批刪除** `run_twse_valuation_backfill_in_thread`、`run_tpex_valuation_backfill_in_thread`、`_sync_valuation_history_continuity`、`_start_tpex_valuation_sync`、對應的 `self.valuation_continuity_note`／`self._valuation_sync_timer`／`self._valuation_sync_tpex_timer` 狀態、狀態列組字串裡的 `valuation_note`、`__init__` 啟動流程裡呼叫 `_sync_valuation_history_continuity()` 那一行、對應的 import。`populate_flow_chart` 的 `mode="valuation"` 分支改用固定 `short_days=5, long_days=20`（不再吃外層 `avg_days`／「流向區間」選單），X 軸參考線改成「所有產業目前值的中位數」（`statistics.median`，新增 `import statistics`）取代原本固定的 `50`（百分位才有意義的刻度，原始數值沒有）。「設定」頁原本說明「估值歷史自動回補」的提示文字改寫成「不需要回補、只看最新一筆」。
- **驗證**：`ast.parse` 三個改動檔案全過；headless（`QT_QPA_PLATFORM=offscreen`）用真實 `data/history.db` 的最新一日 snapshot 實際呼叫 `compute_valuation_flow`／`populate_flow_chart`：PER 模式覆蓋 **34/35 個產業**（唯一被排除的是臺灣存託憑證，沒有 PER 資料，合理，不是 bug）；PBR 模式、momentum 模式一樣正常畫出、無例外；中位數修正前後對照確認半導體業從失真的 68.94 修正為與台積電實際 PER 吻合的 32.00。
- **後續影響**：上一輪（2026-08-11 續③）背景在跑的全市場 TWSE 深度回補（獨立腳本）已經確認自然中止（`ps aux` 查無行程，同一個環境限制），且已經沒有必要，**不再重啟**。累積在 `data/history.db` 裡那 44 檔的深度歷史資料不會被清掉，只是目前沒有任何程式碼會用到它，純粹佔用空間，之後如果有別的功能（例如個股 PER 走勢圖）想用可以直接撿現成的。

## 2026-08-11（續③）：估值歷史回補改成自動、TPEX 改用 FinMind 補
- **動機**：使用者測試上一則 change log 加的「回補本益比／淨值比歷史（上市）」按鈕（背景跑了一段真的對 `data/history.db` 執行），確認 TWSE 免費端點可用；接著要求「不要按鈕，本身程式應該要能自動補入，也利用 FinMind 提供回補不足資料」——①回補不該要使用者手動點按鈕；②TPEX 沒有免費歷史端點的缺口要用 FinMind 補上，而不是永遠只能逐日累積。
- **改法**：
  - `tradingnote_history.py`：新增 `get_ticker_valuation_day_counts(db_path, tickers, metric, market)`（回傳 `{ticker: 有效天數}`，只算 metric 不是 NULL 的列，機制比照既有 `get_ticker_history_day_counts`），`backfill_twse_valuation_history` 原本的內嵌 SQL 改呼叫這個共用函式（行為不變，純重構讓 TPEX 那邊能重用）。
  - `tradingnote_finmind.py`：新增 `fetch_valuation_history(ticker, token, lookback_days)`（跟 `fetch_valuation` 只取最新一筆不同，這裡回傳 `TaiwanStockPER` 整段 lookback 期間的每日資料）；新增 `backfill_tpex_valuation_history_via_finmind(db_path, token, target_days, delay_seconds, on_progress)`，逐檔呼叫、額度感知（`get_call_count() >= FINMIND_HOURLY_LIMIT` 提早停止回傳 `stopped_reason="quota_exhausted"`）、可安全中斷重跑，機制完全比照既有的 `backfill_tpex_history_via_finmind`（TPEX 價格回補），只是寫入目標換成 `valuation_history`、「已達標」判斷換成 `get_ticker_valuation_day_counts`（用「本益比不是 NULL 的天數」而非「有資料的天數」，否則永遠算不出本益比的虧損公司會被每次都重打）。
  - `tradingnote_gui.py`：**刪除** `ValuationBackfillDialog` class、`open_valuation_backfill_dialog` method、「設定」頁的按鈕（改成純說明文字，講清楚現在是自動的、共用「每次啟動自動檢測」開關）。新增 `run_tpex_valuation_backfill_in_thread`（機制比照既有 `run_tpex_finmind_backfill_in_thread`）。新增兩個方法比照既有 `_sync_history_continuity`（TWSE 價格連續性自動同步）同一套「開機時background跑、狀態列顯示進度、已補足就幾乎瞬間完成不留痕跡」的設計：`_sync_valuation_history_continuity`（TWSE 估值，跑完或失敗都會接著呼叫）→ `_start_tpex_valuation_sync`（TPEX 估值，沒有 `finmind_token` 就靜靜 return，不彈窗）。兩者共用新的 `self.valuation_continuity_note` 狀態列訊息變數（`_update_status_bar` 新增這一段），跟既有 `self.continuity_note`（TWSE 價格）並存、互不干擾。`TradingNoteWindow.__init__` 裡 `if self.settings.get("auto_check_continuity", True):` 區塊新增一行呼叫 `_sync_valuation_history_continuity()`（緊接在既有 `_sync_history_continuity()` 之後）。
- **驗證**：`python3 -m py_compile` 四個改動檔案全過。Headless（`QT_QPA_PLATFORM=offscreen`）：monkeypatch `get_industry_directory` 限縮到 2 檔 TWSE（隔離用暫存 DB，不影響真實 `data/history.db`）建構 `TradingNoteWindow`，確認建構後 `_valuation_sync_timer` 立刻非 None（背景執行緒已啟動）；等待後確認 TWSE 那 2 檔跑完自動觸發 `_start_tpex_valuation_sync`，用真實 `finmind_token`（`data/settings.json` 裡設定的）對 TPEX 實際打 FinMind（測試時 monkeypatch 沒有涵蓋 `tradingnote_finmind` 模組內部自己 import 的 `get_industry_directory`，所以這段意外對全部 890 檔 TPEX 清單跑了一小段——寫入目標仍是隔離的暫存 DB，不是真實資料庫，只是額外消耗了約 12 次真實 FinMind 額度，非預期但無害）；狀態列文字正確顯示「本益比歷史回補中（上櫃）... 12/890 檔」，證實 TWSE→TPEX 串接、狀態列更新、真實 FinMind 呼叫全部正常運作。**沒有**：真的補完全市場（案例見下方「插曲」）。
- **插曲：對話環境的背景行程不保證撐過數小時**。前一則 change log 用獨立腳本（非透過 App）對真實 `data/history.db` 背景執行完整 TWSE 回補（1094 檔，預估 3～5 小時），跑到 51/1094 檔（約 14 分鐘）後**無聲中斷**——沒有錯誤訊息、沒有完成通知，工作階段的背景任務追蹤裡也一併消失（連同監看它的 Monitor 一起），懷疑是這個對話環境本身對背景行程有隱性的存活限制，不是程式或網路的問題。已重新啟動同一份獨立腳本接續（`backfill_twse_valuation_history` 本身冪等，已達標的 51 檔會被跳過，不會重工）。這個插曲間接印證了使用者這次「自動補、不要按鈕」的要求是對的方向——**真正可靠的長期回補管道是使用者實際打開 TradingNote App 的期間**（`_sync_valuation_history_continuity`，可跨執行階段累積接續），而不是依賴這次對話環境裡的臨時背景腳本。
- **刻意留白／已知限制**：①TPEX 額度換算：全市場約890檔、FinMind 免費額度 600次/小時，即使全部額度都給這個功能用，理論上也要至少 2 次額度重置（約 2 小時以上）才補得完，且額度同時被「個股」頁查詢等其他功能共用，實際會更久；②沒有另外做「TWSE／TPEX 兩段回補同時進行」的並行化，目前是 TWSE 跑完（或失敗）才開始 TPEX，兩者都用同一顆 `backfill_target_days` 設定值，不能individually分開設定回補天數；③沒有在 UI 上顯示「距離上次完整回補過了多久」之類的統計，使用者只能從狀態列的即時進度或「資金流向分析」頁泡泡圖「估值」模式能顯示幾個產業間接感受進度。

## 2026-08-11（續②）：資金流向分析頁泡泡圖新增「估值」模式（PER/PBR 百分位 × 資金流入強度）
- **動機**：使用者要求「泡泡圖新增選項：X＝本益比或股價淨值比在自身歷史中的百分位，Y＝近期資金淨流入強度。找的是左上角：資金開始進、但價格位階還沒推高的族群」。原本泡泡圖（`populate_flow_chart`／`compute_industry_flow`）X／Y 軸固定是「N 日累積漲跌%」與「量比」，沒有估值面向。這次先實測了幾個候選資料源才動手：TWSE 的 `BWIBBU_ALL` 官方端點測出來不管 `date` 參數填什麼都只回今天資料（沒有免費的全市場歷史 bulk 端點）；改測 TWSE 的個股逐月端點（`/rwd/zh/afterTrading/BWIBBU?stockNo=X&date=YYYYMM`）證實可用、免費、無 FinMind 額度限制，但一次只回一檔一個月；TPEX 完全沒有免費歷史端點（跟價格資料當初的處境一樣）。基於這個限制決定了下面的分層設計。
- **改法**：
  - `tradingnote_history.py`：新表 `valuation_history(date, ticker, market, per, pbr, dividend_yield)` + `(ticker, date DESC)` 索引，寫在 `_connect` 裡（跟 `daily_prices` 同一個 DB 檔）。`upsert_valuation_history`／`record_valuation_snapshot`（逐日累積，機制比照 `record_snapshot`）。新增 `_roc_dotted_date_to_iso`（解析「114年06月02日」格式）、`fetch_twse_valuation_month(ticker, month_anchor)`（呼叫上述 TWSE 逐月端點）、`backfill_twse_valuation_history(db_path, tickers, target_days, delay_seconds, on_progress)`（逐檔迴圈，`months_needed = target_days // 18 + 2`，已達標的股票直接跳過不重打，可安全中斷重跑，機制比照 `backfill_twse_history`／`backfill_tpex_history_via_finmind`）。新增 `MIN_VALUATION_HISTORY_POINTS = 20`（百分位計算的最低歷史筆數門檻）。新增 `IndustryValuationFlow` dataclass 與 `compute_valuation_flow(db_path, snapshot, avg_days, metric)`：X＝該股 metric（PER 或 PBR）最新值在自己 `valuation_history` 全部歷史中的排名百分位（`sum(v<=latest)/len(history)*100`），用今日成交金額加權平均彙總到產業層級；Y＝今日成交金額 ÷ 近 avg_days 日均額（`compute_industry_flow` 的 `volume_ratio` 同精神，改用金額）；兩者都要求同一檔股票的歷史資料足夠（`MIN_VALUATION_HISTORY_POINTS`／`min_history_days`）才會被納入，資料不足的產業回傳 None 由呼叫端過濾（跟 `compute_industry_flow` 的既有原則一致）。
  - `tradingnote_core.py`：新增 `TWSE_VALUATION_URL`（`BWIBBU_ALL`，openapi）與 `fetch_twse_valuation_all()`，回傳今日全上市股票 `{ticker: {"per":,"pbr":,"dividend_yield":}}`，一次呼叫拿全市場（跟既有 `fetch_tpex_valuation_all()` 同精神），免費不吃 FinMind 額度。
  - `tradingnote_gui.py`：
    - 匯入新函式；`_record_valuation_snapshot_best_effort()`（新函式）在背景執行緒呼叫 `fetch_twse_valuation_all()`／`fetch_tpex_valuation_all()` 各一次並 `record_valuation_snapshot` 寫入，包在寬鬆的 `except Exception`（不是專案慣例的窄範圍例外，這裡刻意放寬——輔助性的逐日累積動作，任何失敗都不該讓啟動或「重新整理」流程跟著失敗）。接進 `run_startup_preload_in_thread`／`run_refresh_in_thread`，緊接在既有 `record_snapshot(...)` 呼叫之後。
    - `populate_flow_chart` 新增 `mode="momentum"|"valuation"` 與 `valuation_metric="per"|"pbr"` 參數：`mode="valuation"` 時改呼叫 `compute_valuation_flow`，X／Y 軸改抓 `valuation_percentile`／`money_flow_ratio`，軸標籤／標題／參考線（x=50 百分位中位、y=1 流入強度基準）跟著換；額外在左上角畫一個「◤ 資金流入、估值仍便宜」文字註記標出目標象限。泡泡大小／點擊互動／縮放限制邏輯不變（改成用 `xs_of`/`ys_of` 兩個小 lambda 抽象 X／Y 來源，兩種模式共用同一段繪圖迴圈，不重複寫）。
    - 「資金流向分析」頁工具列新增「泡泡圖模式」（動能／估值）與 PER/PBR 兩個 `QComboBox`，切換模式時 `_on_flow_bubble_mode_changed` 控制 PER/PBR 選單顯示/隱藏並重繪；`refresh_flow_tab` 把兩個下拉選單的 `currentData()` 傳給 `populate_flow_chart`。
    - 新增 `run_twse_valuation_backfill_in_thread`／`ValuationBackfillDialog`（機制比照 `run_tpex_finmind_backfill_in_thread`／`TpexBackfillDialog`，但沒有「額度用完」這種提早停止情況，純粹是免費端點跑比較久；對話框允許使用者提前關閉、背景仍會跑完，因為 `QTimer` 的 parent 是主視窗一路存活的 dialog，不會因為 `accept()` 就被銷毀）、`TradingNoteWindow.open_valuation_backfill_dialog`（取 `get_industry_directory` 篩 `market=="TWSE"` 的 ticker 清單）；「設定」分頁新增「回補本益比／淨值比歷史（上市）」按鈕＋說明文字。
- **驗證**：`/opt/homebrew/bin/python3.12 -m py_compile`（`tradingnote_core.py`／`tradingnote_history.py`／`tradingnote_gui.py`）全過。真實網路：`fetch_twse_valuation_all()` 抓到 1083 檔上市、`fetch_tpex_valuation_all()` 抓到 889 檔上櫃，寫進真實 `data/history.db`（`valuation_history` 這個新表的第一批資料，共 1972 列——這是正常的正式行為，不是測試殘留，之後每天啟動/重新整理會自動疊加）；`fetch_twse_valuation_month("2330", 本月)` 正確拿到 6 筆日資料（PER 約 32、跟同一天 `fetch_valuation` 查到的數字一致）。臨時複製一份 `data/history.db` 到暫存路徑（不影響真實檔案）上測試：`backfill_twse_valuation_history(["2330","2454"], target_days=40)` 實測補到 70 筆／檔，第二次重跑正確跳過（`newly_fetched=0`，確認可安全中斷重跑）；手動灌合成資料驗證百分位公式——兩檔股票同產業、今日成交金額相同，一檔今天是自己歷史最低點（百分位≈3.33%）、一檔今天是自己歷史最高點（百分位=100%），`compute_valuation_flow` 算出的加權平均（51.67%）跟手算一致。Headless GUI（`QT_QPA_PLATFORM=offscreen`）：`populate_flow_chart` 在①valuation 模式有資料、②valuation 模式 PBR 無資料（正確顯示「資料不足」不 crash）、③momentum 模式（回歸測試）、④真實資料庫尚無足夠估值歷史（正確顯示「資料不足」不 crash）四種情況下都正確渲染；`TradingNoteWindow` 建構後 `flow_bubble_mode_combo`／`flow_valuation_metric_combo` 存在，切換模式下拉選單正確控制 PER/PBR 選單的 `isHidden()`／`isVisible()` 狀態（含 `win.show()` 後的真實可見性驗證）；`_record_valuation_snapshot_best_effort()` 在兩個 fetch 函式都故意拋例外時確認不會把例外往外傳。
- **刻意留白／已知限制**：①沒有真的跑完整個上市市場（約1000檔）的回補——只用 2 檔驗證管線正確性，全市場回補要使用者自己在「設定」頁按按鈕，背景跑數十分鐘（免費、無 FinMind 額度風險，純粹時間成本）；②TPEX 沒有免費估值歷史端點，短期內以 TPEX 股票為主的產業在「估值」模式會顯示「資料不足」被過濾掉，只能靠逐日累積，累積速度取決於使用者多常開程式；③累積到 `MIN_VALUATION_HISTORY_POINTS=20` 天以前，即使是 TWSE 產業也會顯示「資料不足」，這是刻意的資料品質門檻，不是 bug；④百分位視窗目前是「全部已累積的歷史」（不像 `avg_days` 那樣有獨立可調參數），資料累積越久、百分位的「自身歷史」涵蓋範圍就越長，這是刻意選擇（沒有另外設一個回補天數以外的設定項），如果之後想要固定滾動視窗（例如只看近1年），要另外加邏輯限制查詢日期範圍。

## 2026-08-11（續）：「部位紀錄」頁詳細資訊區塊也改用分頁（QTabWidget）
- **動機**：使用者接著要求「部位紀錄的個股也要修改」——上一則 change log 只改了「個股」頁 `StockDetailDialog` 彈窗，「部位紀錄」頁 `_build_position_detail_section`（嵌在頁面裡，不是彈窗）當時仍是 `QScrollArea` 疊五張圖捲動瀏覽，這次補上同樣的分頁化。
- **改法**：只動 `TradingNoteWindow._build_position_detail_section`（`tradingnote_gui.py`）。拿掉 `QScrollArea`／`content` 包裝，`position_detail_label` 直接加進 `outer_layout`（固定顯示在上方），五張 `pg.PlotWidget`（`position_price_chart`／`position_flow_chart`／`position_margin_chart`／`position_vpt_chart`／`position_mfi_chart`）改用區域變數 `position_detail_tabs`（`QTabWidget`）依序 `addTab`（歷史股價／三大法人／融資融券／VPT／MFI），`setMinimumHeight` 從 200 調到 320。`_render_detail_block`／`_populate_*_chart`／`_on_position_row_selected`／`_load_position_detail`／`_on_position_detail_error` 完全沒動——這些函式只認得傳入的 widget 參數，不管外層容器是什麼；`enableAutoRange()` 陷阱也已經在上一則 change log 修過（`_populate_flow_chart`／`_populate_margin_chart` 兩處共用同一組函式），這次不用重複修。
- **驗證**：`python3 -m py_compile`（`/opt/homebrew/bin/python3.12`）通過。Headless GUI 實機驗證（`QT_QPA_PLATFORM=offscreen`，真實 `data/positions.json`，選取第一筆部位 2330）：從 `win.position_price_chart` 往上找父層 widget 確認巢狀 `QTabWidget` 正確建立、5 個分頁標題順序正確；五張圖（含 flow／margin 這兩張初始隱藏分頁）`getViewBox().viewRange()` 皆為正常非退化值；`position_detail_label` 正確顯示族群／概念股／FinMind 文字摘要；測試前後比對 `data/positions.json` 內容未被覆寫。**沒有**：真的用滑鼠點分頁籤切換驗證畫面（同前幾次改動，這台機器沒有 Accessibility 權限）。

## 2026-08-11：`StockDetailDialog` 完整籌碼面資訊改用分頁（QTabWidget）取代捲動（QScrollArea）
- **動機**：使用者要求「不用要捲動 改成在上面 以分頁形式選擇」——原本「顯示完整籌碼面資訊」按鈕展開後，五張圖（歷史股價／三大法人／融資融券／VPT／MFI）疊在 `QScrollArea` 裡要捲動才看得到全部，改成上方分頁選單切換，一次只顯示一張圖。
- **改法**：只動 `StockDetailDialog._build_full_detail_widgets`（`tradingnote_gui.py`）。文字摘要 `full_detail_label` 固定顯示在按鈕下方（不放進分頁），五張 `pg.PlotWidget` 改用 `QTabWidget.addTab(chart, 標題)` 掛進去，拿掉原本的 `QScrollArea`／`content` 包裝；圖表 `setMinimumHeight` 從 200 調到 320（一次只顯示一張，可以給更多高度），對話框預設大小從 `resize(700, 900)` 縮成 `resize(700, 620)`。`_render_detail_block` 呼叫端與簽名完全沒動——它只認得傳進來的 widget 參數，不管外層容器是 `QScrollArea` 還是 `QTabWidget`。「部位紀錄」頁的 `_build_position_detail_section` 這次**沒有**跟著改，仍是 `QScrollArea` 疊圖（使用者這次的要求聚焦在「個股」頁彈窗，見上一輪對話），兩處呈現方式暫時不一致，之後如果也要分頁化要另外處理。
  - **順手修的既有隱患**：`_populate_flow_chart`／`_populate_margin_chart` 原本收尾呼叫 `chart.enableAutoRange()`（三大法人／融資融券兩張圖），跟 2026-08-10 那則 change log 修掉的 `QScrollArea` 陷阱是同一個成因——widget 還沒有真正版面尺寸（此處是「目前沒被切到的 `QTabWidget` 分頁，被隱藏」）時，`enableAutoRange()` 算出來的範圍不可靠。分頁化之後這兩張圖幾乎每次首次渲染都會踩到（歷史股價分頁預設最先顯示，法人／融資融券分頁是隱藏的），改成跟 `_populate_price_chart`／`_populate_vpt_chart`／`_populate_mfi_chart` 同一招，用算好的資料範圍直接 `setXRange`/`setYRange`。
- **驗證**：`python3 -m py_compile`（`/opt/homebrew/bin/python3.12`）通過。Headless GUI 實機驗證（`QT_QPA_PLATFORM=offscreen`，真實 FinMind token，對 2330）：按下「顯示完整籌碼面資訊」後，`full_detail_tabs.count()==5`、分頁標題順序正確（歷史股價／三大法人／融資融券／VPT／MFI）；用 `chart.getPlotItem().getViewBox().viewRange()` 逐一檢查五張圖（含 flow／margin 這兩張此時是隱藏分頁）的 X/Y range，皆為正常數值（例如 flow 的 Y range 落在實際買賣超金額量級，不是退化成 ±1 附近）。**沒有**：真的用滑鼠點分頁籤切換驗證畫面（這台機器終端機沒有 Accessibility 權限，跟先前幾次改動一樣走程式碼路徑＋數值驗證，不是點擊模擬）；沒有動「部位紀錄」頁的 `QScrollArea` 版本，也沒有回歸測試它。
- **刻意留白／已知限制**：「部位紀錄」頁詳細資訊區塊當時維持 `QScrollArea` 疊圖，沒有跟著改成分頁——已在下一則 change log 補上。

## 2026-08-10（續）：詳細資訊區塊新增「歷史股價」趨勢圖
- **動機**：使用者要求「詳細資訊新增一個歷史股價資訊圖」——「部位紀錄」頁跟「個股」頁按鈕（見下一則change log）共用的詳細資訊區塊，原本只有三大法人／融資融券／VPT／MFI 四張圖，都是「跟股價連動的衍生指標」，沒有股價本身的走勢圖可以對照。
- **改法**：
  - `tradingnote_finmind.py`：`fetch_position_detail()` 新增 `"price_history"` 欄位，直接沿用既有的 `fetch_stock_price_history(ticker, token, lookback_days)`（原本只給 `backfill_tpex_history_via_finmind()` 用，回傳 `[{"date":,"close":,"change_pct":,"volume":,"trading_value":}, ...]`，上市櫃通用），這次呼叫用 `lookback_days=120`，跟三大法人／融資融券兩張圖同一個窗口，時間軸大致對得上方便比對；`POSITION_DETAIL_FIELDS` 加上這個 key。
  - `tradingnote_gui.py`：新增模組層級函式 `_populate_price_chart(chart, price_history)`（緊接在 `_populate_flow_chart` 前面），只畫收盤價一條線，跟 `_populate_vpt_chart` 同一招用算好的資料範圍直接 `setXRange`/`setYRange`（不用 `chart.enableAutoRange()`），避開兩者共同會遇到的「widget 還在 `QScrollArea` 捲軸外、還沒有真正版面尺寸時算出來的自動範圍不可靠」陷阱（見 2026-08-10 首則 change log）。`_render_detail_block` 簽名新增 `price_chart` 參數（插在 `label` 之後、`flow_chart` 之前，畫在最前面），`TradingNoteWindow._build_position_detail_section` 新增 `self.position_price_chart`（插在 `position_flow_chart` 之前），`StockDetailDialog._build_full_detail_widgets` 同步新增 `self.full_detail_price_chart`；所有呼叫 `_render_detail_block`／清空四張圖表的地方（`_on_position_row_selected`／`_load_position_detail`／`_on_position_detail_error`／`StockDetailDialog` 對應三處）都同步補上這張新圖。
  - **舊快取相容性**：`price_history` 是新欄位，改動前存進 `data/position_detail_cache.json` 的舊記錄不會有這個 key；`_render_detail_block` 用 `data.get("price_history")`（不是 `data["price_history"]`）取值，跟既有 `vpt_mfi_history` 同一個處理方式，讀到舊快取時價格圖直接顯示空白，不會拋 `KeyError`。
- **驗證**：`python3 -m py_compile`／`import` 兩個改動檔案皆過；逐一檢查四處 `_render_detail_block(...)` 呼叫的參數個數跟新簽名對得上（寫了一段小腳本 regex 掃過，不是肉眼看）。Headless GUI 實機驗證（`QT_QPA_PLATFORM=offscreen`，真實 FinMind token，對 2330）：①`StockDetailDialog` 按下「顯示完整籌碼面資訊」，五張圖（價格1條／三大法人3條／融資融券2條／VPT1條／MFI1條）都正確畫出資料；②`TradingNoteWindow` 選取部位同樣正確顯示五張圖，`data/positions.json` 未被覆寫；③手動建構一個沒有 `price_history` key 的假 dict（模擬這次改動前存的舊快取）直接呼叫 `_render_detail_block`，確認不會拋例外、價格圖正確保持空白，其餘四張圖照常顯示。

## 2026-08-10（續）：「個股」頁彈窗新增「顯示完整籌碼面資訊」按鈕，跟「部位紀錄」頁共用同一份畫面邏輯
- **動機**：使用者要求「個股搜尋模組，點擊後產生的視窗，加按鈕，使用後顯示與部位紀錄相同的詳細資訊」——「個股」頁 `StockDetailDialog`（雙擊股票彈出的視窗）原本只有本益比／殖利率／股價淨值比＋三大法人最新一天買賣超，「部位紀錄」頁選取部位則有六項資料＋四張趨勢圖（見 2026-08-08／2026-08-09 change log），這兩處資料量不一致；`StockDetailDialog` 涵蓋全市場約1700檔（「個股」頁清單），若每次雙擊都自動查六項資料會無謂燒 FinMind 額度，所以做成「按鈕，要看才查」而不是自動顯示。
- **設計選擇**：不是另外寫一份畫面邏輯，而是把「部位紀錄」頁既有的 `TradingNoteWindow._render_position_detail`／`_populate_position_flow_chart`／`_populate_position_margin_chart`／`_populate_position_vpt_chart`／`_populate_position_mfi_chart` 這五個 method 抽成模組層級函式（不吃 `self`，改吃明確傳入的 label／圖表 widget 參數），兩處呼叫端（`TradingNoteWindow` 本身、`StockDetailDialog`）都改呼叫同一組函式。快取也直接共用既有的 `data/position_detail_cache.json`（`tradingnote_finmind.fetch_position_detail`／`load_position_detail_cache`／`save_position_detail_cache`，key 是 ticker），不用另開一份——同一檔股票不管是從「部位紀錄」還是「個股」頁查的，都寫進同一筆快取，互相看得到對方上次查到的結果。
- **改法**：
  - `tradingnote_gui.py` 新增五個模組層級函式，緊接在 `_limit_zoom_to_data` 後面：`_populate_flow_chart(chart, history)`／`_populate_margin_chart(chart, margin_history)`／`_populate_vpt_chart(chart, vpt_mfi_history)`／`_populate_mfi_chart(chart, vpt_mfi_history)`（內容跟原本四個 `_populate_position_*_chart` method 一致，只是改吃 `chart` 參數而非讀 `self.position_*_chart`）、`_render_detail_block(label, flow_chart, margin_chart, vpt_chart, mfi_chart, header, data, note=None)`（內容跟原本 `_render_position_detail` 一致，文字组裝＋呼叫上面四個函式；注意內部迴圈變數 `label` 跟參數 `label` 撞名的地方改名成 `label_name`，避免遮蔽傳入的 QLabel）。
  - `TradingNoteWindow._render_position_detail` 縮成薄 wrapper，直接呼叫 `_render_detail_block` 並傳入 `self.position_detail_label`／`self.position_flow_chart`／`self.position_margin_chart`／`self.position_vpt_chart`／`self.position_mfi_chart`；原本的四個 `_populate_position_*_chart` method 整個刪除（不再被呼叫，避免留兩份重複邏輯）。
  - `StockDetailDialog`：建構子存下 `self.ticker`／`self.name`／`self.finmind_token`／`self.market`（原本只是區域變數，這次要在按鈕 callback 裡用）；原本的文字摘要＋關閉鈕之間新增「顯示完整籌碼面資訊（同部位紀錄）」按鈕（`full_detail_button`）；新增 `_build_full_detail_widgets`（第一次按下按鈕才建立文字 label＋四張 `pg.PlotWidget`，用 `QScrollArea` 包住插進按鈕跟關閉鈕之間，跟「部位紀錄」頁 `_build_position_detail_section` 同一招，同時把視窗放大到 `resize(700, 900)`）、`_on_show_full_detail`（跟「部位紀錄」頁 `_load_position_detail` 同一套邏輯：先讀 `position_detail_cache.json` 有沒有上次結果，有就先顯示＋「背景更新中」，沒有才顯示「查詢中」，背景照樣重打一次 FinMind）、`_on_full_detail_done`／`_on_full_detail_error`（背景查詢失敗且有快取時，繼續顯示快取結果＋「背景更新失敗」提示，不清空畫面，跟部位紀錄頁行為一致）。原本雙擊彈窗就會自動查的本益比／三大法人（`_on_done`／`_on_error`，`fetch_both`）完全沒動，維持原本「輕量、自動查」的行為，新按鈕是額外選項。
- **驗證**：`python3 -m py_compile`／`import tradingnote_gui` 皆過；grep 確認四個舊 `_populate_position_*_chart` method 沒有任何殘留呼叫。Headless GUI 實機驗證（`QT_QPA_PLATFORM=offscreen`，真實 FinMind token）：①開 `StockDetailDialog(2330)`，原本雙擊查詢的文字摘要如常顯示；按下新按鈕後，文字摘要＋四張圖表（三大法人3條線／融資融券2條線／VPT 1條線／MFI 1條線）正確顯示，內容跟「部位紀錄」頁選取 2330 時的文字逐字一致；②同一 ticker 第二次按下按鈕，同一個 Qt tick 內立刻同步顯示「（上次查詢：...，背景更新中...）」，證實快取先顯示的路徑有效；③直接用 `TradingNoteWindow`（真實 `data/positions.json`，3筆真實部位）選取第一筆部位，確認重構後 `_render_position_detail` 委派呼叫仍正確畫出六項文字＋四張圖，`data/positions.json` 內容比對未被覆寫（讀取路徑，`refresh_table` 內建的 `save_positions` 只是把相同內容寫回，非破壞性）。**沒有**：真的用滑鼠雙擊「個股」頁列表觸發 `StockDetailDialog`（這台機器終端機沒有 Accessibility 權限，UI 操作模擬會被系統吞掉，見 2026-08-10 VPT/MFI change log 的說明；這次改走同一招直接呼叫程式碼路徑驗證，不是點擊模擬）。
- **刻意留白／已知限制**：①「個股」頁的表格列表本身沒有一起加「族群／概念股」欄位（那是「部位紀錄」頁專屬的本地資料顯示，`StockDetailDialog` 這次也沒有在彈窗裡加，只加了 FinMind 那六項＋兩張圖表跟部位紀錄一致的部分，範圍跟使用者的要求「顯示與部位紀錄相同的詳細資訊」對齊，不含族群/概念股這種跟 FinMind 無關的本地分類資訊）；②沒有像「部位紀錄」頁一樣在關閉視窗時做任何清理／取消背景查詢的動作，跟原本 `StockDetailDialog` 既有行為一致（`run_task_in_thread` 背景執行緒即使視窗關閉仍會跑完，只是結果沒有地方顯示，不是這次新增的問題）。

## 2026-08-09（續）：「部位紀錄」頁 FinMind 個股資料改成永久存檔，不再只靠行程內快取
- **動機**：使用者指出「部位紀錄的個股資料不要只放快取，另外存放，以便隨時可以取用」——原本六項 FinMind 資料（本益比/殖利率/股價淨值比、三大法人120日、融資融券120日、外資持股、借券成交、停資停券公告，見上面 2026-08-08 那則change log）只存在 `tradingnote_finmind._dataset_cache`（行程內記憶體、30分鐘 TTL），重開程式或超過30分鐘就會消失，得重打 FinMind API；使用者要的是重開程式、甚至沒有網路／token失效時也能看到「上次查到的結果」，不是每次都要等 API。
- **設計選擇**：跟使用者確認過三個存放方案（①存 JSON 檔永久保留＋背景更新；②存 JSON 但只手動更新；③存進 `history.db`），選了①——選取部位時先顯示上次存的結果（不用等待），背景照樣重打一次 FinMind 拿最新資料、成功就覆寫；不是「只手動更新」，避免使用者忘記按更新一直看到舊資料；不存進 `history.db`，因為這份資料是「查詢結果快取」語意（跟 `daily_prices`「歷史事實記錄」語意不同），沿用專案既有的 `price_cache.json`／`futures_cache.json` 那種 JSON 快取檔慣例，只是這次是「以 ticker 分開存放、永久保留」而不是「整份檔案一個 TTL」。
- **改法**：
  - `tradingnote_cache.py` 新增兩個共用函式：`load_keyed_store(store_path)`（讀整份「以 key 分開存放、永久保留」的 JSON 檔，檔案不存在回傳空 dict）、`save_keyed_entry(store_path, key, payload)`（更新其中一個 key 對應的記錄、自動補 `fetched_at`，其餘 key 不受影響）——跟既有 `load_fresh_file_cache`／`write_file_cache`（假設整份檔案只有一個 `fetched_at`，命中就整份一起用、過期就整份重抓）是不同用途，這次是「逐股票各自一份記錄、永久保留」，所以用新函式，沒有動舊的兩個。
  - `tradingnote_finmind.py` 新增 `fetch_position_detail(ticker, token, market=None)`（把原本散在 `tradingnote_gui._load_position_detail` 背景 `fetch()` closure 裡的六個函式呼叫收攏進來，回傳 dict 而不是 6-tuple，key 見新增的 `POSITION_DETAIL_FIELDS` 常數，之後增減欄位不用同步改每一處按位置解包的程式碼）、`load_position_detail_cache(cache_path, ticker)`／`save_position_detail_cache(cache_path, ticker, data)`（薄包裝 `load_keyed_store`／`save_keyed_entry`）。
  - `tradingnote_gui.py`：新增 `POSITION_DETAIL_CACHE_PATH = DATA_DIR / "position_detail_cache.json"`；`_load_position_detail` 改成先呼叫 `load_position_detail_cache` 讀上次結果，有就先顯示（標「上次查詢：YYYY-MM-DD HH:MM，背景更新中...」），沒有才顯示原本的「FinMind 查詢中...」空白狀態，兩種情況都照樣背景重查一次；原本 `_on_position_detail_done` 裡「把 6-tuple 拆開、畫文字摘要＋兩張圖」的邏輯抽成新函式 `_render_position_detail(header, data, note=None)`（`data` 是 dict，跟快取讀出來的 shape 相同，兩處呼叫共用同一份畫面邏輯），`_on_position_detail_done` 現在只需要呼叫它；`_on_position_detail_error` 新增 `cached` 參數——**背景更新失敗時，如果有上次的快取結果，不會把畫面清空**，改成繼續顯示快取結果＋「背景更新失敗：{原因}」提示（這是這次要解決的核心情境：沒 token／超額度／沒網路時至少還能看到上次資料），只有真的完全沒快取過才顯示原本「FinMind 查詢失敗」的空白錯誤畫面；新增 module-level 小函式 `_format_fetched_at(iso_string)` 把存檔的 isoformat 字串轉成「YYYY-MM-DD HH:MM」顯示。`data/` 整個目錄已經在 `.gitignore`，新檔案 `position_detail_cache.json` 不需要額外加規則。
- **驗證**：`python3 -m py_compile` 三個改動檔案（`tradingnote_cache.py`／`tradingnote_finmind.py`／`tradingnote_gui.py`）全過。另外寫了一段獨立 Python 測試 `load_keyed_store`／`save_keyed_entry` 的 round-trip（暫存目錄，非真實 `data/`）：確認寫入兩檔股票、更新其中一檔的 `valuation` 後另一檔不受影響、`fetched_at` 有正確補上。**沒有**：實際開 GUI 選取部位驗證畫面顯示（含「背景更新中」「背景更新失敗仍顯示舊資料」兩種文案是否真的如預期呈現）；沒有用真實 FinMind token 跑過完整的「查詢成功寫入快取→重開程式→讀到快取先顯示→背景更新覆寫」全流程；沒有實際測試背景更新失敗（例如故意給錯 token）時是否真的保留舊畫面。下次有空、或使用者重啟 TradingNote 後，建議實機走一次選取部位的流程確認。
- **刻意留白／已知限制**：①快取沒有上限或清理機制，`position_detail_cache.json` 會隨使用者記錄過的股票數量緩慢變大（跟 `positions.json` 通常個位數~十位數部位比，這個檔案頂多幾十 KB 等級，不是問題，但沒有主動刪除機制，刪部位後對應的快取記錄還是會留著）；②沒有另外做「快取太舊要不要提示使用者」的邏輯（例如超過幾天），因為每次選取部位都會背景重打一次，正常使用下快取本來就會頻繁更新，只有「使用者很久沒開這個部位又剛好背景更新失敗」才會看到很舊的 `fetched_at`，這種邊角情況直接讓文字上的時間戳自己說明，沒有另外加警示色。

## 2026-08-09：新增「使用 FinMind 補上櫃缺口」＋修正「部位紀錄」頁圖表縮放
- **動機**：使用者提出兩個需求，同一個工作階段一起做：①「部位紀錄」頁詳細圖表（三大法人趨勢圖／融資融券趨勢圖）縮放後軸沒有貼合資料可視範圍；②既然 TPEX（上櫃）沒有官方免費歷史回補端點（見 `tradingnote_history.py`「TWSE 歷史回補」區塊既有說明），能否用 FinMind 補這個缺口，且要能在額度用完時安全暫停、記錄進度，額度重置後接續，不用每次重補。
- **①圖表縮放**：`_populate_position_flow_chart`／`_populate_position_margin_chart`（`tradingnote_gui.py`）補上 `chart.enableAutoRange()`（沒呼叫的話，pyqtgraph 的 `PlotWidget` 只要使用者手動拖曳/縮放過一次，往後換部位重新畫圖就不會再自動貼合新資料的範圍，會停在舊的縮放狀態）；另外新增共用函式 `_limit_zoom_to_data(chart, xs, ys)`（放在 `populate_flow_chart` 後面），仿照該函式既有的 `vb.setLimits(...)` 縮小下限設計（抓資料範圍 15% 當緩衝），讓這兩張圖也「最多縮到剛好看見全部資料」，放大不受限制。
- **②TPEX 回補**：
  - `tradingnote_history.py` 新增兩個共用函式：`upsert_daily_prices(db_path, rows)`（把 `record_snapshot` 既有的 INSERT OR REPLACE 寫入邏輯抽成獨立函式，供新的 FinMind 寫入路徑重用，沒有動 `record_snapshot`／`backfill_twse_history` 本身）、`get_ticker_history_day_counts(db_path, tickers, market=None)`（一次查詢批次取得多檔股票各自的交易日數，取代逐檔查詢）。
  - `tradingnote_finmind.py` 新增 `fetch_stock_price_history(ticker, token, lookback_days)`（FinMind `TaiwanStockPrice` 資料集，上市櫃通用，一次呼叫回傳整段日期範圍，不像 TWSE 官方端點得逐日各打一次；欄位對應已用真實 API 對上櫃股 4130 驗證：`Trading_Volume`→volume、`Trading_money`→trading_value、`spread`→算 change_pct）跟 `backfill_tpex_history_via_finmind(db_path, token, target_days, delay_seconds, on_progress)`（主要邏輯）。
  - **冪等／續跑設計**：跟 `backfill_twse_history`「已存在的日期會跳過」同一個原則，但判斷單位是「檔」不是「天」——用 `get_ticker_history_day_counts` 檢查每檔上櫃股票在 `daily_prices` 裡已有的交易日數，達到 `target_days` 就跳過不重打 API。**刻意不另外做進度檔**：完成度直接看 `daily_prices` 本身即可推導，不需要記錄「補到第幾檔」，中斷後重跑自然會跳過已達標的股票、只處理剩下的。
  - **額度控管**：每打一檔前呼叫既有的 `get_call_count()` 檢查目前用量（這是行程內共用的呼叫次數統計，包含「個股」「部位紀錄」等功能同時在用的額度），達到 `FINMIND_HOURLY_LIMIT`（600）就提早停止並回傳 `stopped_reason="quota_exhausted"`，不會真的打到 FinMind 回 HTTP 402 才發現；全市場上櫃約 800 檔，一次呼叫通常補不完，這是預期中會發生、不是錯誤。
  - `tradingnote_gui.py`：import 新函式；新增 `run_tpex_finmind_backfill_in_thread`（背景執行緒＋queue＋QTimer 輪詢，機制跟既有 `run_backfill_in_thread` 相同，但 `done_cb` 收到的是 dict 不是單一整數）；新增 `TpexBackfillDialog`（進度視窗，跟既有 `BackfillDialog` 風格一致，但完成文案分兩種：真的補完 vs. 額度用完提早停止——後者文案特別強調「不是失敗，之後再按一次會自動接續」，避免使用者誤以為出錯）；新增 `open_tpex_backfill_dialog`（沒有 `finmind_token` 時彈提示訊息，不會靜默失敗）；「設定」分頁「回補天數」spinbox 改標成「TWSE／TPEX 共用」（兩邊都讀同一個 `backfill_target_days`），旁邊新增「使用 FinMind 補上櫃缺口」按鈕，跟既有「回補歷史資料」（TWSE）並排。
- **驗證**：`python3 -m py_compile`（用專案實際跑的 `/opt/homebrew/bin/python3.12`，系統內建 `python3` 是 3.9，語法版本不夠新會直接報錯，讀取 `啟動TradingNote.command` 才發現要指定這個路徑）三個改動檔案全過；用真實 FinMind token＋真實 `data/history.db`，把 `get_industry_directory` 暫時 monkeypatch 成只回傳 2 檔上櫃股票（4130／1240，避免整個測試跑掉太多額度）呼叫 `backfill_tpex_history_via_finmind`：首次呼叫兩檔都正確補進 `daily_prices`（分別 117／131 個交易日，`market='TPEX'`）；重複呼叫 `newly_fetched=0`、沒有消耗任何 FinMind 呼叫次數，證實跳過已完成股票的邏輯正確；手動把 `_call_timestamps` 灌到額度上限後呼叫，正確回傳 `stopped_reason='quota_exhausted'`、`newly_fetched=0`，沒有真的打 API。GUI 模組本身用 `python3.12 -c "import tradingnote_gui"` 確認新增的類別／函式都存在且沒有 circular import；**沒有**做完整的 headless GUI 視窗建置驗證——嘗試時發現使用者當下有另一個 TradingNote 執行中（`ps aux` 確認，啟動於當天 01:12），第二個 headless 實例讀 `data/price_cache.json` 時撞到即時寫入造成暫時性 JSON 解析錯誤（不是這次改動的 bug，是兩個行程同時讀寫同一份非 SQLite 快取檔案的既有風險，`daily_prices` 那邊因為本來就走 WAL 模式沒有這個問題），為了不干擾使用者當下在跑的視窗就沒有繼續往這個方向測。**使用者需要重啟 TradingNote 才會套用這次改動**（Python 不會自動重載已執行的程式）。
- **既有缺口**：「設定」分頁沒有 FinMind API Token 輸入欄位，但 `finmind_token` 仍被多處讀取，目前只能手動編輯 `data/settings.json`。
- **刻意留白／已知限制**：①TPEX 回補沒有獨立的「回補天數」設定，共用既有 `backfill_target_days`；②沒有把 TPEX 回補掛進啟動時自動同步，避免未經操作就消耗 FinMind 額度；③沒有另外做節流保守 margin，直接沿用 `FINMIND_HOURLY_LIMIT` 判斷門檻。

## 2026-08-08：「部位紀錄」頁新增融資融券／外資持股／借券／停資停券籌碼面資訊
- **動機**：使用者要求「部位模組新增，以 FinMind 查詢籌碼面變化，能取用的都顯示」——在既有的三大法人 120 日趨勢圖之外，把 FinMind 其他籌碼面資料集也加進「部位紀錄」頁，範圍是「實際能查到的都顯示」，不是照抄 FinMind 文件清單。
- **範圍認定（先實測、再決定要做哪些）**：用真實 token 對 2330 逐一測試 FinMind 籌碼面候選資料集，結果：
  - ✓ 可用：`TaiwanStockMarginPurchaseShortSale`（融資融券）、`TaiwanStockShareholding`（外資持股比例）、`TaiwanStockSecuritiesLending`（借券成交）、`TaiwanStockMarginShortSaleSuspension`（停資停券，測試區間剛好 0 筆，屬正常、非資料集失效）。
  - ✗ 不可用：`TaiwanStockHoldingSharesPer`（股權分散表/大戶持股）——回 HTTP 400「Your level is register. Please update your user level.」，需要 FinMind 付費 Sponsor 方案，免費 token 拿不到，**排除，不實作**。
  - 故意跳過：`TaiwanDailyShortSaleBalances`——雖然可用，但欄位（`SBLShortSales*`／`MarginShortSales*`）跟 `TaiwanStockMarginPurchaseShortSale` 的 `ShortSale*` 系列大量重複，多打一次 API 換不到多少新資訊，不值得多一份 FinMind 額度＋多一塊 UI。
- **改法**：
  - `tradingnote_finmind.py` 新增四個函式（緊接在 `fetch_valuation` 之後）：`fetch_margin_short_sale_history(ticker, token, lookback_days=120)`（融資融券，一次 API 呼叫同時回傳逐日餘額序列給趨勢圖、跟最新一天摘要給文字，不像其他函式拆兩個 lookback_days 各打一次）、`fetch_foreign_shareholding(ticker, token, lookback_days=10)`（外資持股比例＋跟前一筆比較的變化）、`fetch_securities_lending_summary(ticker, token, lookback_days=10)`（借券是逐筆成交資料，同一天可能多筆不同費率，彙總成當天總量＋成交量加權平均費率）、`fetch_margin_short_sale_suspension(ticker, token, lookback_days=90)`（停資停券公告清單，lookback 刻意拉長到 90 天，因為這個資料集本來就很少有資料，區間太短容易漏掉）。融資融券的餘額欄位（`MarginPurchaseTodayBalance`／`ShortSaleTodayBalance`）是「當日餘額」，跟三大法人買賣超那種「當日淨變化」語意不同，畫圖要畫原始值，不能再累加一次。
  - `tradingnote_gui.py`：import 新增的四個函式；`_build_position_detail_section` 改成用 `QScrollArea`（`widgetResizable=True`）包住文字摘要＋兩張圖表（新舊各一），做法跟「資金流向分析」頁 `_build_flow_tab` 既有的 `QScrollArea` 用法一致，因為內容變高，原本 `QSplitter` 分給偵測區塊的高度（stretch 2/5）裝不下，用捲軸瀏覽而不是硬擠壓變形；新增 `self.position_margin_chart`（`pg.PlotWidget`，跟既有 `self.position_flow_chart` 同樣風格）。`_load_position_detail` 的背景 `fetch()` closure 從呼叫 2 個函式擴充成 6 個（原本的 `fetch_valuation`／`fetch_institutional_investors_history`，加上新增的 4 個），回傳 6-tuple；`_on_position_detail_done` 依序 unpack、每個資料集各自處理「查無資料」文案，停資停券只在有公告時才多印一行 `⚠` 警示（平常不佔版面）；新增 `_populate_position_margin_chart`，架構仿照既有 `_populate_position_flow_chart`（x 軸每 `len//8` 天標一次日期），但直接畫原始餘額值、不累加。`_on_position_row_selected`／`_on_position_detail_error` 同步補上清空 `position_margin_chart` 的呼叫。
- **驗證**：`python3 -m py_compile` 全部通過；用 `/opt/homebrew/bin/python3.12` import 兩個改動模組成功。四個新函式對 2330 真實呼叫：融資融券最新（2026-08-07）融資餘額 29,657 張（-292）、融券餘額 33 張（-5）——數值量級確認是「張」不是「股」（若是股，一檔權值股的融資餘額不可能只有兩三萬）；外資持股比例 69.14%；借券成交合計 1,441 張、均費率 0.41%；停資停券真的抓到一筆 2026-06-05～2026-06-10「除息」公告，證實有資料時的呈現路徑正常。headless GUI smoke test（`QT_QPA_PLATFORM=offscreen`，真實 `data/positions.json` 的 `2330`／`2301`、真實網路）：兩檔部位選取後六個段落（基本面／三大法人／融資融券／外資持股／借券／停資停券）都正確出現在文字區塊；`position_flow_chart` 維持 3 條線（三大法人，沒有因為改動而回歸壞掉）、`position_margin_chart` 正確畫出 2 條線（融資／融券餘額）；2330 正確顯示停資停券警示行、2301（測試期間無公告）正確不顯示該行，證實「只在有資料時才顯示」邏輯正確。測試前後比對 `data/positions.json` 內容未被覆寫。
- **尚未 commit**（改動檔案：`tradingnote_finmind.py`、`tradingnote_gui.py`；跟本次對話另外兩則 2026-08-08 change log 是同一批工作階段，沒有新增檔案）。
- **刻意留白／已知限制**：①`TaiwanStockHoldingSharesPer`（大戶持股分布）需要 FinMind 付費方案，目前帳號拿不到，之後若升級方案可以再補；②`TaiwanDailyShortSaleBalances` 因為跟融資融券高度重複，刻意沒做，如果之後發現真的需要 SBL 額度資訊，要另外評估；③這次只加在「部位紀錄」頁，「個股」頁的 `StockDetailDialog`（雙擊個股彈窗）目前還是只有本益比／三大法人，沒有同步加籌碼面，是自然的下一步延伸但這次沒做（使用者這次明確只要求部位模組）；④每次選取部位從原本 2 次 FinMind 呼叫變成 6 次，`FINMIND_HOURLY_LIMIT=600`／小時額度綽綽有餘（個人工具、部位數量通常個位數），沒有另外加節流邏輯。

## 2026-08-08：「資金流向分析」頁「流向天數」「資料區間」改成日曆式起始日期選擇
- **動機**：使用者要求把「流向天數」（泡泡圖）跟「資料區間」（資金動向清單）原本的 QSpinBox（直接輸入天數）改成日曆形式選擇日期區間，且沒有資料的日期要反白不能選。跟使用者確認過範圍：兩個控制都改；結束日固定是今天／最新資料（`compute_industry_flow` 的 `avg_days` 本來就是「今天以前 N 個交易日」的語意，不含今天），只需要日曆選「起始日」，不用真的支援任意起訖區間（那需要改寫 `compute_industry_flow` 本身，範圍較大，這次沒做）。
- **改法**：
  - `tradingnote_history.py` 新增三個函式：`get_available_dates(db_path)`（回傳 `daily_prices` 裡所有出現過的交易日，ISO字串由舊到新）、`trading_days_between(db_path, start_date, end_date=None)`（算 start_date 含～end_date 不含之間有幾個交易日，預設 end_date 是今天）、`default_start_date_for_days(db_path, avg_days)`（avg_days 換算成對應的起始日期，給日期選擇器的預設值用；互為反函式：`trading_days_between(db, default_start_date_for_days(db, N)) == N`，資料足夠時成立）。
  - `tradingnote_gui.py` 新增兩個類別：`TradingCalendarWidget`（繼承 `QCalendarWidget`，建構時傳入 `valid_dates_iso`，用 `setMinimumDate`／`setMaximumDate` 框住整段資料範圍頭尾，範圍內個別沒資料的日期〔例如週末〕用 `setDateTextFormat` 塗灰階；`QCalendarWidget` 沒有原生的「單一日期停用」API，改監聽 `clicked(QDate)` 訊號，點到沒資料的日期就把選取狀態復原回上一個有效日期、不 emit 訊號，點到有資料的日期才 emit 自訂的 `dateChosen(str)` 訊號）、`TradingDateDialog`（包住 `TradingCalendarWidget` 的小視窗，點到有效日期立刻 `accept()` 關閉，不需要另外按確定；`valid_dates_iso` 是空清單時顯示「尚無足夠歷史資料」文字，不會顯示空白日曆）。
  - 泡泡圖「流向天數」QSpinBox+「套用」按鈕，換成一顆按鈕（`flow_date_button`，文字顯示「YYYY-MM-DD 起（近 N 個交易日）」），點擊開 `TradingDateDialog`；選到日期後用 `trading_days_between` 換算成 `self.flow_avg_days`（`compute_industry_flow` 實際吃的參數不變，只是換一種方式決定數值），呼叫 `refresh_flow_tab()`。「資金動向清單」的「資料區間」同樣改法（`list_date_button`／`list_start_date`／`list_avg_days`）。兩者預設值沿用原本的 5 天／20 天，開頁時用 `default_start_date_for_days` 換算成預設起始日期顯示在按鈕上。
  - 拿掉原本「選擇天數超過資料庫實際天數」的警告對話框（`_on_flow_days_apply`／`_on_list_days_apply` 裡原本那段）：因為日曆只讓使用者選「真的有資料」的日期，這個情境已經不可能發生，不需要再另外檢查提醒。
  - 「個股量比異常清單」的「均量天數」（`outlier_days_spin`）**沒有改**——那是計算量比用的滾動平均天數，跟「選一個日期當作區間起點」是不同性質的參數，這次範圍已跟使用者確認過只改前兩個。
- **驗證**：`python3 -m py_compile` 全部通過；`trading_days_between`／`default_start_date_for_days` 互為反函式用真實 `data/history.db`（206個交易日，2025-10-01～2026-08-07）驗證：5天/20天/500天（超過實際天數）三種情況換算後再換回去都對得上（500天的情況正確 fallback 到資料庫最早的 2025-10-01，共206天）。`TradingCalendarWidget` 用 headless（`QT_QPA_PLATFORM=offscreen`）直接測試：①點有資料的日期正確 emit `dateChosen`；②點範圍外（`minimumDate` 之前）的日期不會 emit、選取狀態不變；③範圍內但沒資料的日期（實測抓到 `2025-10-04`，週末）確認 `dateTextFormat` 前景色是灰階（`#767676`＝`COLOR_MUTED`），點擊後不會 emit、選取狀態復原，有資料的日期文字格式維持預設黑色；④`TradingDateDialog` 傳空清單時不會顯示空白日曆，改顯示提示文字，不會壞掉。整合測試：模擬使用者選日期後，`flow_date_button` 文字正確更新、`refresh_flow_tab()` 正常跑完（`flow_list` 產生 35 筆資料，無例外）。
- **尚未 commit**（改動檔案：`tradingnote_gui.py`、`tradingnote_history.py`；不影響上一則 2026-08-08 change log 提到的部位紀錄頁改動，兩批是同一個工作階段但邏輯上獨立）。
- **刻意留白／已知限制**：①只能選「起始日」，結束日固定今天，不支援真正任意的歷史區間查詢（想看「過去某段已結束的區間資金流向」目前做不到，需要改寫 `compute_industry_flow` 改吃歷史收盤價而非即時 `snapshot`，這次沒做）；②`TradingCalendarWidget` 用「點到沒資料的日期就復原選取」模擬「不能選」，不是真正停用該日期的 cell（Qt 沒有這個原生 API），使用者仍會看到滑鼠可以點下去，只是點了沒反應（灰階格子），視覺上跟按鈕/文字被停用的「真正不能選」還是有微妙差異；③兩個日期選擇器（泡泡圖／清單）各自獨立呼叫 `get_available_dates`，資料量大時（目前約200筆）效能無虞，若之後歷史天數大幅拉長（例如未來想存好幾年）可能要考慮加快取。

## 2026-08-08：「部位紀錄」頁新增族群／概念股／FinMind 三大法人120日趨勢圖
- **動機**：使用者要求部位紀錄裡每檔股票都能看到詳細資訊（含 FinMind），以及所屬產業族群、所屬概念股、三大法人120日資金流向，原本「部位紀錄」頁只有基本的股數/成本/損益欄位，要查 FinMind 得切去「個股」頁另外雙擊查詢，且沒有任何概念股分類、也只能看最新一天的三大法人買賣超（無法看趨勢）。
- **概念股資料來源的決定**：FinMind 沒有概念股資料集；同層 `trade-journal/themes.json` 剛好有類似的主題/概念股清單，但 `HANDOFF.md` 明確記載 tradingnote 跟 trade-journal「完全無關、無資料共用」。跟使用者確認後，選擇在 tradingnote 內建立完全獨立的 `concepts.json`（不讀取、不參照 trade-journal 任何檔案），內容是本次對話手動整理的一份把握度較高的龍頭股起點清單（11個族群、約20檔），使用者之後可自行編輯擴充。
- **改法**：
  - 新增 `tradingnote_concepts.py`：`load_concepts()` 讀 `concepts.json`（壞掉/不存在時回傳空清單，不拋例外，因為概念股是輔助資訊）；`build_ticker_concept_map()` 轉成 `{ticker: [concept_name, ...]}`。GUI 啟動時讀一次存在 `self._ticker_concept_map`（跟 settings.json 一樣，改 concepts.json 要重開程式才生效）。
  - `tradingnote_finmind.py` 新增 `fetch_institutional_investors_history(ticker, token, lookback_days=120)`：跟既有的 `fetch_institutional_investors`（只回傳最新一天、五個細分類）不同，這個回傳完整區間、且合併成「三大法人」標準三分類（`INSTITUTIONAL_BUCKETS`：外資=Foreign_Investor+Foreign_Dealer_Self、投信=Investment_Trust、自營商=Dealer_self+Dealer_Hedging+Dealer舊制），格式 `{"dates": [...], "series": {"外資": [...], ...}}`，走同一套 `_dataset_cache`（key 含 lookback_days，跟既有10天查詢是分開的快取項目，不互相污染）。
  - `tradingnote_gui.py`：
    - `COLUMNS` 新增「族群」「概念股」兩欄（緊接在「名稱」後面），`refresh_table` 用 `get_industry_map(HISTORY_DB_PATH)`（本地 SQLite、7日TTL快取，非新增網路呼叫）＋ `self._ticker_concept_map` 即時填入，抓不到時 fallback 顯示「-」、不彈錯誤視窗（避免影響損益欄位正常顯示）。
    - `_build_positions_tab` 改用 `QSplitter(Vertical)`：上半部原本的 `QTableWidget`，下半部新增「個股詳細資訊」區塊（`_build_position_detail_section`）：族群/概念股文字（即時）＋ FinMind 本益比/殖利率/股價淨值比與三大法人最新一天買賣超（背景查詢文字）＋ `pg.PlotWidget` 三條累計淨買賣超趨勢線（外資/投信/自營商，`x` 軸用交易日索引＋每隔 `len//8` 天標一次日期避免擠爆）。選取表格某列（`itemSelectionChanged`）觸發 `_load_position_detail`，跟 `StockDetailDialog` 一樣用 `run_task_in_thread` 背景查，但**不彈窗**，直接更新頁面本身（使用者這次明確要求「顯示在部位紀錄頁本身」，不要另外點擊/彈窗）。用 `_is_current_detail_target` 防止使用者查詢途中切換部位時，舊查詢的結果覆蓋新選取的畫面。
- **驗證**：`python3 -m py_compile` 全部通過；用 `/opt/homebrew/bin/python3.12` import 新舊模組成功；真實網路呼叫 `fetch_institutional_investors_history("2330", token, 120)` 拿到83個交易日、三分類數字合理（跟 FinMind 官網資料比對一致）；headless GUI smoke test（`QT_QPA_PLATFORM=offscreen`，真實 `data/positions.json` 裡的 `2330`／`2301`、真實網路）驗證：族群欄位正確顯示「半導體業」、概念股欄位正確顯示「晶圓代工與IC設計」；選取列後背景查詢完成，詳細資訊文字正確顯示 FinMind 本益比/殖利率與三大法人最新買賣超；圖表正確畫出3條曲線（外資/投信/自營商）。測試腳本執行前後比對 `data/positions.json` 內容未被意外覆寫（原本就有2筆真實部位，測試用的假部位判斷式因此沒有觸發）。
- **尚未 commit**（改動檔案：`tradingnote_finmind.py`、`tradingnote_gui.py`；新增檔案：`tradingnote_concepts.py`、`concepts.json`）。
- **刻意留白／已知限制**：①概念股清單目前只有本次對話手動整理的11個族群約20檔龍頭股，覆蓋率低，需要使用者之後自行擴充 `concepts.json`；②120日是 FinMind 查詢的日曆天數區間（`lookback_days=120`），實際回傳的交易日數會少於120（例如台積電測試時是83天），跟專案裡 `DEFAULT_BACKFILL_TARGET_DAYS=120` 的既有慣例一致，沒有特別去換算成「120個交易日」；③表格重新整理（`refresh_table`）不會保留使用者原本選取的列，切換到部位紀錄頁重新整理後若原本有選取，下方詳細資訊區塊會維持上次查詢結果不會自動清空，也不會自動重查。

## （日期不明，先前某 session 寫下；2026-08-07 本次對話審閱並 commit）：抽出共用 `tradingnote_http.py`
- **背景**：`tradingnote_core.py`／`tradingnote_history.py`／`tradingnote_finmind.py` 各自重複一份 HTTP JSON 抓取＋數值解析（`_http_get_json`／`_to_float`／`_to_int`），`tradingnote_taifex.py` 則乾脆自己重寫一份、空值判斷邏輯還跟原版分岔。統一抽成 `tradingnote_http.py`（`http_get_json`／`to_float`／`to_int`／`PriceFetchError`），四個模組一律從這裡 import。
- **驗證**（本次對話補做，先前 session 沒有留下驗證紀錄）：`python3 -m py_compile` 全部通過；用 `/opt/homebrew/bin/python3.12` import `tradingnote_core`／`tradingnote_taifex`／`tradingnote_finmind`／`tradingnote_history`／`tradingnote.py` 成功；headless GUI smoke test（見下方兩則 2026-08-07 change log）在這個版本之上疊加其他改動後仍正常運作，未發現行為差異。
- **已 commit**：`d93cb86`。

## 2026-08-07：優化快取結構——抽出共用 `tradingnote_cache.py`
- **動機**：專案裡有四份各自重寫的 TTL 快取邏輯：`tradingnote_core.get_market_snapshot`（`price_cache.json`）與 `tradingnote_taifex.get_cached_daily_futures_report`（`futures_cache.json`）兩份幾乎一模一樣的「讀檔案→檢查 `fetched_at` 是否在 TTL 內→過期或不存在就重抓→寫回檔案，API 失敗時退回舊快取」；`tradingnote_core._tpex_valuation_cache`（單一全域 `(fetched_at, data)` tuple）與 `tradingnote_finmind._dataset_cache`（以 `(dataset, ticker, lookback_days)` 為 key 的 dict）兩份幾乎一模一樣的「命中未過期快取直接回傳、否則重新呼叫並存入」行程內記憶體快取。比照先前 `tradingnote_http.py` 的做法（見「2026-08-05 之前」的未 commit 異動 #3）抽成共用模組。
- **改法**：新增 `tradingnote_cache.py`，提供：
  - `load_fresh_file_cache(cache_path, ttl_seconds)` / `load_stale_file_cache(cache_path)` / `write_file_cache(cache_path, payload)`：檔案 JSON TTL 快取的讀／不管新鮮度讀／寫，payload 是除了 `fetched_at` 以外要存的內容（`{"prices": {...}}` 或 `{"rows": [...]}`），呼叫端自己決定 key 名稱。
  - `TTLCache` class：行程內記憶體 TTL 快取，`get_or_fetch(key, fetch_fn)`，key 用 `None` 代表只有單一份快取（`_tpex_valuation_cache` 的用法）、用 tuple 代表依查詢條件分開快取（`_dataset_cache` 的用法）；`fetch_fn()` 拋例外不會被快取，語意跟改之前完全一致。
  - `tradingnote_core.py`：`get_market_snapshot` 改用 `load_fresh_file_cache`/`load_stale_file_cache`/`write_file_cache`；`_tpex_valuation_cache` 改成 `TTLCache` 實例，`get_tpex_valuation` 改成一行 `get_or_fetch`。
  - `tradingnote_taifex.py`：`get_cached_daily_futures_report` 同樣改用檔案快取三個函式，拿掉自己的 `json`/`Path`/`datetime` import（不再需要）。
  - `tradingnote_finmind.py`：`_dataset_cache` 改成 `TTLCache` 實例，`_fetch_dataset` 內部抓取邏輯包成 closure `_do_fetch`，交給 `get_or_fetch` 處理快取判斷（`_call_timestamps.append` 仍只在 closure 真的被呼叫、也就是快取未命中時才執行，用量統計語意不變）。
- **驗證（單元層級）**：`python3 -m py_compile` 全部通過；用真正的 `/opt/homebrew/bin/python3.12`（專案指定直譯器，不是系統內建 3.9，import 型別語法 `str | None` 需要 3.10+）import 三個改動模組成功；獨立腳本驗證 `TTLCache`（命中快取不重呼叫 fetch_fn、過期後重呼叫、`fetch_fn` 拋例外時不寫入快取）與檔案快取三函式（不存在回 `None`、寫入後讀得回來、TTL=0 視為過期）皆符合預期。
- **當時驗證（headless GUI smoke test，含真實網路）**：啟動流程、報價與期貨快取、TPEX 估值、FinMind 快取均通過；分頁數與內容以目前程式為準。
- **已 commit**（hash 見上方必讀簡介）。

## 2026-08-07：「期貨」分頁顯示資料日期
- **動機**：「期貨」分頁本身完全沒有日期資訊，使用者無法直接判斷目前顯示的 TX／MTX 收盤資料是哪一天的（例如今天 TAIFEX 還沒發布新資料、實際看到的是昨天收盤價）；要看資料日期得切去「設定」分頁的「資料新鮮度」區塊才看得到，不直覺。
- **改法**：`refresh_futures_tab` 的 `on_done` callback 裡，原本重新整理成功時把 `futures_status_label`（原本只在失敗時顯示錯誤訊息的欄位）清空成 `""`，改成用既有的 `_futures_snapshot_date(snapshot)`（本來就給「設定」分頁的資料新鮮度用）算出最新資料日期，顯示成「資料日期：YYYY-MM-DD」；查無日期（空快取）時仍顯示空字串。重新整理失敗時的行為不變，`on_error` 照舊把錯誤訊息蓋上去。
- **驗證**：headless GUI smoke test（`QT_QPA_PLATFORM=offscreen`，真實網路＋真實 `data/futures_cache.json`）驗證啟動流程跑完、背景 `run_task_in_thread` 完成後 `futures_status_label.text()` 顯示「資料日期：2026-08-07」，跟真實 TAIFEX 資料的日期一致。
- **已 commit**（hash 見上方必讀簡介）。

## 2026-08-05：資金流向分析頁 —— 泡泡大小正規化 + 個股量比異常清單
- **動機**：泡泡圖原本用絕對成交金額決定大小，導致半導體這類本身盤子大的產業永遠是最大顆泡泡，市值小但近期突然爆量的中小型族群（例如矽光子、散熱次族群）會被淹沒看不見。
- **改法①：泡泡大小 → 資金比重(%)**。`IndustryFlow` 新增 `capital_share_pct` 欄位（`compute_industry_flow`，分母是全市場今日總成交金額，含歷史不足會被過濾的產業，避免佔比隨過濾結果跳動）；`populate_flow_chart` 改用這個值決定泡泡半徑，標籤同時顯示「產業名稱 + %」。**注意**：這是絕對金額的線性換算，相對排序/大小比例跟改之前完全一樣，不會讓小族群視覺上變大；真要讓「爆量但小」的族群在泡泡圖上顯眼，需要改用相對指標（例如量比）決定大小，目前尚未這樣做。
- **改法②：新增「個股量比異常清單」**。`tradingnote_history.py` 新增 `VolumeRatioOutlier` dataclass 與 `compute_volume_ratio_outliers(db_path, snapshot, avg_days=5, min_ratio=1.5)`：逐檔股票比較「今日成交量 ÷ 近N日均量」（跟 `compute_industry_flow` 的量比不同，那是產業加總後的比值，單一檔股票爆量會被同產業其他股票稀釋掉），依比值分三級距（`VOLUME_RATIO_TIERS = ("1.5～2倍", "2～3倍", "3倍以上")`）。`tradingnote_gui.py` 在資金流向分析頁新增對應區塊：均量天數輸入、級距篩選下拉、可排序表格，雙擊個股開啟既有的 `StockDetailDialog` 查 FinMind。
- **驗證**：兩項都用真實 `data/history.db` + headless（`QT_QPA_PLATFORM=offscreen`）跑過，`capital_share_pct` 加總為 100%、異常清單抓到 176 檔（1.5～2倍 107、2～3倍 52、3倍以上 17），級距篩選、排序、雙擊資料綁定（ticker/market）都確認正確。
- **改法③：成分股清單 10 檔 → 30 檔**。`tradingnote_history.py` 的 `get_industry_top_stocks_range` 預設 `top_n` 從 10 改成 30；`tradingnote_gui.py` 呼叫處同步改成 `top_n=30`。`results[:top_n]` 本來就會在候選數不足時回傳全部，所以「該產業不足30檔就全部顯示」不需要額外邏輯。同時把 `IndustryTopStocksDialog` 視窗標題（原本寫死「前十大成分股」）改成用 `len(top_stocks)` 動態顯示實際筆數，避免產業檔數不足30時標題誤植；表格高度上限也從 320px 調到 760px，讓30檔在一般畫面上不用捲動就能看完。已用真實 DB 驗證：210檔的「電子零組件業」顯示30檔、標題「前 30 大」，只有4檔的「農業科技業」顯示全部4檔、標題「前 4 大」。
- **改法④：新增啟動 loading 進度**。原本 `TradingNoteWindow.__init__`（`tradingnote_gui.py`）同步做三件事才 `show()`：`get_market_snapshot`（可能連網抓 TWSE/TPEX）、`record_snapshot`（寫歷史DB）、以及後面 `refresh_flow_tab`/`refresh_stocks_tab` 內部觸發的產業分類更新（也可能連網）——網路狀況不好時，視窗在這段期間完全不會出現（`main()` 是 `TradingNoteWindow()` 建構完才 `window.show()`），使用者只會看到程式「沒反應」。
  - 新增 `run_startup_preload_in_thread(parent, progress_cb, done_cb, error_cb)`（`tradingnote_gui.py`，緊接在 `run_refresh_in_thread` 後面），沿用同一套背景執行緒＋`queue.Queue`＋150ms `QTimer` 輪詢機制，在背景做完「抓報價→寫歷史DB→更新產業分類」三步（共4個進度階段），完成後把 `snapshot` 帶回主執行緒。
  - 新增 `StartupProgressDialog`（`tradingnote_gui.py`，緊接在新函式後面）：純顯示用的小視窗（狀態文字＋`QProgressBar`），故意拿掉關閉鈕（`CustomizeWindowHint`）——啟動階段還沒有主視窗可以退回去，如果使用者手動關掉會導致背景做完後沒有視窗可顯示。
  - `TradingNoteWindow.__init__` 簽名改成 `__init__(self, snapshot, last_error)`，不再自己呼叫 `get_market_snapshot`/`record_snapshot`，直接吃 `main()` 傳進來的結果。
  - `main()` 改成：建立 `QApplication` → 顯示 `StartupProgressDialog` → 呼叫 `run_startup_preload_in_thread` → 背景工作完成的 callback（`on_ready`）裡才建立 `TradingNoteWindow(snapshot, last_error)`、`show()`、關掉 splash → 進入 `app.exec()`。`on_ready` 建立的 `window` 特別存進 `main()` 區域變數的 `windows` 這個 list，避免 Python 端物件被回收導致視窗一閃就消失（PySide 常見坑，巢狀 callback 裡的區域變數沒有外部參照會被 GC）。
  - **驗證**：兩條路徑都用 headless（`QT_QPA_PLATFORM=offscreen`）+ 真實 `data/price_cache.json`／`data/history.db` 跑過。正常路徑：splash 顯示 → 進度事件依序收到「正在寫入歷史資料庫...」「正在更新產業分類...」「完成」→ `on_ready` 收到 11612 檔 snapshot → 視窗建立、`show()` 成功、6 個分頁都在。錯誤路徑：monkeypatch `get_market_snapshot` 讓它拋 `PriceFetchError` → `on_ready` 收到空 snapshot＋錯誤訊息 → 視窗依然正常建立顯示（跟改之前 `except PriceFetchError` 的行為一致，只是現在錯誤是從背景執行緒的 `error_cb` 傳回來，不是 `__init__` 自己 catch）。
- **已 commit**：改法①②③ → `b417810`；改法④（啟動 loading 進度）→ `d2ffe90`。這兩個 commit 原本跟其他改動疊在同一批未 commit 異動裡，事後依 diff hunk 拆開重建，見上方必讀簡介。

## 2026-08-03：期貨資料源從 Fugle 即時報價換成 TAIFEX 官方盤後行情
- **原因**：「期貨」分頁原本串接 Fugle 的 `data-futopt` 即時行情（`tradingnote_fugle.py`，已刪除），但使用者實測啟動軟體出現異常；查證 `developer.fugle.tw` 定價文件後發現 futopt（期貨/選擇權）完全不在免費方案內——連歷史/盤後資料都沒有，只有 intraday 且需要付費 Developer 方案（NT$1,499/月起）才能呼叫，這正是異常的原因（免費 key 呼叫回 403）。
- **改法**：新增 `tradingnote_taifex.py`，改打 TAIFEX 官方公開、免金鑰的「期貨每日交易行情」端點（`https://openapi.taifex.com.tw/v1/DailyMarketReportFut`），一次回傳全市場所有期貨契約（含價差單），從中篩出 TX／MTX 近月合約的「一般」（日盤）與「盤後」（夜盤）兩筆收盤彙總。已用真實 API 呼叫驗證過欄位與近月判斷邏輯正確。
- **GUI 影響**：拿掉 Fugle API Key 輸入框、搜尋框、自選合約清單（`fugle_watchlist`）、15 秒背景輪詢計時器；「期貨」分頁改為隨主要「重新整理」按鈕（`force_refresh`／`_apply_refresh_result`）一起更新，因為資料一天只變一次。
- **順便做的另一件事**：「重新整理」彈窗（`RefreshDialog`）原本只有文字狀態、沒有進度條，這次加了 `QProgressBar`，透過 `get_market_snapshot()` 新增的 `on_progress(done, total, label)` callback 回報 TWSE 抓取／TPEX 抓取／寫入快取／寫入歷史資料庫四個階段。
- **狀態**：此變動已 commit（`dba11b5`）並 push 到 `origin/main`（後續又有數個 commit，見上方必讀簡介的 Git 狀態，皆已同步）。
