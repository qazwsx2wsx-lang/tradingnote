"""「生技醫療」頁：只列生技醫療業與相關價值鏈，雙擊沿用個股詳細視窗。"""

from PySide6 import QtCore, QtWidgets

from tradingnote_biotech import biotech_groups
from tradingnote_history import _change_pct

from ui.dialogs.stock_detail import StockDetailDialog


class BiotechPage(QtWidgets.QWidget):
    def __init__(self, concepts, token_getter, parent=None):
        super().__init__(parent)
        self._token_getter = token_getter
        self._groups, self._universe = biotech_groups(concepts)
        self._directory = {}
        self._snapshot = {}

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)

        toolbar = QtWidgets.QHBoxLayout()
        toolbar.addWidget(QtWidgets.QLabel("搜尋"))
        self.search_edit = QtWidgets.QLineEdit()
        self.search_edit.setPlaceholderText("搜尋股票代號或名稱")
        self.search_edit.setMinimumWidth(160)
        self.search_edit.setMaximumWidth(320)
        self._filter_timer = QtCore.QTimer(self)
        self._filter_timer.setSingleShot(True)
        self._filter_timer.timeout.connect(lambda: self._apply_filter(self.search_edit.text()))
        self.search_edit.textChanged.connect(lambda _text: self._filter_timer.start(150))
        toolbar.addWidget(self.search_edit)
        self.summary = QtWidgets.QLabel(self._summary_text())
        self.summary.setProperty("muted", True)
        toolbar.addWidget(self.summary)
        toolbar.addStretch(1)
        layout.addLayout(toolbar)

        hint = QtWidgets.QLabel(
            "官方產業「生技醫療業」，加上價值鏈「製藥／醫療器材／食品生技／再生醫療」。"
            "同一檔可出現在多個分類。雙擊打開完整分析。"
        )
        hint.setProperty("muted", True)
        hint.setWordWrap(True)
        layout.addWidget(hint)

        self.tree = QtWidgets.QTreeWidget()
        self.tree.setColumnCount(5)
        self.tree.setHeaderLabels(["名稱", "代號", "官方產業", "現價", "漲跌%"])
        self.tree.setColumnWidth(0, 160)
        self.tree.setColumnWidth(1, 80)
        self.tree.setColumnWidth(2, 120)
        self.tree.setColumnWidth(3, 90)
        self.tree.itemDoubleClicked.connect(self._on_double_clicked)
        layout.addWidget(self.tree, 1)
        self._rebuild()

    def set_market(self, directory, snapshot):
        """換上產業名冊與當日行情後重畫。展開狀態與搜尋文字保留。"""
        self._directory = directory or {}
        self._snapshot = snapshot or {}
        self._rebuild()

    def _summary_text(self):
        if not self._universe:
            return "沒有生技醫療類股"
        return f"共 {len(self._universe)} 檔（已去重）"

    def _rebuild(self):
        expanded = {
            self.tree.topLevelItem(i).text(0).split("（")[0]
            for i in range(self.tree.topLevelItemCount())
            if self.tree.topLevelItem(i).isExpanded()
        }
        first_fill = self.tree.topLevelItemCount() == 0

        self.tree.setUpdatesEnabled(False)
        try:
            self.tree.clear()
            for label, tickers in self._groups.items():
                group = QtWidgets.QTreeWidgetItem([f"{label}（{len(tickers)}）"])
                self.tree.addTopLevelItem(group)
                group.setExpanded(label in expanded or first_fill)
                for ticker in sorted(tickers):
                    group.addChild(self._stock_item(ticker))
        finally:
            self.tree.setUpdatesEnabled(True)
        self.summary.setText(self._summary_text())
        self._apply_filter(self.search_edit.text())

    def _stock_item(self, ticker):
        info = self._directory.get(ticker) or {}
        price = self._snapshot.get(ticker) if hasattr(self._snapshot, "get") else None
        name = (getattr(price, "name", None) if price is not None else None) or info.get("name") or ticker
        industry = info.get("industry") or "—"
        if price is not None and getattr(price, "close", None) is not None:
            close_text = f"{price.close:.2f}"
            change_pct = _change_pct(price)
            change_text = f"{change_pct:+.2f}%" if change_pct is not None else "-"
        else:
            close_text = "-"
            change_text = "-"
        item = QtWidgets.QTreeWidgetItem([name, ticker, industry, close_text, change_text])
        item.setData(0, QtCore.Qt.UserRole, ticker)
        item.setData(0, QtCore.Qt.UserRole + 1, info.get("market"))
        item.setData(0, QtCore.Qt.UserRole + 2, industry)
        return item

    def _apply_filter(self, text):
        keyword = text.strip().lower()
        self.tree.setUpdatesEnabled(False)
        try:
            for i in range(self.tree.topLevelItemCount()):
                group = self.tree.topLevelItem(i)
                visible = 0
                for j in range(group.childCount()):
                    child = group.child(j)
                    matched = (
                        not keyword
                        or keyword in child.text(0).lower()
                        or keyword in child.text(1).lower()
                    )
                    child.setHidden(not matched)
                    if matched:
                        visible += 1
                group.setHidden(visible == 0)
                if keyword:
                    group.setExpanded(visible > 0)
        finally:
            self.tree.setUpdatesEnabled(True)

    def _on_double_clicked(self, item, _column):
        ticker = item.data(0, QtCore.Qt.UserRole)
        if not ticker:
            return
        StockDetailDialog(
            self,
            ticker,
            item.text(0),
            self._token_getter(),
            market=item.data(0, QtCore.Qt.UserRole + 1),
        ).exec()
