"""「分時走勢」：今天每分鐘的成交價（上）與成交量（下），資料來自 esun 看盤服務
（見 tradingnote_intraday.py）。StockDetailDialog 主畫面與 DetailChartPanel 各用一個實例。

X 軸固定 09:00～13:30（每分鐘一格，x＝開盤後第幾分鐘），還沒交易的時段留白，
一眼看得出現在走到哪裡。點擊價格圖會在下方同時顯示那一分鐘的價格與成交量。"""

import pyqtgraph as pg
from PySide6 import QtCore, QtWidgets

from ui.charts.base import (
    apply_chart_theme,
    clear_zoom_limits,
    empty_state,
    line,
    ref_line,
    set_axis_label,
    set_title,
    signed_brushes,
)
from ui.stock_charts import StockChart, chart_page
from ui.theme import COLOR_ACCENT

SESSION_MINUTES = 270
TICK_EVERY_MINUTES = 30
LEFT_AXIS_WIDTH = 64
MINUTE_LABELS = [f"{9 + m // 60:02d}:{m % 60:02d}" for m in range(SESSION_MINUTES + 1)]


def _minute_index(hhmm):
    hour, minute = (int(p) for p in hhmm.split(":")[:2])
    return (hour - 9) * 60 + minute


def _set_session_axis(chart):
    chart.dates = list(MINUTE_LABELS)
    chart.getAxis("bottom").setTicks(
        [[(i, MINUTE_LABELS[i]) for i in range(0, SESSION_MINUTES + 1, TICK_EVERY_MINUTES)]])
    clear_zoom_limits(chart)
    chart.setXRange(0, SESSION_MINUTES, padding=0.01)


def populate_intraday_charts(price_chart, volume_chart, payload, empty_text):
    """payload：esun 標準分鐘資料回應（{"prev_close", "candles": [...]}）或 None。"""
    price_chart.clear()
    volume_chart.clear()
    candles = [c for c in (payload or {}).get("candles") or []
               if 0 <= _minute_index(c["time"]) <= SESSION_MINUTES and c.get("close") is not None]
    if not candles:
        empty_state(price_chart, empty_text, title="分時走勢")
        return False

    xs = [_minute_index(c["time"]) for c in candles]
    closes = [c["close"] for c in candles]
    volumes = [(c.get("volume_shares") or 0) / 1000 for c in candles]
    prev_close = payload.get("prev_close")

    for chart in (price_chart, volume_chart):
        _set_session_axis(chart)

    line(price_chart, xs, closes, "成交價", color=COLOR_ACCENT)
    if prev_close is not None:
        ref_line(price_chart, y=prev_close)
    lo = min(closes + ([prev_close] if prev_close is not None else []))
    hi = max(closes + ([prev_close] if prev_close is not None else []))
    pad = (hi - lo) * 0.1 or max(abs(hi) * 0.005, 0.01)
    price_chart.setYRange(lo - pad, hi + pad, padding=0)
    last = closes[-1]
    change = f"{(last / prev_close - 1) * 100:+.2f}%" if prev_close else ""
    set_title(price_chart, f"分時走勢｜{candles[-1]['time']}　{last:,.2f}　{change}")
    set_axis_label(price_chart, "left", "成交價（元）")

    # 量的顏色：這一分鐘收盤比前一分鐘高＝紅、低＝綠（第一分鐘跟昨收比）
    reference = [prev_close] + closes[:-1]
    moves = [c - r if r is not None else 0 for c, r in zip(closes, reference)]
    bars = pg.BarGraphItem(x=xs, height=volumes, width=0.8,
                           brushes=signed_brushes(moves), pen=pg.mkPen(None))
    volume_chart.addItem(bars)
    volume_chart.setYRange(0, max(volumes) * 1.1 or 1, padding=0)
    set_axis_label(volume_chart, "left", "成交量（張）")

    price_chart.inspect_series = [
        ("成交價", "元", {MINUTE_LABELS[x]: v for x, v in zip(xs, closes)}),
        ("成交量", "張", {MINUTE_LABELS[x]: v for x, v in zip(xs, volumes)}),
    ]
    return True


class IntradayChartWidget(QtWidgets.QWidget):
    """狀態列＋價格圖（附點擊查值）＋成交量圖，兩張圖 X 軸連動。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.status_label = QtWidgets.QLabel("盤中資料讀取中...")
        self.status_label.setProperty("muted", True)
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        self.price_chart = StockChart()
        apply_chart_theme(self.price_chart, min_height=220)
        self.volume_chart = StockChart()
        apply_chart_theme(self.volume_chart, min_height=110)
        self.volume_chart.setMaximumHeight(160)
        self.volume_chart.setXLink(self.price_chart)
        # 兩張圖左軸固定同寬，同一分鐘的價格和成交量才會上下對齊
        for chart in (self.price_chart, self.volume_chart):
            chart.getAxis("left").setWidth(LEFT_AXIS_WIDTH)
        layout.addWidget(chart_page(self.price_chart), 3)
        # 價格圖被 chart_page 包了一層（預設邊距），量圖也包一層同樣邊距的容器，左右才對齊
        volume_page = QtWidgets.QWidget()
        QtWidgets.QVBoxLayout(volume_page).addWidget(self.volume_chart)
        layout.addWidget(volume_page, 1)
        self.set_data(None, "盤中資料讀取中...")

    def set_data(self, payload, message=None, updated=None):
        """payload：/api/candles 回應或 None；message：沒有資料時的說明；
        updated：最後更新時間字串（例如 "10:32"）。"""
        has_data = populate_intraday_charts(
            self.price_chart, self.volume_chart, payload, message or "今天尚無分時資料")
        if has_data:
            day = payload.get("date") or "今日"
            if payload.get("cached"):
                updated = (payload.get("candles") or [{}])[-1].get("time")
            suffix = f"｜{message}" if message else ""
            self.status_label.setText(f"{day} 分時（每 30 秒更新）｜最後更新 {updated or '—'}{suffix}")
        else:
            self.status_label.setText(message or "今天尚無分時資料")
        self.status_label.setAlignment(QtCore.Qt.AlignLeft)
