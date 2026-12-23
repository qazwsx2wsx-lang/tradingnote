"""「資金流向分析」分頁（泡泡圖、法人方向、資金動向清單、個股資金流入、量比異常）。

以 mixin 形式併入 tradingnote_gui.TradingNoteWindow；方法直接使用視窗的 self 狀態。"""

import html
import urllib.parse
from datetime import date

from PySide6 import QtCore, QtGui, QtWidgets

from tradingnote_concepts import CLASSIFICATION_INDUSTRY, CLASSIFICATION_LABELS, CLASSIFICATION_VALUE_CHAIN_LEAF
import tradingnote_chips as chips
import tradingnote_institutional_history as ih
import tradingnote_momentum_screen as momentum
import tradingnote_screener as screener
from tradingnote_flow import FlowPeriod
from tradingnote_history import VOLUME_RATIO_TIERS, get_available_dates, get_data_revision, get_industry_map
from tradingnote_tasks import run_background_task

from ui import app_paths
from ui.badges import _flow_momentum_insight
from ui.charts.flow_chart import (
    FlowChartWidget,
    compute_strength_ranking,
    populate_strength_chart,
    _populate_institutional_direction_chart,
    populate_flow_chart,
)
from ui.charts.base import new_plot
from ui.components.insight_card import InsightCard
from ui.components.section_card import SectionCard
from ui.components.signal_badge import SignalBadge
from ui.components.stat_card import StatCard
from ui.dialogs.tdcc_backfill import TdccBackfillDialog
from ui.dialogs.stock_detail import IndustryTopStocksDialog, StockDetailDialog
from ui.dialogs.trading_date import TradingDateDialog
from ui.format import gain_loss_color
from ui.theme import (
    COLOR_ACCENT,
    COLOR_GAIN,
    COLOR_LOSS,
    COLOR_MUTED,
    COLOR_TEXT,
    COLOR_WARNING,
    ENTITY_COLORS,
    SERIES_PALETTE,
)
from ui.widgets import _set_standard_icon


