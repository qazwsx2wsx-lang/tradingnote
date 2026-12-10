"""Date-aware stock charts and comparison of already loaded series."""
import math

import pyqtgraph as pg
from PySide6 import QtCore, QtWidgets

from ui.charts.base import (  # noqa: F401（re-export 給既有 import）
    ChartWidget,
    apply_chart_theme,
    series_color,
    set_axis_label,
    set_date_ticks,
    set_title,
)
from ui.theme import CHART_LINE_WIDTH, COLOR_MUTED


class StockChart(ChartWidget):
    cleared = QtCore.Signal()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.dates = []
        self.marker = None
        self.readout = None
        self.inspect_series = None
        # PlotWidget installs forwarding methods on the instance during init.
        self.clear = self._clear_chart
        self.scene().sigMouseClicked.connect(self._clicked)

    def _clear_chart(self):
        self.plotItem.clear()
        self.dates = []
        self.marker = None
        self.inspect_series = None
        self.getAxis("bottom").setTicks([])
        if self.readout is not None:
            self.readout.setText("點擊圖表查看日期與數值")
        self.cleared.emit()

    def series(self):
        unit = self.getAxis("left").labelText
        result = []
        for curve in self.listDataItems():
            if not curve.name():
                continue
            xs, ys = curve.getData()
            if xs is None:
                continue
            values = {self.dates[int(x)]: float(y) for x, y in zip(xs, ys)
                      if 0 <= int(x) < len(self.dates)}
            result.append((curve.name(), unit, values))
        return result

    def select_index(self, index):
        if not self.dates:
            return
        index = max(0, min(len(self.dates) - 1, index))
        day = self.dates[index]
        parts = [day]
        for name, unit, values in self.inspect_series or self.series():
            value = values.get(day)
            text = f"{value:,.2f}" if value is not None and math.isfinite(value) else "無資料"
            parts.append(f"{name}：{text}（{unit}）")
        if self.marker is None:
            self.marker = pg.InfiniteLine(angle=90, pen=pg.mkPen(COLOR_MUTED, style=QtCore.Qt.DashLine))
            self.addItem(self.marker, ignoreBounds=True)
        self.marker.setPos(index)
        if self.readout is not None:
            self.readout.setText("　｜　".join(parts))

    def _clicked(self, event):
        vb = self.getViewBox()
        if event.button() == QtCore.Qt.LeftButton and vb.sceneBoundingRect().contains(event.scenePos()):
            self.select_index(round(vb.mapSceneToView(event.scenePos()).x()))


def chart_page(chart):
    page = QtWidgets.QWidget()
    layout = QtWidgets.QVBoxLayout(page)
    label = QtWidgets.QLabel("點擊圖表查看日期與數值")
    label.setWordWrap(True)
    label.setTextFormat(QtCore.Qt.PlainText)
    chart.readout = label
    layout.addWidget(label)
    layout.addWidget(chart, 1)
    return page


class LazyTabBuilder(QtCore.QObject):
    """包裝一個 `QTabWidget`：分頁標籤／順序一次建好（使用者一開始就看到完整
    分頁列表），但每個分頁背後真正的內容延遲到第一次切到該分頁才建立——建立
    好的分頁不會因為切走再切回來就重建。換股票／換部位等資料來源改變時呼叫
    `reset()`：不會立刻重建任何分頁，只把全部分頁標成「下次被切到時要重新
    `build()`」，讓沒被造訪過的分頁維持延遲、已經造訪過的分頁下次切回去才
    看到新資料；呼叫端通常接著呼叫 `activate_current()`，確保目前作用中的
    分頁不會停在舊資料。

    `build(container)` 是否要重建 widget 或只重新 populate 既有 widget，由
    呼叫端自己決定（`container` 是這個分頁固定不變的容器，`build` 每次被呼叫
    都拿到同一個），`LazyTabBuilder` 本身不管內容、只管「什麼時候該呼叫」。"""

    def __init__(self, tabs, parent=None):
        super().__init__(parent or tabs)
        self._tabs = tabs
        self._entries = []
        tabs.currentChanged.connect(self._on_current_changed)

    def add_tab(self, label, build):
        container = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        index = self._tabs.addTab(container, label)
        self._entries.append({"container": container, "build": build, "dirty": True})
        if index == self._tabs.currentIndex():
            self._maybe_build(index)
        return index

    def _on_current_changed(self, index):
        self._maybe_build(index)

    def _maybe_build(self, index):
        if not (0 <= index < len(self._entries)):
            return
        entry = self._entries[index]
        if entry["dirty"]:
            entry["dirty"] = False
            entry["build"](entry["container"])

    def activate_current(self):
        self._maybe_build(self._tabs.currentIndex())

    def reset(self):
        for entry in self._entries:
            entry["dirty"] = True


