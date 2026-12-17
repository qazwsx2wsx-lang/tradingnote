"""個股詳細資訊（FinMind 估值＋完整籌碼）與產業前十大成分股對話框。"""

from PySide6 import QtCore, QtGui, QtWidgets

from tradingnote_finmind import (
    fetch_institutional_investors,
    fetch_institutional_investors_history,
    fetch_margin_short_sale_history,
    fetch_position_detail,
    fetch_valuation,
    load_position_detail_cache,
    save_position_detail_cache,
)
from tradingnote_history import _change_pct
from tradingnote_intraday import (
    db_last_price_date,
    describe_connection,
    fetch_intraday_candles,
    fetch_live_quote,
    format_time,
    merge_live_price_history,
)
from tradingnote_technical import load_local_technical

from ui import app_paths
from ui.badges import _chip_momentum_badges, _populate_badge_row, _render_theme_badges, _stock_trend_badges
from ui.charts.intraday import IntradayChartWidget
from ui.components.intraday_status import IntradayStatusLabel
from ui.charts.detail import (
    DetailChartPanel,
    TechnicalAnalysisWidget,
    _detail_summary_scroll,
    _render_detail_summary,
)
from ui.components.stat_card import StatCard
from ui.format import _format_fetched_at, gain_loss_color
from ui.theme import COLOR_MUTED
from ui.widgets import DialogBase, _center_on_screen, _screen_fit_size
from ui.workers import run_task_in_thread

LIVE_REFRESH_MS = 30_000  # 盤中資料更新間隔（盤中選股程式也是每 30 秒抓一次快照）