class FlowTabMixin:
    """TradingNoteWindow 的「資金流向分析」分頁方法。"""

    # ---------- 資金流向分析頁 ----------

    def _build_flow_tab(self):
        # 外層保留一層 QScrollArea 作為小視窗／高 DPI 的最後防線；主要內容改用
        # 「分類按鍵＋單一內容頁」呈現，避免泡泡圖、產業清單、個股清單與爆量
        # 清單同時垂直堆疊，讓資金流向頁不必長距離捲動。
        outer_layout = QtWidgets.QVBoxLayout(self.flow_tab)
        outer_layout.setContentsMargins(0, 0, 0, 0)

        scroll = QtWidgets.QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAsNeeded)
        scroll.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarAsNeeded)
        outer_layout.addWidget(scroll)

        content = QtWidgets.QWidget()
        scroll.setWidget(content)
        layout = QtWidgets.QVBoxLayout(content)
        layout.setContentsMargins(10, 10, 10, 10)

        self.flow_period = FlowPeriod(
            "0001-01-01", 5
        )

        toolbar = QtWidgets.QHBoxLayout()
        toolbar.addWidget(QtWidgets.QLabel("流向區間："))
        self.flow_date_button = QtWidgets.QPushButton()
        _set_standard_icon(
            self.flow_date_button,
            QtWidgets.QStyle.SP_FileDialogDetailedView,
            "選擇流向區間",
        )
        self.flow_date_button.clicked.connect(self._open_flow_date_picker)
        toolbar.addWidget(self.flow_date_button)

        toolbar.addSpacing(16)
        toolbar.addWidget(QtWidgets.QLabel("分類方式："))
        self.flow_classification_combo = QtWidgets.QComboBox()
        for classification_mode, label in CLASSIFICATION_LABELS.items():
            if classification_mode == CLASSIFICATION_VALUE_CHAIN_LEAF:
                available = bool(self._classification_catalog.value_chain_scopes)
            else:
                available = bool(
                    self._classification_catalog.groups(classification_mode)
                )
            if classification_mode != CLASSIFICATION_INDUSTRY and not available:
                continue
            self.flow_classification_combo.addItem(label, classification_mode)
        self.flow_classification_combo.currentIndexChanged.connect(
            self._on_flow_classification_changed
        )
        toolbar.addWidget(self.flow_classification_combo)

        self.flow_classification_scope_label = QtWidgets.QLabel("主鏈：")
        self.flow_classification_scope_combo = QtWidgets.QComboBox()
        for scope in self._classification_catalog.value_chain_scopes:
            self.flow_classification_scope_combo.addItem(scope, scope)
        self.flow_classification_scope_combo.currentIndexChanged.connect(
            lambda _: self.refresh_flow_tab()
        )
        self.flow_classification_scope_label.setVisible(False)
        self.flow_classification_scope_combo.setVisible(False)
        toolbar.addWidget(self.flow_classification_scope_label)
        toolbar.addWidget(self.flow_classification_scope_combo)

        toolbar.addSpacing(16)
        toolbar.addWidget(QtWidgets.QLabel("泡泡圖模式："))
        self.flow_bubble_mode_combo = QtWidgets.QComboBox()
        self.flow_bubble_mode_combo.addItem("動能象限（漲跌% × 量比）", "momentum")
        self.flow_bubble_mode_combo.addItem("估值象限（PER/PBR × 資金熱度）", "valuation")
        self.flow_bubble_mode_combo.addItem("主力同步買超（三大法人方向一致）", "institutional_sync")
        self.flow_bubble_mode_combo.currentIndexChanged.connect(self._on_flow_bubble_mode_changed)
        toolbar.addWidget(self.flow_bubble_mode_combo)

        self.flow_valuation_metric_combo = QtWidgets.QComboBox()
        self.flow_valuation_metric_combo.addItem("本益比 PER", "per")
        self.flow_valuation_metric_combo.addItem("股價淨值比 PBR", "pbr")
        self.flow_valuation_metric_combo.currentIndexChanged.connect(lambda _: self.refresh_flow_tab())
        self.flow_valuation_metric_combo.setVisible(False)
        toolbar.addWidget(self.flow_valuation_metric_combo)

        toolbar.addStretch(1)
        layout.addLayout(toolbar)
        self._update_flow_date_button()

        section_bar = QtWidgets.QHBoxLayout()
        section_bar.setSpacing(6)
        section_bar.addWidget(QtWidgets.QLabel("顯示分類："))
        self.flow_section_group = QtWidgets.QButtonGroup(self)
        self.flow_section_group.setExclusive(True)
        self.flow_section_buttons = []

        self.flow_section_stack = QtWidgets.QStackedWidget()
        self.flow_section_stack.setSizePolicy(
            QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Expanding
        )

        sections = (
            ("最強族群", self._build_flow_strength_section),
            ("族群泡泡圖", self._build_flow_chart_section),
            ("法人方向", self._build_institutional_direction_section),
            ("族群熱度排行", self._build_flow_list_section),
            ("資金流入前 50", self._build_stock_capital_flow_section),
            ("每日選股", self._build_screener_section),
            ("量價法人", self._build_momentum_section),
            ("個股爆量", self._build_volume_outliers_section),
            ("法人資金流去哪？", self._build_institutional_flow_page_section),
        )
        for index, (label, builder) in enumerate(sections):
            button = QtWidgets.QPushButton(label)
            button.setCheckable(True)
            button.setAutoExclusive(True)
            button.setProperty("flowSectionButton", True)
            button.clicked.connect(
                lambda _checked, page_index=index: self.flow_section_stack.setCurrentIndex(
                    page_index
                )
            )
            self.flow_section_group.addButton(button, index)
            self.flow_section_buttons.append(button)
            section_bar.addWidget(button)

            page = QtWidgets.QWidget()
            page_layout = QtWidgets.QVBoxLayout(page)
            page_layout.setContentsMargins(0, 8, 0, 0)
            builder(page_layout)
            self.flow_section_stack.addWidget(page)

        section_bar.addStretch(1)
        layout.addLayout(section_bar)
        layout.addWidget(self.flow_section_stack, 1)
        self.flow_section_buttons[0].setChecked(True)

    def _build_institutional_flow_page_section(self, layout):
        # 原本是左側導覽的獨立頁，整頁原樣嵌進來（自帶工具列／捲動區）。
        # 外層已是 QScrollArea，內頁給足最小高度才不會被壓成一條。
        self.institutional_flow_tab.setMinimumHeight(780)
        layout.addWidget(self.institutional_flow_tab, 1)

    def _build_institutional_direction_section(self, layout):
        card = SectionCard(
            title="三大法人族群調整方向",
            description=(
                "每張圖獨立顯示該法人的前八大族群：右側為買超、左側為賣超。"
                "方向採交易所實際淨買賣股數，淨額以當日收盤價估算。"
            ),
        )
        self.institutional_direction_date_label = QtWidgets.QLabel("資料尚未載入")
        self.institutional_direction_date_label.setProperty("muted", True)
        card.header_row.addWidget(self.institutional_direction_date_label)

        chart_row = QtWidgets.QHBoxLayout()
        chart_row.setSpacing(8)
        self.institutional_direction_charts = []
        for _title in ("外資", "投信", "自營商"):
            chart = new_plot(min_height=260, grid="x", interaction="static")
            chart.setMinimumWidth(180)
            chart_row.addWidget(chart, 1)
            self.institutional_direction_charts.append(chart)
        card.body_layout.addLayout(chart_row, 1)
        layout.addWidget(card, 1)

    def _refresh_institutional_direction(self, dashboard):
        rows = dashboard.institutional_flow
        data_date = max((row.date for row in rows if row.date), default="—")
        covered = max((row.covered_stocks for row in rows), default=0)
        self.institutional_direction_date_label.setText(
            f"資料日 {data_date}・單一族群最多涵蓋 {covered} 檔"
        )
        for chart, (value_attr, title) in zip(
            self.institutional_direction_charts,
            (
                ("foreign_value", "外資"),
                ("trust_value", "投信"),
                ("dealer_value", "自營商"),
            ),
        ):
            _populate_institutional_direction_chart(chart, rows, value_attr, title)

    def _build_flow_strength_section(self, layout):
        """最強族群排行：進頁面先看這張找出誰最強（法人權重最高），再到「族群泡泡圖」
        看散佈位置來理解原因。"""
        header = QtWidgets.QLabel("最強族群排行")
        header.setProperty("header", True)
        layout.addWidget(header)
        self.flow_strength_warning = QtWidgets.QLabel()
        self.flow_strength_warning.setWordWrap(True)
        self.flow_strength_warning.setTextFormat(QtCore.Qt.RichText)
        self.flow_strength_warning.setVisible(False)
        layout.addWidget(self.flow_strength_warning)
        self.flow_strength_legend = QtWidgets.QLabel()
        self.flow_strength_legend.setTextFormat(QtCore.Qt.RichText)
        layout.addWidget(self.flow_strength_legend)
        self.flow_strength_chart = new_plot(min_height=380, grid="x", interaction="static")
        layout.addWidget(self.flow_strength_chart, 1)

    def _institutional_coverage_note(self, dashboard):
        """法人資料實際涵蓋的日期說明；沒有任何歷史資料時回傳 None。"""
        dates = getattr(dashboard, "institutional_dates", ())
        if not dates:
            return None
        total = len(dashboard.period.actual_dates)
        span = dates[0] if len(dates) == 1 else f"{dates[0]}～{dates[-1]}"
        note = f"法人資料 {span}（{len(dates)}／{total} 日）"
        if len(dates) < total:
            note += f"；{'、'.join(dashboard.institutional_missing_dates)} 尚未公布"
        return note

    def _refresh_flow_strength(self, dashboard):
        note = self._institutional_coverage_note(dashboard)
        inst_part = (
            f'<span style="color:{ENTITY_COLORS["外資"]};">■ 法人買超 50%</span>　'
            if note else
            f'<span style="color:{COLOR_MUTED};">■ 法人買超（無歷史資料，未計入）</span>　'
        )
        self.flow_strength_legend.setText(
            inst_part
            + f'<span style="color:{SERIES_PALETTE[1]};">■ 價格動能{" 30%" if note else ""}</span>　'
            + f'<span style="color:{SERIES_PALETTE[2]};">■ 量能{" 20%" if note else ""}</span>'
        )
        if note is None:
            self.flow_strength_warning.setText(
                f'<span style="color:{COLOR_WARNING};">⚠ 沒有此區間的歷史法人資料，'
                "排行暫以價格動能＋量能計算。請到「法人資金流去哪？」按「更新法人資料」。</span>"
            )
            self.flow_strength_warning.setVisible(True)
        else:
            self.flow_strength_warning.setText(
                f'<span style="color:{COLOR_MUTED};">{note}</span>'
            )
            self.flow_strength_warning.setVisible(True)
        populate_strength_chart(
            self.flow_strength_chart,
            compute_strength_ranking(dashboard),
            on_industry_click=self._on_industry_bubble_clicked,
        )

    def _build_flow_chart_section(self, layout):
        self.flow_chart_header = QtWidgets.QLabel("官方產業資金流向圖")
        self.flow_chart_header.setProperty("header", True)
        layout.addWidget(self.flow_chart_header)
        summary_row = QtWidgets.QHBoxLayout()
        summary_row.setSpacing(8)
        self.flow_summary_cards = []
        for title in ("今日偏流入", "今日偏流出", "成交最活躍"):
            card = StatCard(title=title)
            summary_row.addWidget(card, 1)
            self.flow_summary_cards.append(card)
        layout.addLayout(summary_row)
        layout.addSpacing(8)

        # 今日重點：直接列出值得關注／需留意象限的前幾名，點名稱＝點泡泡（看成分股）。
        self.flow_picks_label = QtWidgets.QLabel()
        self.flow_picks_label.setTextFormat(QtCore.Qt.RichText)
        self.flow_picks_label.setWordWrap(True)
        self.flow_picks_label.setOpenExternalLinks(False)
        self.flow_picks_label.linkActivated.connect(
            lambda name: self._on_industry_bubble_clicked(urllib.parse.unquote(name))
        )
        layout.addWidget(self.flow_picks_label)
        layout.addSpacing(8)

        self.flow_insight_card = InsightCard("資料載入中...", tone="neutral")
        layout.addWidget(self.flow_insight_card)
        layout.addSpacing(4)

        legend_row = QtWidgets.QHBoxLayout()
        legend_row.setSpacing(6)
        # 圖例徽章文字依泡泡圖模式而變（見 _on_flow_bubble_mode_changed）：
        # 動能/估值模式代表當日量價方向，主力同步買超模式代表三大法人一致性。
        self.flow_direction_badge_positive = SignalBadge("偏流入", tone="positive")
        self.flow_direction_badge_negative = SignalBadge("偏流出", tone="negative")
        self.flow_direction_badge_neutral = SignalBadge("中性", tone="neutral")
        legend_row.addWidget(self.flow_direction_badge_positive)
        legend_row.addWidget(self.flow_direction_badge_negative)
        legend_row.addWidget(self.flow_direction_badge_neutral)
        legend_row.addStretch(1)
        layout.addLayout(legend_row)
        layout.addSpacing(4)

        self.flow_chart_hint = QtWidgets.QLabel(
            "泡泡顏色＝今日方向（可能與象限的區間狀態不同）、大小＝資金比重；標名的是值得關注象限的大型族群，"
            "其餘淡化，滑鼠移至泡泡查看數值。"
        )
        self.flow_chart_hint.setProperty("muted", True)
        self.flow_chart_hint.setWordWrap(True)
        layout.addWidget(self.flow_chart_hint)
        layout.addSpacing(8)
        self.flow_chart = FlowChartWidget()
        self.flow_chart.setMinimumHeight(420)
        layout.addWidget(self.flow_chart, 1)

    def _update_flow_date_button(self):
        period = self.flow_period.resolve(app_paths.HISTORY_DB_PATH, self.snapshot)
        start = period.actual_dates[0] if period.actual_dates else period.start_date
        self.flow_date_button.setText(
            f"{start} ～ {period.end_date} · 近 {period.trading_days} 日"
        )

        self.flow_date_button.setToolTip(
            f"實際有 {len(period.actual_dates)}／需要 {period.trading_days} 個交易日；點擊選日期"
        )

    def _on_flow_bubble_mode_changed(self, _index):
        is_valuation = self.flow_bubble_mode_combo.currentData() == "valuation"
        self.flow_valuation_metric_combo.setVisible(is_valuation)
        if self.flow_bubble_mode_combo.currentData() == "institutional_sync":
            self.flow_direction_badge_positive.set_text_and_tone("主力同步買超", "positive")
            self.flow_direction_badge_negative.set_text_and_tone("主力同步賣超", "negative")
            self.flow_direction_badge_neutral.set_text_and_tone("方向不一致", "neutral")
        else:
            self.flow_direction_badge_positive.set_text_and_tone("偏流入", "positive")
            self.flow_direction_badge_negative.set_text_and_tone("偏流出", "negative")
            self.flow_direction_badge_neutral.set_text_and_tone("中性", "neutral")
        self.refresh_flow_tab()

    def _flow_classification_mode(self):
        return self.flow_classification_combo.currentData() or CLASSIFICATION_INDUSTRY

    def _flow_classification_scope(self):
        if self._flow_classification_mode() != CLASSIFICATION_VALUE_CHAIN_LEAF:
            return None
        return self.flow_classification_scope_combo.currentData()

    def _on_flow_classification_changed(self, _index):
        show_scope = self._flow_classification_mode() == CLASSIFICATION_VALUE_CHAIN_LEAF
        self.flow_classification_scope_label.setVisible(show_scope)
        self.flow_classification_scope_combo.setVisible(show_scope)
        self.refresh_flow_tab()

    def _open_flow_date_picker(self):
        end_date = max((p.date for p in self.snapshot.values() if p.date), default=date.today().isoformat())
        valid_dates = sorted(set(d for d in get_available_dates(app_paths.HISTORY_DB_PATH) if d <= end_date)
                             | {p.date for p in self.snapshot.values() if p.date and p.date <= end_date})
        dialog = TradingDateDialog(self, valid_dates, "選擇流向區間起始日期")
        if dialog.exec() == QtWidgets.QDialog.Accepted and dialog.selected_date:
            days = max(1, sum(d >= dialog.selected_date for d in valid_dates))
            self.flow_period = FlowPeriod(dialog.selected_date, days)
            self._update_flow_date_button()
            self.refresh_flow_tab()

    def _refresh_flow_on_revision(self):
        if get_data_revision(app_paths.HISTORY_DB_PATH) != getattr(self, "_flow_data_revision", None):
            self.refresh_flow_tab()

    def refresh_flow_tab(self):
        """啟動（或排入佇列）一次背景資金流向分析；實際套用結果見
        _apply_flow_dashboard。呼叫這個方法本身不會卡住主執行緒。"""
        self._flow_refresh_pending_request = (
            self.snapshot,
            self.flow_period,
            self.flow_bubble_mode_combo.currentData(),
            self.flow_valuation_metric_combo.currentData(),
            self._flow_classification_mode(),
            self._flow_classification_scope(),
        )
        if self._flow_refresh_in_flight:
            return
        self._start_flow_refresh()

    def _start_flow_refresh(self):
        (
            snapshot,
            period,
            bubble_mode,
            valuation_metric,
            classification_mode,
            classification_scope,
        ) = self._flow_refresh_pending_request
        self._flow_refresh_pending_request = None
        self._flow_refresh_in_flight = True
        self._flow_data_revision = get_data_revision(app_paths.HISTORY_DB_PATH)

        def work(_cancel_event, _emit_progress):
            return self.flow_service.analyze(
                snapshot,
                period,
                bubble_mode=bubble_mode,
                valuation_metric=valuation_metric,
                classification_mode=classification_mode,
                classification_scope=classification_scope,
            )

        def on_done(dashboard):
            self._apply_flow_dashboard(dashboard, classification_mode, bubble_mode, valuation_metric)
            self._flow_refresh_in_flight = False
            if self._flow_refresh_pending_request is not None:
                self._start_flow_refresh()

        def on_error(message):
            self._flow_refresh_in_flight = False
            QtWidgets.QMessageBox.warning(self, "錯誤", f"資金流向分析失敗：{message}")
            if self._flow_refresh_pending_request is not None:
                self._start_flow_refresh()

        # 見 _load_stock_trend_badges 同樣的註解：一定要留住回傳值，否則
        # BackgroundTask 可能在背景執行緒做完之前就被回收，callback 不會被呼叫。
        self._flow_refresh_task = run_background_task(self, work, on_done, on_error)

    def _apply_flow_dashboard(self, dashboard, classification_mode, bubble_mode, valuation_metric):
        classification_label = CLASSIFICATION_LABELS[classification_mode]
        overlapping_groups = classification_mode != CLASSIFICATION_INDUSTRY
        period = dashboard.period
        self._display_flow_period = period
        self._update_flow_date_button()
        data_date = period.end_date or "資料日期未明"
        self.flow_chart_header.setText(
            f"{classification_label}資金流向圖　·　{data_date}"
        )
        if bubble_mode == "institutional_sync":
            self.flow_chart_hint.setText(
                "泡泡顏色＝三大法人同步方向（見上方圖例）；"
                "僅反映最新一筆三大法人資料，不受「流向區間」影響；"
                "滑鼠移至泡泡可看外資／投信／自營商個別金額。"
            )
        elif overlapping_groups:
            self.flow_chart_hint.setText(
                "泡泡顏色＝今日量價方向（見上方圖例），象限＝區間狀態，兩者可能不同；"
                "泡泡大小為成交涵蓋率。概念可重疊，各群組合計可能"
                "超過 100%。先看淡色象限判斷區間狀態，滑鼠移至泡泡可看完整數值。"
            )
        else:
            self.flow_chart_hint.setText(
                "泡泡顏色＝今日量價方向（見上方圖例），象限＝區間狀態，兩者可能不同；"
                "泡泡大小為成交佔比。先看淡色象限判斷區間狀態，"
                "滑鼠移至泡泡可看完整數值與象限解讀。"
            )
        if bubble_mode != "institutional_sync" and not period.sufficient:
            self.flow_chart_hint.setText(self.flow_chart_hint.text() +
                f" 實際有 {len(period.actual_dates)}／需要 {period.trading_days} 個交易日。")
        stale_count = sum(p.date != period.end_date for p in self.snapshot.values())
        if stale_count:
            self.flow_chart_hint.setText(self.flow_chart_hint.text() +
                f" {stale_count} 檔來源日期與截止日不同，未混用其價格計算。")
        picks = populate_flow_chart(
            self.flow_chart,
            app_paths.HISTORY_DB_PATH,
            self.snapshot,
            avg_days=period.trading_days,
            on_industry_click=self._on_industry_bubble_clicked,
            mode=bubble_mode,
            valuation_metric=valuation_metric,
            dashboard=dashboard,
            classification_label=classification_label,
            overlapping_groups=overlapping_groups,
        )
        self._refresh_flow_picks(picks)
        self._refresh_flow_strength(dashboard)
        self._refresh_flow_summary(dashboard)
        self._refresh_institutional_direction(dashboard)
        self.refresh_flow_list(dashboard)
        self.refresh_stock_capital_flow_list(dashboard)
        self._refresh_screener_if_stale()
        self._refresh_momentum_if_stale()
        self.refresh_volume_outliers_list(dashboard)

    def _refresh_flow_picks(self, picks):
        def links(names):
            return "　".join(
                f'<a href="{urllib.parse.quote(name)}" style="color:{COLOR_TEXT};">{html.escape(name)}</a>'
                for name in names
            ) or "—"

        if not picks or not picks.get("focus_name"):
            self.flow_picks_label.setText("")
            return
        self.flow_picks_label.setText(
            f'<b style="color:{COLOR_GAIN};">值得關注・{picks["focus_name"]}</b>　{links(picks["focus"])}<br>'
            f'<b style="color:{COLOR_MUTED};">需留意・{picks["avoid_name"]}</b>　{links(picks["avoid"])}'
        )

    def _refresh_flow_summary(self, dashboard):
        """用既有 dashboard 更新三張摘要卡，不觸發額外 DB 或網路工作。"""
        rows = [
            row
            for row in dashboard.industry_flow
            if row.daily_change_pct is not None
        ]
        inflow = [row for row in rows if row.daily_change_pct >= 0.05]
        outflow = [row for row in rows if row.daily_change_pct <= -0.05]
        active = max(
            (row for row in rows if row.turnover_ratio is not None),
            key=lambda row: row.turnover_ratio,
            default=None,
        )
        self.flow_summary_cards[0].set_value(f"{len(inflow)} 個族群", status="positive")
        self.flow_summary_cards[1].set_value(f"{len(outflow)} 個族群", status="negative")
        if active is None:
            self.flow_summary_cards[2].set_value("—")
        else:
            self.flow_summary_cards[2].set_value(
                f"{active.industry}　{active.turnover_ratio:.2f}×"
            )
        headline, detail, tone = _flow_momentum_insight(rows)
        self.flow_insight_card.set_content(headline, detail=detail, tone=tone)

    def _show_industry_top_stocks(self, industry):
        period = self.flow_period
        top_stocks = self.flow_service.get_group_top_stocks(
            self.snapshot,
            period,
            industry,
            classification_mode=self._flow_classification_mode(),
            classification_scope=self._flow_classification_scope(),
            top_n=30,
        )
        resolved = period.resolve(app_paths.HISTORY_DB_PATH, self.snapshot)
        holder_changes, holder_dates = chips.big_holder_changes(
            app_paths.HISTORY_DB_PATH, [row["ticker"] for row in top_stocks],
            resolved.actual_dates[0] if resolved.actual_dates else resolved.start_date,
            resolved.end_date or resolved.start_date,
        )
        IndustryTopStocksDialog(
            self, industry, top_stocks, days=period.trading_days,
            holder_changes=holder_changes, holder_dates=holder_dates,
        ).exec()

    def _on_industry_bubble_clicked(self, industry):
        # 泡泡圖本身就是共用流向期間的視覺化，點擊彈出的成分股
        # 清單也該用同一個區間的累積成交金額，跟泡泡代表的資料口徑一致。
        self._show_industry_top_stocks(industry)

    def _on_flow_list_item_clicked(self, industry):
        # 所有資金流向小分類共用最上方的流向區間，避免泡泡圖、排行與成分股
        # 彈窗使用不同的日期口徑。
        self._show_industry_top_stocks(industry)

    # ---------- 資金動向清單（與泡泡圖共用最上方的流向區間） ----------

    def _build_flow_list_section(self, layout):
        header = QtWidgets.QLabel("資金動向清單")
        header.setProperty("header", True)
        layout.addWidget(header)
        layout.addSpacing(4)

        self.flow_list_hint = QtWidgets.QLabel(
            "資料區間與上方「流向區間」一致。分數為同批產業的"
            "相對百分位（0～100）：人氣＝今日資金比重、動能＝區間漲跌、量能＝量比；"
            "綜合熱度為三者平均，清單預設依綜合熱度排序。"
            "「大戶占比Δ」是集保 400 張以上持股占比的週變化（股數加權，標 * 表示只有不到一半成分股有資料）。"
        )
        self.flow_list_hint.setProperty("muted", True)
        self.flow_list_hint.setWordWrap(True)
        layout.addWidget(self.flow_list_hint)
        layout.addSpacing(8)

        self.flow_list = QtWidgets.QTreeWidget()
        self.flow_list.setColumnCount(12)
        self.flow_list.setHeaderLabels(
            [
                "熱度排名",
                "分類",
                "檔數",
                "今日成交金額(億)",
                "今日資金比重%",
                "加權漲跌%",
                "量比",
                "人氣分數",
                "動能分數",
                "量能分數",
                "綜合熱度",
                "大戶占比Δ(pp)",
            ]
        )
        self.flow_list.setRootIsDecorated(False)
        self.flow_list.setAlternatingRowColors(True)
        # 由 refresh_flow_list 先排好綜合熱度；避免 Windows Qt 在建立格式化
        # 數值項目時再次觸發原生排序，這在部分環境會造成程序中止。
        self.flow_list.setSortingEnabled(False)
        self.flow_list.setMinimumHeight(240)
        self.flow_list.itemClicked.connect(
            lambda item, _col: self._on_flow_list_item_clicked(
                item.data(0, QtCore.Qt.UserRole)
            )
        )
        layout.addWidget(self.flow_list)

    def refresh_flow_list(self, dashboard=None):
        if dashboard is None:
            dashboard = self.flow_service.analyze(self.snapshot, self.flow_period)
        flow = dashboard.industry_flow
        overlapping_groups = dashboard.classification_mode != CLASSIFICATION_INDUSTRY
        classification_label = CLASSIFICATION_LABELS[dashboard.classification_mode]
        share_name = "成交涵蓋率" if overlapping_groups else "今日資金比重"
        self.flow_list.headerItem().setText(1, classification_label)
        self.flow_list.headerItem().setText(4, f"{share_name}%")
        overlap_note = (
            "概念可重疊，各群組涵蓋率合計可能超過 100%。"
            if overlapping_groups
            else ""
        )
        self.flow_list_hint.setText(
            f"資料區間與上方「流向區間」一致。{overlap_note}"
            f"分數為同批{classification_label}的相對百分位（0～100）："
            f"人氣＝{share_name}、動能＝區間漲跌、量能＝量比；"
            "綜合熱度為三者平均，清單預設依綜合熱度排序。"
            "「大戶占比Δ」是集保 400 張以上持股占比的週變化（股數加權，標 * 表示只有不到一半成分股有資料）。"
        )
        # 進入畫面時直接把最能同時代表人氣／動能／量能的族群排在前面。
        flow = sorted(
            flow,
            key=lambda result: (
                result.composite_score is not None,
                result.composite_score if result.composite_score is not None else -1,
            ),
            reverse=True,
        )
        holder_delta, holder_dates = chips.group_big_holder_changes(
            app_paths.HISTORY_DB_PATH,
            self.flow_service.group_members(dashboard.classification_mode, dashboard.classification_scope),
            dashboard.period.actual_dates[0] if dashboard.period.actual_dates else dashboard.period.start_date,
            dashboard.period.end_date or dashboard.period.start_date,
        )
        self.flow_list.clear()
        ranked_count = 0
        for f in flow:
            if f.avg_change_pct is None:
                change_text = f"實際有 {f.actual_days}／需要 {f.required_days} 個交易日（價格不足）"
            else:
                change_text = f"{f.avg_change_pct:+.2f}%"
            volume_text = f"{f.volume_ratio:.2f}" if f.volume_ratio is not None else f"實際有 {f.actual_volume_days}／需要 {f.required_days} 個歷史交易日（量比不足）"
            score_texts = [
                f"{score:.0f}" if score is not None else "資料不足"
                for score in (
                    f.popularity_score,
                    f.momentum_score,
                    f.volume_score,
                    f.composite_score,
                )
            ]
            if f.composite_score is not None:
                ranked_count += 1
                rank_text = str(ranked_count)
            else:
                rank_text = "-"

            item = QtWidgets.QTreeWidgetItem(
                [
                    rank_text,
                    f.industry,
                    str(f.stock_count),
                    f"{f.total_trading_value / 1e8:,.1f}",
                    f"{f.capital_share_pct:.2f}%",
                    change_text,
                    volume_text,
                    *score_texts,
                    self._group_holder_text(holder_delta.get(f.industry)),
                ]
            )
            item.setData(0, QtCore.Qt.UserRole, f.industry)
            hd = holder_delta.get(f.industry)
            if hd is not None:
                item.setForeground(11, QtGui.QColor(gain_loss_color(hd["delta"])))
                item.setToolTip(11, (
                    f"400 張以上大戶持股（股數加權）{hd['base']:.2f}%（{holder_dates[0]}）→ "
                    f"{hd['latest']:.2f}%（{holder_dates[1]}）；"
                    f"{hd['covered']}／{hd['total']} 檔有前後兩週集保資料"))
            else:
                item.setToolTip(11, "沒有區間前後兩週的集保資料，請到「個股資金流入前 50 名」按「補集保大戶歷史…」")
            for col in (0, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11):
                item.setTextAlignment(col, QtCore.Qt.AlignCenter)
            if f.avg_change_pct is not None:
                color = gain_loss_color(f.avg_change_pct)
                item.setForeground(5, QtGui.QColor(color))
            else:
                item.setForeground(5, QtGui.QColor(COLOR_MUTED))
                item.setForeground(6, QtGui.QColor(COLOR_MUTED))
            if f.composite_score is not None:
                item.setForeground(10, QtGui.QColor(COLOR_ACCENT))
            else:
                for col in (7, 8, 9, 10):
                    item.setForeground(col, QtGui.QColor(COLOR_MUTED))
            self.flow_list.addTopLevelItem(item)
        # 由 refresh_flow_list 先排好綜合熱度；避免 Windows Qt 在建立格式化
        # 數值項目時再次觸發原生排序，這在部分環境會造成程序中止。
        for col in range(self.flow_list.columnCount()):
            self.flow_list.resizeColumnToContents(col)

    @staticmethod
    def _holder_trail_text(info, max_weeks=6):
        """每週大戶占比由舊到新（太長只顯示最近 max_weeks 週，完整的在 tooltip）。"""
        if not info or not info.get("trail"):
            return "—"
        values = [f"{p:.2f}" for _d, p in info["trail"]]
        prefix = "… → " if len(values) > max_weeks else ""
        return prefix + " → ".join(values[-max_weeks:])

    @staticmethod
    def _group_holder_text(info):
        if info is None:
            return "—"
        text = f"{info['delta']:+.2f}"
        # 成分股有資料的不到一半時加 *，提醒這個數字只代表部分成分股
        return text + ("*" if info["covered"] * 2 < info["total"] else "")

    # ---------- 個股資金流入前50名（以區間累積成交金額估算） ----------

    def _build_stock_capital_flow_section(self, layout):
        header = QtWidgets.QLabel("個股資金流入前 50 名")
        header.setProperty("header", True)
        header_row = QtWidgets.QHBoxLayout()
        header_row.addWidget(header)
        header_row.addStretch(1)
        tdcc_button = QtWidgets.QPushButton("補集保大戶歷史…")
        tdcc_button.setToolTip("從集保官網補約一年的大戶持股分布，可隨時暫停、之後繼續")
        tdcc_button.clicked.connect(self._open_tdcc_backfill)
        header_row.addWidget(tdcc_button)
        layout.addLayout(header_row)
        layout.addSpacing(4)

        self._stock_flow_hint_base = (
            "依區間累積成交金額排序（反映熱門程度，不代表買進）；「法人買賣超」是三大法人"
            "在同一區間的實際淨買賣金額（紅買超、綠賣超），可看出高成交是被買還是被賣；"
            "「大戶占比Δ」是集保 400 張以上持股占比相對區間前一週的增減（百分點，週資料，滑鼠移上去看日期）；「大戶占比走勢」列出每週占比。"
            "雙擊股票可查看完整個股資訊。"
        )
        hint = self.stock_capital_flow_hint = QtWidgets.QLabel(self._stock_flow_hint_base)
        hint.setProperty("muted", True)
        hint.setWordWrap(True)
        layout.addWidget(hint)
        layout.addSpacing(8)

        self.stock_capital_flow_list = QtWidgets.QTreeWidget()
        self.stock_capital_flow_list.setColumnCount(12)
        self.stock_capital_flow_list.setHeaderLabels(
            [
                "排名",
                "代號",
                "名稱",
                "產業",
                "區間成交金額(億)",
                "今日成交金額(億)",
                "區間漲跌%",
                "量比",
                "全市場比重%",
                "法人買賣超(億)",
                "大戶占比Δ(pp)",
                "大戶占比走勢%",
            ]
        )
        self.stock_capital_flow_list.setRootIsDecorated(False)
        self.stock_capital_flow_list.setAlternatingRowColors(True)
        self.stock_capital_flow_list.setSortingEnabled(False)
        self.stock_capital_flow_list.setMinimumHeight(240)
        self.stock_capital_flow_list.itemDoubleClicked.connect(
            self._on_stock_capital_flow_double_clicked
        )
        layout.addWidget(self.stock_capital_flow_list)

    def _open_tdcc_backfill(self):
        existing = getattr(self, "_tdcc_dialog", None)
        if existing is not None and existing.isVisible():
            existing.raise_()
            existing.activateWindow()
            return
        top = [stock.ticker for stock in self.flow_service.analyze(
            self.snapshot, self.flow_period).stock_capital_flow]
        everyone = sorted(t for t in get_industry_map(app_paths.HISTORY_DB_PATH)
                          if t.isdigit() and len(t) == 4)
        self._tdcc_dialog = TdccBackfillDialog(self, top, everyone)
        self._tdcc_dialog.show()

    def refresh_stock_capital_flow_list(self, dashboard=None):
        if dashboard is None:
            dashboard = self.flow_service.analyze(self.snapshot, self.flow_period)
        stocks = dashboard.stock_capital_flow
        # 區間法人歷史不完整時不顯示（不拿單日快照冒充區間），欄位留「—」。
        inst_net = ih.stock_net_for_dates(
            app_paths.HISTORY_DB_PATH,
            [stock.ticker for stock in stocks],
            dashboard.institutional_dates,
        )
        # 400 張以上大戶持股占比的週變化（集保週資料；沒有基準週就留「—」）
        holder_delta, holder_dates = chips.big_holder_changes(
            app_paths.HISTORY_DB_PATH, [stock.ticker for stock in stocks],
            dashboard.period.actual_dates[0] if dashboard.period.actual_dates else dashboard.period.start_date,
            dashboard.period.end_date or dashboard.period.start_date,
        )
        note = self._institutional_coverage_note(dashboard)
        self.stock_capital_flow_list.headerItem().setText(9, "法人買賣超(億)")
        self.stock_capital_flow_hint.setText(self._stock_flow_hint_base + (f"　{note}" if note else ""))

        self.stock_capital_flow_list.setSortingEnabled(False)
        self.stock_capital_flow_list.clear()
        for rank, stock in enumerate(stocks, start=1):
            change_text = (
                f"{stock.change_pct:+.2f}%" if stock.change_pct is not None else f"實際有 {stock.actual_days}／需要 {stock.required_days} 個交易日（價格不足）"
            )
            volume_ratio_text = (
                f"{stock.volume_ratio:.2f}" if stock.volume_ratio is not None else "-"
            )
            item = QtWidgets.QTreeWidgetItem(
                [
                    str(rank),
                    stock.ticker,
                    stock.name or "-",
                    stock.industry,
                    f"{stock.trading_value / 1e8:,.2f}",
                    f"{stock.today_trading_value / 1e8:,.2f}",
                    change_text,
                    volume_ratio_text,
                    f"{stock.capital_share_pct:.2f}%",
                    (
                        f"{inst_net.get(stock.ticker, 0) / 1e8:+,.2f}"
                        if inst_net is not None else "—"
                    ),
                    (
                        f"{holder_delta[stock.ticker]['delta']:+.2f}"
                        if stock.ticker in holder_delta else "—"
                    ),
                    self._holder_trail_text(holder_delta.get(stock.ticker)),
                ]
            )
            item.setData(0, QtCore.Qt.UserRole, stock.ticker)
            item.setData(0, QtCore.Qt.UserRole + 1, stock.market)
            if inst_net is None:
                item.setToolTip(9, "沒有此區間的歷史法人資料，請到「法人資金流去哪？」更新法人資料")
            else:
                item.setForeground(9, QtGui.QColor(gain_loss_color(inst_net.get(stock.ticker, 0))))
            hd = holder_delta.get(stock.ticker)
            if hd is not None:
                item.setForeground(10, QtGui.QColor(gain_loss_color(hd["delta"])))
                tip = (
                    f"400 張以上大戶持股 {hd['base']:.2f}%（{holder_dates[0]}）→ "
                    f"{hd['latest']:.2f}%（{holder_dates[1]}）\n"
                    + "\n".join(f"{d}　{p:.2f}%" for d, p in hd["trail"])
                )
                item.setToolTip(10, tip)
                item.setToolTip(11, tip)
            else:
                item.setToolTip(10, "沒有區間前後兩週的集保資料，可按右上「補集保大戶歷史…」補資料")
            for col in (0, 1, 3, 4, 5, 6, 7, 8, 9, 10, 11):
                item.setTextAlignment(col, QtCore.Qt.AlignCenter)
            if stock.change_pct is not None:
                color = gain_loss_color(stock.change_pct)
                item.setForeground(6, QtGui.QColor(color))
            self.stock_capital_flow_list.addTopLevelItem(item)

        for col in range(self.stock_capital_flow_list.columnCount()):
            self.stock_capital_flow_list.resizeColumnToContents(col)

    def _on_stock_capital_flow_double_clicked(self, item, _column):
        ticker = item.data(0, QtCore.Qt.UserRole)
        if not ticker:
            return
        name = item.text(2)
        market = item.data(0, QtCore.Qt.UserRole + 1)
        token = self.settings.get("finmind_token", "")
        StockDetailDialog(self, ticker, name, token, market=market).exec()

    # ---------- 每日選股（條件定義在 tradingnote_screener.py，要改條件改那個檔案） ----------

    def _build_screener_section(self, layout):
        header = QtWidgets.QLabel("每日選股")
        header.setProperty("header", True)
        layout.addWidget(header)

        rules = "；".join(f"{i}. {rule.description}" for i, rule in enumerate(screener.RULES, start=1))
        intro = QtWidgets.QLabel(
            f"條件（全部都要通過）：{rules}。每天資料更新後自動篩一次；要調整條件請改程式 "
            "tradingnote_screener.py（參數與 RULES 清單），說明見 docs/SCREENER.md。"
        )
        intro.setProperty("muted", True)
        intro.setWordWrap(True)
        layout.addWidget(intro)

        controls = QtWidgets.QHBoxLayout()
        controls.addWidget(QtWidgets.QLabel("篩選日期："))
        self.screener_date_combo = QtWidgets.QComboBox()
        self.screener_date_combo.currentIndexChanged.connect(self._on_screener_date_changed)
        controls.addWidget(self.screener_date_combo)
        self.screener_rerun_button = QtWidgets.QPushButton("重新篩選最新一天")
        self.screener_rerun_button.clicked.connect(lambda: self._run_screener())
        controls.addWidget(self.screener_rerun_button)
        controls.addStretch(1)
        layout.addLayout(controls)

        self.screener_status = QtWidgets.QLabel("尚未篩選")
        self.screener_status.setWordWrap(True)
        layout.addWidget(self.screener_status)
        layout.addSpacing(6)

        self.screener_list = QtWidgets.QTreeWidget()
        headers = ["代號", "名稱", "產業", "收盤", "漲跌%", "大戶占比Δ(pp)", "大戶占比走勢%",
                   "融資連減(天)", "融資變化%", "量比", "MFI"]
        self.screener_list.setColumnCount(len(headers))
        self.screener_list.setHeaderLabels(headers)
        self.screener_list.setRootIsDecorated(False)
        self.screener_list.setAlternatingRowColors(True)
        self.screener_list.setMinimumHeight(240)
        self.screener_list.itemDoubleClicked.connect(self._on_screener_double_clicked)
        layout.addWidget(self.screener_list)
        self._screener_task = None
        self._screener_loading = False

    def _refresh_screener_if_stale(self):
        """最新交易日沒有結果或啟用的規則不同時就在背景重篩；否則只載入已存結果。
        日期掃描（screen_dates 要掃全表）與讀取結果都在背景執行緒，GUI 只負責填畫面。"""
        self._start_screener_task(force=False)

    def _fill_screener_dates(self, stored, run=None):
        """run＝背景已讀好、對應目前選取日期的結果；沒給才同步讀（僅供沒有預讀的呼叫端）。"""
        self._screener_loading = True
        current = self.screener_date_combo.currentData()
        self.screener_date_combo.clear()
        for date in stored:
            self.screener_date_combo.addItem(date, date)
        index = self.screener_date_combo.findData(current)
        self.screener_date_combo.setCurrentIndex(max(index, 0))
        self._screener_loading = False
        if stored:
            if run is None:
                run = screener.load_run(
                    app_paths.HISTORY_DB_PATH, self.screener_date_combo.currentData())
            self._show_screener_result(run)
        else:
            self.screener_status.setText("還沒有可篩選的日子（需要完整報價資料）")

    def _on_screener_date_changed(self, _index):
        date = self.screener_date_combo.currentData()
        if date and not self._screener_loading:
            self._show_screener_result(screener.load_run(app_paths.HISTORY_DB_PATH, date))

    def _run_screener(self):
        self._start_screener_task(force=True)

    def _start_screener_task(self, force):
        if self._screener_task is not None:
            return
        db_path = app_paths.HISTORY_DB_PATH
        current = self.screener_date_combo.currentData()
        if force:
            self.screener_rerun_button.setEnabled(False)
            self.screener_status.setText("篩選中…")

        def work(_cancel, _emit):
            rescreen = force
            if not rescreen:
                dates = screener.screen_dates(db_path)
                rescreen = bool(dates) and not screener.has_current_rules(
                    screener.load_run(db_path, dates[-1]))
            if rescreen:
                screener.run_screen(db_path)
            stored = screener.run_dates(db_path)
            selected = current if current in stored else (stored[0] if stored else None)
            run = screener.load_run(db_path, selected) if selected else None
            return stored, run, rescreen

        def done(result):
            stored, run, rescreened = result
            self._screener_task = None
            self.screener_rerun_button.setEnabled(True)
            self._fill_screener_dates(stored, run)

        def failed(message):
            self._screener_task = None
            self.screener_rerun_button.setEnabled(True)
            self.screener_status.setText(f"篩選失敗：{message}")

        if not force and not self.screener_status.text():
            self.screener_status.setText("載入中…")
        self._screener_task = run_background_task(self, work, done, failed)

    def _show_screener_result(self, result):
        self.screener_list.clear()
        if result is None:
            self.screener_status.setText("沒有這一天的篩選結果")
            return
        counts = result["rule_counts"]
        parts = "、".join(
            f"{rule.label} {counts[rule.key]} 檔" if rule.key in counts else f"{rule.label} 未執行"
            for rule in screener.RULES)
        version_note = "" if screener.has_current_rules(result) else "（歷史篩選條件）"
        base, latest = result["holder_dates"]
        holder = f"集保比較 {base} → {latest}" if base else "集保資料不足（請先「補集保大戶歷史…」補最近 3 週）"
        self.screener_status.setText(
            f"{result['date']}{version_note}　母體 {result['universe']} 檔，全部通過 {result['matched']} 檔。"
            f"各條件單獨通過：{parts}。{holder}。")
        for row in result["rows"]:
            def fmt(value, pattern):
                return pattern.format(value) if value is not None else "—"
            item = QtWidgets.QTreeWidgetItem([
                row["ticker"], row["name"] or "-", row["industry"] or "-",
                fmt(row["close"], "{:.2f}"), fmt(row["change_pct"], "{:+.2f}%"),
                fmt(row["big_delta"], "{:+.2f}"), self._screener_trail_text(row),
                fmt(row["margin_down_days"], "{}"), fmt(row["margin_change_pct"], "{:+.2f}%"),
                fmt(row["volume_ratio"], "{:.2f}"), fmt(row["mfi"], "{:.1f}"),
            ])
            item.setData(0, QtCore.Qt.UserRole, row["ticker"])
            item.setData(0, QtCore.Qt.UserRole + 1, row.get("market"))
            for col in range(3, 11):
                item.setTextAlignment(col, QtCore.Qt.AlignCenter)
            if row["change_pct"] is not None:
                item.setForeground(4, QtGui.QColor(gain_loss_color(row["change_pct"])))
            if row["big_delta"] is not None:
                item.setForeground(5, QtGui.QColor(gain_loss_color(row["big_delta"])))
            trail = row.get("big_trail")
            if trail:
                tip = "\n".join(f"{d}　{pct:.2f}%" for d, pct in trail)
                item.setToolTip(5, "400 張以上大戶持股占比（每週）：\n" + tip)
                item.setToolTip(6, tip)
            if row["margin_change_pct"] is not None:
                # 融資減少＝籌碼安定；配色沿用台股慣例的「減少用綠」
                item.setForeground(8, QtGui.QColor(gain_loss_color(row["margin_change_pct"])))
            self.screener_list.addTopLevelItem(item)
        for col in range(self.screener_list.columnCount()):
            self.screener_list.resizeColumnToContents(col)

    @staticmethod
    def _screener_trail_text(row):
        """每週大戶占比由舊到新，例如「67.80 → 68.87 → 68.45」，看得出是持續增加還是先升後降。"""
        trail = row.get("big_trail")
        if trail:
            return " → ".join(f"{pct:.2f}" for _d, pct in trail)
        return f"{row['big_latest']:.2f}" if row.get("big_latest") is not None else "—"

    def _on_screener_double_clicked(self, item, _column):
        ticker = item.data(0, QtCore.Qt.UserRole)
        if ticker:
            StockDetailDialog(self, ticker, item.text(1), self.settings.get("finmind_token", ""),
                              market=item.data(0, QtCore.Qt.UserRole + 1)).exec()

    # ---------- 量價法人（量增＋站上 10 日線＋三大法人之一連日買超） ----------

    def _build_momentum_section(self, layout):
        header = QtWidgets.QLabel("量價法人")
        header.setProperty("header", True)
        layout.addWidget(header)
        intro = QtWidgets.QLabel(
            "三個條件都要通過：今日成交量大於前 5 日均量；收盤高於近 10 日收盤均價；"
            "外資、投信、自營至少一家淨買超連續至少 2 個交易日。"
            "沒有法人資料的交易日當成 0，連續天數會中斷。"
            "門檻在 tradingnote_momentum_screen.py。"
        )
        intro.setProperty("muted", True)
        intro.setWordWrap(True)
        layout.addWidget(intro)

        controls = QtWidgets.QHBoxLayout()
        controls.addWidget(QtWidgets.QLabel("篩選日期："))
        self.momentum_date_combo = QtWidgets.QComboBox()
        self.momentum_date_combo.currentIndexChanged.connect(self._on_momentum_date_changed)
        controls.addWidget(self.momentum_date_combo)
        self.momentum_rerun_button = QtWidgets.QPushButton("重新篩選最新一天")
        self.momentum_rerun_button.clicked.connect(lambda: self._run_momentum())
        controls.addWidget(self.momentum_rerun_button)
        self.momentum_strong_box = QtWidgets.QCheckBox(
            f"只看較明顯（量比 ≥ {momentum.STRONG_VOLUME_RATIO:g}、"
            f"高於 10 日線 ≥ {momentum.STRONG_MA_DIST_PCT:g}%、"
            f"連買 ≥ {momentum.STRONG_STREAK} 日）"
        )
        self._momentum_result = None
        self.momentum_strong_box.toggled.connect(lambda _checked: self._show_momentum_result(self._momentum_result))
        controls.addWidget(self.momentum_strong_box)
        controls.addStretch(1)
        layout.addLayout(controls)

        self.momentum_status = QtWidgets.QLabel("尚未篩選")
        self.momentum_status.setWordWrap(True)
        layout.addWidget(self.momentum_status)
        layout.addSpacing(6)

        self.momentum_list = QtWidgets.QTreeWidget()
        headers = ["代號", "名稱", "產業", "收盤", "漲跌%", "量比", "距10日線%", "連買", "當日買超(張)"]
        self.momentum_list.setColumnCount(len(headers))
        self.momentum_list.setHeaderLabels(headers)
        self.momentum_list.setRootIsDecorated(False)
        self.momentum_list.setAlternatingRowColors(True)
        self.momentum_list.setMinimumHeight(240)
        self.momentum_list.itemDoubleClicked.connect(self._on_screener_double_clicked)
        layout.addWidget(self.momentum_list)
        self._momentum_task = None
        self._momentum_loading = False
        self._momentum_result = None

    def _refresh_momentum_if_stale(self):
        self._start_momentum_task(force=False)

    def _fill_momentum_dates(self, stored, run=None):
        self._momentum_loading = True
        current = self.momentum_date_combo.currentData()
        self.momentum_date_combo.clear()
        for day in stored:
            self.momentum_date_combo.addItem(day, day)
        index = self.momentum_date_combo.findData(current)
        self.momentum_date_combo.setCurrentIndex(max(index, 0))
        self._momentum_loading = False
        if stored:
            if run is None:
                run = momentum.load_run(
                    app_paths.HISTORY_DB_PATH, self.momentum_date_combo.currentData())
            self._show_momentum_result(run)
        else:
            self._momentum_result = None
            self.momentum_list.clear()
            self.momentum_status.setText("還沒有可篩選的日子（需要完整報價與三大法人資料）")

    def _on_momentum_date_changed(self, _index):
        day = self.momentum_date_combo.currentData()
        if day and not self._momentum_loading:
            self._show_momentum_result(momentum.load_run(app_paths.HISTORY_DB_PATH, day))

    def _run_momentum(self):
        self._start_momentum_task(force=True)

    def _start_momentum_task(self, force):
        if self._momentum_task is not None:
            return
        db_path = app_paths.HISTORY_DB_PATH
        current = self.momentum_date_combo.currentData()
        if force:
            self.momentum_rerun_button.setEnabled(False)
            self.momentum_status.setText("篩選中…")

        def work(_cancel, _emit):
            rescreen = force
            if not rescreen:
                dates = screener.screen_dates(db_path)
                stored = momentum.run_dates(db_path)
                rescreen = bool(dates) and (not stored or stored[0] < dates[-1])
            if rescreen:
                momentum.run_screen(db_path)
            stored = momentum.run_dates(db_path)
            selected = current if current in stored else (stored[0] if stored else None)
            run = momentum.load_run(db_path, selected) if selected else None
            return stored, run

        def done(result):
            stored, run = result
            self._momentum_task = None
            self.momentum_rerun_button.setEnabled(True)
            self._fill_momentum_dates(stored, run)

        def failed(message):
            self._momentum_task = None
            self.momentum_rerun_button.setEnabled(True)
            self.momentum_status.setText(f"篩選失敗：{message}")

        if not force and not self.momentum_status.text():
            self.momentum_status.setText("載入中…")
        self._momentum_task = run_background_task(self, work, done, failed)

    def _show_momentum_result(self, result):
        self._momentum_result = result
        self.momentum_list.clear()
        if result is None:
            self.momentum_status.setText("沒有這一天的篩選結果")
            return
        counts = result["rule_counts"]
        rows = result["rows"]
        if self.momentum_strong_box.isChecked():
            rows = [row for row in rows if momentum.is_strong(row)]
        shown = f"顯示較明顯 {len(rows)} 檔。" if self.momentum_strong_box.isChecked() else ""
        self.momentum_status.setText(
            f"{result['date']}　母體 {result['universe']} 檔，三條件都過 {result['matched']} 檔。"
            f"單獨通過：量增 {counts.get('volume', 0)}、"
            f"站上 10 日線 {counts.get('ma10', 0)}、"
            f"法人連買 {counts.get('streak', 0)}。{shown}"
        )
        for row in rows:
            def fmt(value, pattern):
                return pattern.format(value) if value is not None else "—"
            item = QtWidgets.QTreeWidgetItem([
                row["ticker"], row["name"] or "-", row["industry"] or "-",
                fmt(row["close"], "{:.2f}"), fmt(row["change_pct"], "{:+.2f}%"),
                fmt(row["volume_ratio"], "{:.2f}"), fmt(row["ma_dist_pct"], "{:+.1f}%"),
                momentum.streak_text(row), momentum.shares_text(row),
            ])
            item.setData(0, QtCore.Qt.UserRole, row["ticker"])
            item.setData(0, QtCore.Qt.UserRole + 1, row.get("market"))
            for col in range(3, 7):
                item.setTextAlignment(col, QtCore.Qt.AlignCenter)
            if row["change_pct"] is not None:
                item.setForeground(4, QtGui.QColor(gain_loss_color(row["change_pct"])))
            if row["ma_dist_pct"] is not None:
                item.setForeground(6, QtGui.QColor(gain_loss_color(row["ma_dist_pct"])))
            self.momentum_list.addTopLevelItem(item)
        for col in range(self.momentum_list.columnCount()):
            self.momentum_list.resizeColumnToContents(col)

    # ---------- 個股量比異常清單（今日量 ÷ 近N日均量，逐檔股票各自比較自己的
    # 歷史均量，抓「個股」層級的爆量，不像資金動向清單是整個產業加總後的量比，
    # 單一檔股票爆量會被同產業其他股票稀釋掉） ----------

    def _build_volume_outliers_section(self, layout):
        header = QtWidgets.QLabel("個股量比異常清單")
        header.setProperty("header", True)
        layout.addWidget(header)
        layout.addSpacing(4)

        controls = QtWidgets.QHBoxLayout()
        controls.addWidget(QtWidgets.QLabel("級距："))
        self.outlier_tier_combo = QtWidgets.QComboBox()
        self.outlier_tier_combo.addItem("全部", None)
        for tier in VOLUME_RATIO_TIERS:
            self.outlier_tier_combo.addItem(tier, tier)
        self.outlier_tier_combo.currentIndexChanged.connect(self._on_outlier_tier_filter_changed)
        controls.addWidget(self.outlier_tier_combo)
        controls.addStretch(1)
        layout.addLayout(controls)

        hint = QtWidgets.QLabel(
            "均量天數與上方「流向區間」一致；今日成交量 ÷ 近N日均量 ≥ 1.5 倍的個股，"
            "依比值分成 1.5～2倍／2～3倍／3倍以上；"
            "雙擊股票查詢本益比／殖利率／三大法人買賣超（同「個股」分頁，走 FinMind）。"
        )
        hint.setProperty("muted", True)
        hint.setWordWrap(True)
        layout.addWidget(hint)
        layout.addSpacing(8)

        self.outlier_tier_filter = None
        self.volume_outliers_list = QtWidgets.QTreeWidget()
        self.volume_outliers_list.setColumnCount(8)
        self.volume_outliers_list.setHeaderLabels(
            ["級距", "代號", "名稱", "族群", "現價", "漲跌%", "量比", "今日量(張)"]
        )
        self.volume_outliers_list.setRootIsDecorated(False)
        self.volume_outliers_list.setAlternatingRowColors(True)
        self.volume_outliers_list.setSortingEnabled(True)
        self.volume_outliers_list.setMinimumHeight(240)
        self.volume_outliers_list.itemDoubleClicked.connect(
            self._on_volume_outlier_double_clicked
        )
        layout.addWidget(self.volume_outliers_list)

    def _on_outlier_tier_filter_changed(self, _index):
        self.outlier_tier_filter = self.outlier_tier_combo.currentData()
        self.refresh_volume_outliers_list()

    def refresh_volume_outliers_list(self, dashboard=None):
        if dashboard is None:
            dashboard = self.flow_service.analyze(self.snapshot, self.flow_period)
        outliers = dashboard.volume_outliers
        if self.outlier_tier_filter:
            outliers = [o for o in outliers if o.tier == self.outlier_tier_filter]

        tier_colors = {
            "3倍以上": COLOR_LOSS,
            "2～3倍": COLOR_ACCENT,
            "1.5～2倍": COLOR_MUTED,
        }

        self.volume_outliers_list.setSortingEnabled(False)
        self.volume_outliers_list.clear()
        for o in outliers:
            change_text = f"{o.change_pct:+.2f}%" if o.change_pct is not None else "-"
            item = QtWidgets.QTreeWidgetItem(
                [
                    o.tier,
                    o.ticker,
                    o.name,
                    o.industry,
                    f"{o.close:.2f}" if o.close is not None else "-",
                    change_text,
                    f"{o.volume_ratio:.2f}",
                    f"{o.today_volume / 1000:,.0f}",
                ]
            )
            item.setData(0, QtCore.Qt.UserRole, o.ticker)
            item.setData(0, QtCore.Qt.UserRole + 1, o.market)
            for col in (1, 2, 3, 4, 5, 6, 7):
                item.setTextAlignment(col, QtCore.Qt.AlignCenter)
            item.setForeground(0, QtGui.QColor(tier_colors[o.tier]))
            if o.change_pct is not None:
                color = gain_loss_color(o.change_pct)
                item.setForeground(5, QtGui.QColor(color))
            self.volume_outliers_list.addTopLevelItem(item)
        self.volume_outliers_list.setSortingEnabled(True)
        self.volume_outliers_list.sortByColumn(6, QtCore.Qt.DescendingOrder)
        for col in range(self.volume_outliers_list.columnCount()):
            self.volume_outliers_list.resizeColumnToContents(col)

    def _on_volume_outlier_double_clicked(self, item, _column):
        ticker = item.data(0, QtCore.Qt.UserRole)
        if not ticker:
            return
        name = item.text(2)
        market = item.data(0, QtCore.Qt.UserRole + 1)
        token = self.settings.get("finmind_token", "")
        StockDetailDialog(self, ticker, name, token, market=market).exec()
