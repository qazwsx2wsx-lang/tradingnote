"""「興櫃」頁：只查這一板的漲跌，不走個股查詢，也不打 FinMind。"""

from PySide6 import QtCore, QtGui, QtWidgets

from tradingnote_esb import SORT_BY_CHANGE, fetch_esb_board, search_esb, sort_esb

from ui.format import gain_loss_color
from ui.theme import COLOR_MUTED
from ui.widgets import accent_button
from ui.workers import run_task_in_thread


class EsbPage(QtWidgets.QWidget):
    def __init__(self, parent=None, *, autoload=True):
        super().__init__(parent)
        self._board = ()
        self._by_ticker = {}
        self._busy = False
        self._sort_mode = SORT_BY_CHANGE
        self._sort_descending = True

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)

        toolbar = QtWidgets.QHBoxLayout()
        toolbar.addWidget(QtWidgets.QLabel("搜尋"))
        self.search_edit = QtWidgets.QLineEdit()
        self.search_edit.setPlaceholderText("搜尋興櫃代號或名稱")
        self.search_edit.setMinimumWidth(160)
        self.search_edit.setMaximumWidth(320)
        self._filter_timer = QtCore.QTimer(self)
        self._filter_timer.setSingleShot(True)
        self._filter_timer.timeout.connect(lambda: self._render(self.search_edit.text()))
        self.search_edit.textChanged.connect(lambda _text: self._filter_timer.start(150))
        toolbar.addWidget(self.search_edit)
        self.summary = QtWidgets.QLabel("尚未載入")
        self.summary.setProperty("muted", True)
        toolbar.addWidget(self.summary)
        toolbar.addStretch(1)
        self.refresh_button = accent_button("重新整理", self.refresh)
        toolbar.addWidget(self.refresh_button)
        layout.addLayout(toolbar)

        hint = QtWidgets.QLabel(
            "漲跌＝最後成交價（沒有成交則用均價）減前一日均價。"
            "估算市值＝（實收資本額 ÷ 面額 − 特別股股數）× 現價；無面額不估。"
            "不進個股查詢，也沒有上市櫃的籌碼與歷史線圖。"
        )
        hint.setProperty("muted", True)
        hint.setWordWrap(True)
        layout.addWidget(hint)

        self._columns = (
            ("name", "名稱"),
            ("ticker", "代號"),
            ("price", "現價"),
            ("change", "漲跌"),
            ("change_pct", "漲跌%"),
            ("market_cap", "估算市值"),
            ("volume", "成交量(股)"),
        )
        self.tree = QtWidgets.QTreeWidget()
        self.tree.setColumnCount(len(self._columns))
        self.tree.setHeaderLabels([title for _mode, title in self._columns])
        self.tree.setSortingEnabled(False)
        self.tree.setColumnWidth(0, 140)
        self.tree.setColumnWidth(1, 72)
        self.tree.setColumnWidth(2, 80)
        self.tree.setColumnWidth(3, 80)
        self.tree.setColumnWidth(4, 80)
        header = self.tree.header()
        header.setSectionsClickable(True)
        header.setSortIndicatorShown(True)
        header.sectionClicked.connect(self._sort_by_column)
        self.tree.currentItemChanged.connect(self._on_selected)
        layout.addWidget(self.tree, 1)

        self.detail = QtWidgets.QLabel("選一檔查看最高、最低、均價與前一日均價。")
        self.detail.setWordWrap(True)
        self.detail.setProperty("muted", True)
        layout.addWidget(self.detail)

        if autoload:
            QtCore.QTimer.singleShot(0, self.refresh)

    def set_board(self, board):
        self._board = tuple(board)
        self._by_ticker = {quote.ticker: quote for quote in self._board}
        self._render(self.search_edit.text())

    def refresh(self):
        if self._busy:
            return
        self._busy = True
        self.refresh_button.setEnabled(False)
        self.summary.setText("載入中")
        self._task = run_task_in_thread(self, fetch_esb_board, self._on_loaded, self._on_error)

    def _on_loaded(self, board):
        self._busy = False
        self.refresh_button.setEnabled(True)
        self.set_board(board)

    def _on_error(self, message):
        self._busy = False
        self.refresh_button.setEnabled(True)
        self.summary.setText("興櫃行情載入失敗")
        self.detail.setText(message or "興櫃行情載入失敗")

    def _sort_by_column(self, index):
        mode = self._columns[index][0]
        if mode == self._sort_mode:
            self._sort_descending = not self._sort_descending
        else:
            self._sort_mode = mode
            self._sort_descending = mode not in ("name", "ticker")
        self._render(self.search_edit.text())

    def _render(self, keyword):
        shown = sort_esb(
            search_esb(self._board, keyword),
            self._sort_mode,
            descending=self._sort_descending,
        )
        title = dict(self._columns)[self._sort_mode]
        direction = "由大到小" if self._sort_descending else "由小到大"
        self.summary.setText(f"興櫃 {len(shown)} / {len(self._board)} 檔，依{title}{direction}")
        indicator = self._columns.index((self._sort_mode, title))
        order = QtCore.Qt.DescendingOrder if self._sort_descending else QtCore.Qt.AscendingOrder
        self.tree.header().setSortIndicator(indicator, order)
        self.tree.setUpdatesEnabled(False)
        try:
            self.tree.clear()
            for quote in shown:
                item = QtWidgets.QTreeWidgetItem([
                    quote.name,
                    quote.ticker,
                    _num(quote.price),
                    _signed(quote.change),
                    _pct(quote.change_pct),
                    _market_cap(quote.market_cap),
                    _volume(quote.volume),
                ])
                item.setData(0, QtCore.Qt.UserRole, quote.ticker)
                if quote.change_pct is not None and quote.change_pct != 0:
                    color = QtGui.QColor(gain_loss_color(quote.change_pct))
                    item.setForeground(3, color)
                    item.setForeground(4, color)
                elif quote.change_pct is None:
                    muted = QtGui.QColor(COLOR_MUTED)
                    item.setForeground(3, muted)
                    item.setForeground(4, muted)
                self.tree.addTopLevelItem(item)
        finally:
            self.tree.setUpdatesEnabled(True)
        self.detail.setText("選一檔查看最高、最低、均價與前一日均價。")

    def _on_selected(self, item, _previous=None):
        ticker = item.data(0, QtCore.Qt.UserRole) if item is not None else None
        quote = self._by_ticker.get(ticker) if ticker else None
        if quote is None:
            self.detail.setText("選一檔查看最高、最低、均價與前一日均價。")
            return
        self.detail.setText(
            f"{quote.name}　{quote.ticker}　{quote.date or '—'}\n"
            f"現價 {_num(quote.price)}　漲跌 {_signed(quote.change)}（{_pct(quote.change_pct)}）\n"
            f"最高 {_num(quote.high)}　最低 {_num(quote.low)}　均價 {_num(quote.average)}　"
            f"前一日均價 {_num(quote.previous_average)}\n"
            f"估算市值 {_market_cap(quote.market_cap)}"
        )


def _num(value):
    return "—" if value is None else f"{value:.2f}"


def _signed(value):
    return "—" if value is None else f"{value:+.2f}"


def _pct(value):
    return "—" if value is None else f"{value:+.2f}%"


def _volume(value):
    return "—" if value is None else f"{value:,}"


def _market_cap(value):
    if value is None:
        return "—"
    if abs(value) >= 1e8:
        return f"{value / 1e8:.2f} 億"
    if abs(value) >= 1e4:
        return f"{value / 1e4:.0f} 萬"
    return f"{value:.0f}"