class StockDetailDialog(DialogBase):
    """雙擊「個股」分頁裡的股票時彈出：查本益比／殖利率／股價淨值比，以及最新一個
    交易日的三大法人買賣超。上櫃（TPEX）股票的本益比／殖利率改查 TPEX 官方端點
    （不吃 FinMind 額度，見 tradingnote_finmind.fetch_valuation）；上市（TWSE）
    股票、以及不分市場的三大法人買賣超，仍查 FinMind。查詢在背景執行緒跑
    （run_task_in_thread），避免網路延遲卡住整個視窗。「顯示完整籌碼面資訊」
    按鈕另外查一份更完整的資料（融資融券／外資持股／
    借券／停資停券／VPT／MFI／KD／MACD／均線／RSI，見 _on_show_full_detail），結果存進
    position_detail_cache.json（key 是 ticker）、共用 _render_detail_summary／
    DetailChartPanel 畫面邏輯；不點按鈕就不會多打完整籌碼查詢，避免瀏覽
    「個股」頁清單時無謂燒額度。"""

    def __init__(self, parent, ticker, name, finmind_token, market=None):
        super().__init__(parent)
        self.ticker = ticker
        self.name = name
        self.finmind_token = finmind_token
        self.market = market
        self.setWindowTitle(f"{ticker} {name}")
        self.setMinimumWidth(360)

        self.hero = QtWidgets.QFrame()
        self.hero.setProperty("stockHero", True)
        hero_layout = QtWidgets.QHBoxLayout(self.hero)
        hero_layout.setContentsMargins(16, 12, 16, 12)
        identity_layout = QtWidgets.QVBoxLayout()
        title = QtWidgets.QLabel(f"{name}　{ticker}")
        title.setProperty("header", True)
        market_label = QtWidgets.QLabel("興櫃" if market == "ESB" else (market or "市場未明"))
        market_label.setProperty("muted", True)
        identity_layout.addWidget(title)
        identity_layout.addWidget(market_label)
        theme_row = QtWidgets.QHBoxLayout()
        theme_row.setSpacing(6)
        theme_names = (getattr(parent, "_ticker_theme_map", {}) or {}).get(ticker)
        _render_theme_badges(theme_row, theme_names)
        identity_layout.addLayout(theme_row)
        hero_layout.addLayout(identity_layout)
        hero_layout.addStretch(1)
        price = getattr(parent, "snapshot", {}).get(ticker)
        price_text = (
            f"{price.close:,.2f}" if price is not None and price.close is not None else "—"
        )
        change_pct = _change_pct(price) if price is not None else None
        change_text = f"{change_pct:+.2f}%" if change_pct is not None else "今日漲跌 —"
        status = None if change_pct is None else ("positive" if change_pct >= 0 else "negative")
        self.hero_stat = StatCard(bordered=False)
        self.hero_stat.value_label.setAlignment(QtCore.Qt.AlignRight)
        self.hero_stat.change_label.setAlignment(QtCore.Qt.AlignRight)
        self.hero_stat.set_value(price_text, change=change_text, status=status)
        price_column = QtWidgets.QVBoxLayout()
        price_column.addWidget(self.hero_stat)
        # 盤中資料狀態（「盤中 10:32（玉山即時）」或未連線說明），見 _refresh_live
        self.live_label = IntradayStatusLabel(prefix="")
        self.live_label.setProperty("muted", True)
        self.live_label.setAlignment(QtCore.Qt.AlignRight)
        price_column.addWidget(self.live_label)
        hero_layout.addLayout(price_column)

        cached = load_position_detail_cache(app_paths.POSITION_DETAIL_CACHE_PATH, ticker) or {}
        self._cached_price_history = cached.get("price_history")
        self._db_last_date = db_last_price_date(app_paths.HISTORY_DB_PATH, ticker)
        technical = load_local_technical(app_paths.HISTORY_DB_PATH, ticker, self._cached_price_history)

        trend_row = QtWidgets.QHBoxLayout()
        trend_row.setSpacing(6)
        _populate_badge_row(
            trend_row,
            _stock_trend_badges(technical),
            empty_text="歷史資料不足，暫無法判斷趨勢／動能／量能。",
        )

        self.chip_row = QtWidgets.QHBoxLayout()
        self.chip_row.setSpacing(6)
        _populate_badge_row(
            self.chip_row, [], empty_text="查詢中...（需設定 FinMind token 才有籌碼動能資料）"
        )

        self.status_label = QtWidgets.QLabel("查詢中...")
        self.status_label.setWordWrap(True)
        self.status_label.setTextFormat(QtCore.Qt.RichText)

        self._layout = QtWidgets.QVBoxLayout(self)
        self._layout.setContentsMargins(20, 20, 20, 16)
        self._layout.addWidget(self.hero)
        self._layout.addLayout(trend_row)
        self._layout.addWidget(self.status_label)
        self._layout.addLayout(self.chip_row)
        self.local_technical_widget = TechnicalAnalysisWidget()
        self.local_technical_widget.set_data(technical)
        self.intraday_widget = IntradayChartWidget()
        self.main_tabs = QtWidgets.QTabWidget()
        self.main_tabs.addTab(self.local_technical_widget, "技術分析（日線）")
        self.main_tabs.addTab(self.intraday_widget, "分時走勢（今天）")
        self._layout.addWidget(self.main_tabs, 1)
        self.resize(900, 650)

        self.full_detail_button = QtWidgets.QPushButton("顯示完整籌碼面資訊")
        self.full_detail_button.clicked.connect(self._on_show_full_detail)
        if market == "ESB":
            self.full_detail_button.setEnabled(False)
            self.full_detail_button.setToolTip("興櫃沒有上市櫃這套籌碼端點")
        self._layout.addWidget(self.full_detail_button)
        self._full_detail_widgets_built = False

        close_btn = QtWidgets.QPushButton("關閉")
        close_btn.clicked.connect(self.accept)
        self._layout.addWidget(close_btn, alignment=QtCore.Qt.AlignRight)

        def fetch_both():
            if market == "ESB":
                return (None, None, None, None)
            return (
                fetch_valuation(ticker, finmind_token, market=market),
                fetch_institutional_investors(ticker, finmind_token),
                fetch_institutional_investors_history(ticker, finmind_token, lookback_days=60),
                fetch_margin_short_sale_history(ticker, finmind_token, lookback_days=20),
            )

        self._timer = run_task_in_thread(self, fetch_both, self._on_done, self._on_error)

        # 盤中資料：開視窗先抓一次，之後每 30 秒（視窗關掉就停）
        self._live_busy = False
        self._last_live = None   # 最近一次 (quote, candles, message, updated)，完整面板展開時補上
        self._live_timer = QtCore.QTimer(self)
        self._live_timer.setInterval(LIVE_REFRESH_MS)
        self._live_timer.timeout.connect(self._refresh_live)
        self._live_timer.start()
        self.finished.connect(self._live_timer.stop)
        self._refresh_live()

    # ---------- 盤中資料 ----------

    def _refresh_live(self):
        """背景向盤中選股程式要即時報價＋分時 K 線，並用即時價重算日線技術指標。
        上一次還沒回來就略過這次，避免盤中選股程式沒回應時請求越堆越多。"""
        if self._live_busy:
            return
        self._live_busy = True
        ticker, history, db_last = self.ticker, self._cached_price_history, self._db_last_date

        def work():
            quote = fetch_live_quote(ticker)
            candles = fetch_intraday_candles(ticker) if quote.ok else quote
            technical = None
            if quote.ok:
                merged = merge_live_price_history(history, quote.data, db_last)
                if merged and merged[-1].get("live"):
                    technical = load_local_technical(app_paths.HISTORY_DB_PATH, ticker, merged)
            return quote, candles, technical

        self._live_task = run_task_in_thread(self, work, self._on_live_done, self._on_live_error)

    def _apply_live_to_full_panel(self):
        if self._full_detail_widgets_built and self._last_live is not None:
            self.full_detail_panel.set_live(*self._last_live, db_last_date=self._db_last_date)

    def _on_live_done(self, result):
        self._live_busy = False
        quote, candles, technical = result
        if not quote.ok:
            self.live_label.set_status(*describe_connection(quote))
            self.intraday_widget.set_data(None, quote.message)
            self._last_live = (None, None, quote.message, None)
            self._apply_live_to_full_panel()
            return
        q = quote.data
        updated = format_time(q.get("time"))
        if q.get("last") is not None:
            pct = q.get("change_pct")
            self.hero_stat.set_value(
                f"{q['last']:,.2f}",
                change=f"{pct:+.2f}%" if pct is not None else "今日漲跌 —",
                status=None if pct is None else ("positive" if pct >= 0 else "negative"),
            )
        level, text, detail = describe_connection(quote)
        self.live_label.set_status(level, f"{text}｜{q.get('session') or ''} {q.get('date', '')} {updated}", detail)
        if technical is not None:
            self.local_technical_widget.set_data(technical)
        self.intraday_widget.set_data(candles.data, candles.message, updated)
        self._last_live = (q, candles.data, candles.message, updated)
        self._apply_live_to_full_panel()

    def _on_live_error(self, message):
        self._live_busy = False
        self.live_label.set_status("error", "盤中資料更新失敗", message)

    def _on_done(self, result):
        valuation, institutional, institutional_history, margin_history = result
        _populate_badge_row(
            self.chip_row,
            _chip_momentum_badges(institutional_history, margin_history),
            empty_text=(
                "興櫃沒有上市櫃籌碼資料。"
                if self.market == "ESB"
                else "籌碼資料不足（可能尚未設定 FinMind token，或該股票暫無資料）。"
            ),
        )
        metrics = []
        if self.market == "ESB" and valuation is None:
            valuation_date = "興櫃沒有上市櫃本益比"
            metrics.extend((("PER", "—"), ("PBR", "—"), ("殖利率", "—")))
        elif valuation is None:
            valuation_date = "估值資料不足"
            metrics.extend((("PER", "—"), ("PBR", "—"), ("殖利率", "—")))
        else:
            per = valuation["per"]
            pbr = valuation["pbr"]
            yield_pct = valuation["dividend_yield"]
            valuation_date = f"估值日期 {valuation['date']}"
            metrics.extend(
                (
                    ("PER", f"{per:.2f}" if per is not None else "—"),
                    ("PBR", f"{pbr:.2f}" if pbr is not None else "—"),
                    ("殖利率", f"{yield_pct:.2f}%" if yield_pct is not None else "—"),
                )
            )
        metric_html = "".join(
            f"<td width='150'><span style='color:{COLOR_MUTED}'>{label}</span><br>"
            f"<span style='font-size:18px;font-weight:600'>{value}</span></td>"
            for label, value in metrics
        )
        if self.market == "ESB" and institutional is None:
            institution_html = "興櫃沒有三大法人買賣超端點"
        elif institutional is None:
            institution_html = "三大法人買賣超：資料不足"
        else:
            items = []
            for row in institutional["breakdown"]:
                color = gain_loss_color(row["net"])
                items.append(
                    f"<span style='color:{color}'>{row['label']} {row['net']:+,}</span>"
                )
            institution_html = (
                f"三大法人淨買賣（{institutional['date']}，股）　" + "　".join(items)
            )
        self.status_label.setText(
            f"<table cellspacing='4'><tr>{metric_html}</tr></table>"
            f"<div style='color:{COLOR_MUTED};margin-top:4px'>{valuation_date}</div>"
            f"<div style='margin-top:10px'>{institution_html}</div>"
        )
        self._notify_finmind_call()

    def _on_error(self, message):
        self.status_label.setText(
            f"查詢失敗：{message}\n\n"
            "可能原因：FinMind token 未設定或已失效、"
            "已超過免費額度，或該股票暫無此資料。"
        )
        _populate_badge_row(
            self.chip_row, [], empty_text="籌碼資料查詢失敗，暫無法判斷籌碼動能。"
        )
        self._notify_finmind_call()

    def _notify_finmind_call(self):
        update = getattr(self.parent(), "update_finmind_count_label", None)
        if update is not None:
            update()

    def _build_full_detail_widgets(self):
        """第一次按下「顯示完整籌碼面資訊」時才建立這些 widget，插在按鈕跟
        關閉鈕之間。文字摘要固定顯示在上方，圖表區塊用 DetailChartPanel
        （10 個分頁，延遲建立——見該類別docstring），不用像 QScrollArea 那樣
        把多張圖疊起來捲動瀏覽；同時把視窗放大到看得下內容的尺寸（初始只有
        一行狀態文字時不需要這麼大）。"""
        self.full_detail_label = QtWidgets.QLabel("")
        self.full_detail_label.setWordWrap(True)
        # 完整摘要已包含基本估值與法人資訊，展開後收起上方簡版以免重複並節省高度。
        self.status_label.setVisible(False)
        # 完整面板也有「技術分析」「分時走勢」分頁，收起上方的同名分頁以免重複
        self.main_tabs.setVisible(False)

        self.full_detail_panel = DetailChartPanel()

        insert_at = self._layout.indexOf(self.full_detail_button) + 1
        self._layout.insertWidget(insert_at, _detail_summary_scroll(self.full_detail_label))
        self._layout.insertWidget(insert_at + 1, self.full_detail_panel.tabs, 1)
        self._full_detail_widgets_built = True
        self._apply_live_to_full_panel()
        width, height = _screen_fit_size(self, preferred_width=1100, preferred_height=820, ratio=0.9)
        self.setMinimumSize(min(640, width), min(300, height))
        self.resize(width, height)
        _center_on_screen(self)

    def _on_show_full_detail(self):
        if not self._full_detail_widgets_built:
            self._build_full_detail_widgets()

        self.full_detail_button.setEnabled(False)
        self.full_detail_button.setText("查詢中...")
        # 股票身分與即時價格已在上方 hero 區呈現，詳細摘要不再重複一次標題。
        header = ""

        # 先顯示上次永久存下來的結果（有的話），背景照樣重打一次 FinMind 拿最新資料。
        cached = load_position_detail_cache(app_paths.POSITION_DETAIL_CACHE_PATH, self.ticker)
        if cached is not None:
            note = f"（上次查詢：{_format_fetched_at(cached['fetched_at'])}，背景更新中...）"
            _render_detail_summary(self.full_detail_label, header, cached, note)
            self.full_detail_panel.set_data(cached)
        else:
            self.full_detail_label.setText(f"{header}\n\nFinMind 查詢中...")
            self.full_detail_panel.clear()

        def fetch():
            data = fetch_position_detail(self.ticker, self.finmind_token, market=self.market)
            save_position_detail_cache(app_paths.POSITION_DETAIL_CACHE_PATH, self.ticker, data)
            return data

        self._full_detail_timer = run_task_in_thread(
            self,
            fetch,
            lambda result: self._on_full_detail_done(header, result),
            lambda message: self._on_full_detail_error(header, message, cached),
        )

    def _on_full_detail_done(self, header, data):
        self.full_detail_button.setEnabled(True)
        self.full_detail_button.setText("重新整理完整籌碼面資訊")
        _render_detail_summary(self.full_detail_label, header, data)
        self.full_detail_panel.set_data(data)
        self._notify_finmind_call()

    def _on_full_detail_error(self, header, message, cached):
        self.full_detail_button.setEnabled(True)
        # 有上次快取就繼續顯示它＋「背景更新失敗」提示，不要把已經在畫面上的
        # 舊資料清空。
        if cached is not None:
            self.full_detail_button.setText("重新整理完整籌碼面資訊")
            note = (
                f"（背景更新失敗：{message}；顯示上次查詢結果 "
                f"{_format_fetched_at(cached['fetched_at'])}）"
            )
            _render_detail_summary(self.full_detail_label, header, cached, note)
            self.full_detail_panel.set_data(cached)
        else:
            self.full_detail_button.setText("顯示完整籌碼面資訊")
            self.full_detail_label.setText(
                f"{header}\n\nFinMind 查詢失敗：{message}\n\n"
                "可能原因：FinMind token 未設定或已失效、已超過免費額度，或該股票暫無此資料。"
            )
        self._notify_finmind_call()