class ComparisonWidget(QtWidgets.QWidget):
    """「資料比較」分頁：左側分類樹勾選任意數量的序列，全部疊在右側同一張圖
    上——2026-12-10 改版，原本是左右兩個下拉選單各選一條、單位不同才切成雙軸
    （一次最多只能比較 2 條）。多條序列的單位往往差很多（元／股／張／%／技術
    指標原始值），直接疊在一起數字對不起來，所以全部換算成「以該序列自己
    第一筆資料為基準的漲跌%」，不管原始單位是什麼都能疊在同一個 Y 軸上比較
    走勢；點擊查值仍然顯示原始數值＋單位（`inspect_series` 存的是原始值，不是
    換算後的%），不是只看得到換算後的百分比。某條序列第一筆資料剛好是 0（或
    整段都沒資料）沒辦法算漲跌%，直接跳過不畫，不勉強硬除。"""

    def __init__(self):
        super().__init__()
        layout = QtWidgets.QHBoxLayout(self)
        self.tree = QtWidgets.QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setFixedWidth(220)
        self.tree.itemChanged.connect(self._on_item_changed)
        layout.addWidget(self.tree)

        self.chart = StockChart()
        apply_chart_theme(self.chart)
        layout.addWidget(chart_page(self.chart), 1)

        self.catalog = {}
        self._checked = set()

    def clear(self):
        self.set_sources([])

    def set_sources(self, sources):
        """sources 是 (group, source) 的清單：source 可以是已經畫好資料的
        StockChart（用 .series() 讀出目前畫的曲線，例如股價／三大法人這幾張
        既有圖表），也可以直接是一份 [(name, unit, values), ...] 序列清單
        （不需要真的畫在畫面上，例如「技術分析」24 類指標——同一時間畫面上
        只會顯示其中一種指標，但比較功能要能選到全部 24 種，所以直接從計算
        結果取序列，不透過畫出來的曲線）。換股票／資料重新整理時呼叫：同一個
        key（"分類／名稱"）在新資料裡還在的話維持原本勾選狀態，換股票不會把
        使用者選好的比較組合清空。"""
        self.catalog = {}
        with QtCore.QSignalBlocker(self.tree):
            self.tree.clear()
            for group, source in sources:
                series_list = source.series() if hasattr(source, "series") else source
                if not series_list:
                    continue
                group_item = QtWidgets.QTreeWidgetItem([group])
                group_item.setFlags(group_item.flags() & ~QtCore.Qt.ItemIsUserCheckable)
                self.tree.addTopLevelItem(group_item)
                for name, unit, values in series_list:
                    key = f"{group}／{name}"
                    self.catalog[key] = (name, unit, values)
                    item = QtWidgets.QTreeWidgetItem([name])
                    item.setFlags(item.flags() | QtCore.Qt.ItemIsUserCheckable)
                    item.setData(0, QtCore.Qt.UserRole, key)
                    item.setCheckState(0, QtCore.Qt.Checked if key in self._checked else QtCore.Qt.Unchecked)
                    group_item.addChild(item)
        self._checked &= set(self.catalog)
        self.refresh()

    def _on_item_changed(self, item, _column):
        key = item.data(0, QtCore.Qt.UserRole)
        if key is None:  # 分類標題列，不是可勾選的序列
            return
        if item.checkState(0) == QtCore.Qt.Checked:
            self._checked.add(key)
        else:
            self._checked.discard(key)
        self.refresh()

    def refresh(self):
        self.chart.clear()
        selected = sorted(
            ((key, *self.catalog[key]) for key in self._checked if key in self.catalog),
            key=lambda row: row[0],  # 穩定順序：勾選順序不影響顏色／圖例排列
        )
        if not selected:
            set_title(self.chart, "勾選左側項目開始比較")
            return
        dates = sorted(set().union(*(values.keys() for _key, _name, _unit, values in selected)))
        self.chart.dates = dates
        # 讀出用 key（"分類／名稱"）當顯示名稱，不是裸 name：不同分類常常剛好
        # 同名（例如「三大法人累計」跟「法人分別累計」都有「外資」），同時勾選
        # 兩個的話裸 name 會讓圖例跟點擊查值分不出是哪一條。
        self.chart.inspect_series = [(key, unit, values) for key, _name, unit, values in selected]
        plotted = 0
        for index, (key, name, unit, values) in enumerate(selected):
            baseline = next((values[d] for d in dates if values.get(d) is not None), None)
            if not baseline:
                continue
            color = series_color(name, index)  # 顏色仍用裸 name 查 ENTITY_COLORS（外資／投信…跟其他圖表同色）
            ys = [
                (values[d] - baseline) / baseline * 100 if values.get(d) is not None else float("nan")
                for d in dates
            ]
            curve = pg.PlotDataItem(
                list(range(len(dates))), ys,
                pen=pg.mkPen(color, width=CHART_LINE_WIDTH), name=key, connect="finite",
                symbol="o", symbolSize=4, symbolBrush=color, symbolPen=None,
            )
            self.chart.addItem(curve)
            plotted += 1
        set_date_ticks(self.chart, dates, max_labels=6)
        set_axis_label(self.chart, "left", "漲跌幅%（各自以第一筆資料為基準）")
        set_title(self.chart, f"資料比較｜已選 {plotted} 項｜點擊查看同日數值" if plotted else "勾選項目沒有可用的基準值")
        self.chart.enableAutoRange()
        self.chart.setXRange(0, max(1, len(dates) - 1), padding=.02)