class IndustryTopStocksDialog(DialogBase):
    """點擊「資金流向分析」頁的族群泡泡／熱度清單時彈出的小視窗，顯示該群組
    近 days 個交易日累積成交金額前 N 大成分股（市值資料的代理指標，見
    get_industry_top_stocks_range；N 不足時全部顯示），並附上近日成交量／均量／
    本益比。純本地資料（daily_prices／valuation_history 快取），不打任何
    API，開啟即顯示。days 來自資金流向頁最上方的共用期間，讓累積成交金額與
    近日均量都跟畫面上看到的分析口徑一致；本益比則取既有最新估值快取。"""

    def __init__(self, parent, group_name, top_stocks, days, holder_changes=None, holder_dates=None):
        super().__init__(parent)
        holder_changes = holder_changes or {}
        self.setWindowTitle(
            f"{group_name}　近 {days} 日成交金額前 {len(top_stocks)} 大成分股"
        )
        self.setMinimumWidth(420)

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 12)

        if top_stocks:
            first = top_stocks[0]
            layout.addWidget(QtWidgets.QLabel(
                f"分析期間：{first.get('start_date', '')} ～ {first.get('end_date', '')}；"
                "1 日採當日漲跌，量比均量不含截止日。"
            ))
        table = QtWidgets.QTableWidget(len(top_stocks), 10)
        table.setHorizontalHeaderLabels(
            [
                "代號",
                "名稱",
                "現價",
                "累積漲跌%",
                "累積成交金額(億)",
                "近日量(張)",
                "均量(張)",
                "本益比",
                "EPS",
                "大戶占比Δ(pp)",
            ]
        )
        table.verticalHeader().setVisible(False)
        table.setAlternatingRowColors(True)
        table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        table.setSelectionMode(QtWidgets.QAbstractItemView.NoSelection)
        for row, stock in enumerate(top_stocks):
            holder = holder_changes.get(stock["ticker"])
            change_pct = stock["change_pct"]
            change_str = f"{change_pct:+.2f}%" if change_pct is not None else f"實際有 {stock.get('actual_days', 0)}／需要 {stock.get('required_days', days)} 個交易日（價格不足）"
            color = gain_loss_color(change_pct or 0)
            avg_volume = stock["avg_volume"]
            per = stock["per"]
            eps = stock["close"] / per if per and stock["close"] is not None else None
            values = [
                stock["ticker"],
                stock["name"] or "-",
                f"{stock['close']:.2f}" if stock["close"] is not None else "資料不足",
                change_str,
                f"{stock['trading_value'] / 1e8:,.2f}",
                f"{stock['today_volume'] / 1000:,.0f}" if stock["today_volume"] is not None else "-",
                f"{avg_volume / 1000:,.0f}" if avg_volume is not None else f"實際有 {stock.get('actual_volume_days', 0)}／需要 {stock.get('required_volume_days', days)} 個歷史交易日",
                f"{per:.2f}" if per is not None else "N/A",
                f"{eps:.2f}" if eps is not None else "N/A",
                f"{holder['delta']:+.2f}" if holder else "—",
            ]
            for col, value in enumerate(values):
                item = QtWidgets.QTableWidgetItem(value)
                if col in (0, 2, 3, 4, 5, 6, 7, 8, 9):
                    item.setTextAlignment(QtCore.Qt.AlignCenter)
                if col == 3 and change_pct is not None:
                    item.setForeground(QtGui.QColor(color))
                if col == 9:
                    if holder:
                        item.setForeground(QtGui.QColor(gain_loss_color(holder["delta"])))
                        item.setToolTip(
                            f"400 張以上大戶持股 {holder['base']:.2f}%（{holder_dates[0]}）→ "
                            f"{holder['latest']:.2f}%（{holder_dates[1]}）")
                    else:
                        item.setToolTip("沒有區間前後兩週的集保資料，可在「個股資金流入前 50 名」按「補集保大戶歷史…」補資料")
                table.setItem(row, col, item)
        table.resizeColumnsToContents()
        _, height_cap = _screen_fit_size(self, preferred_height=760, ratio=0.8)
        table.setFixedHeight(min(height_cap, 36 + table.rowCount() * 30))
        layout.addWidget(table)

        close_btn = QtWidgets.QPushButton("關閉")
        close_btn.clicked.connect(self.accept)
        layout.addWidget(close_btn, alignment=QtCore.Qt.AlignRight)
        _center_on_screen(self)
