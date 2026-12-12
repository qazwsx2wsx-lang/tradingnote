import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import json
import sqlite3
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from PySide6 import QtWidgets

import tradingnote_intraday as intraday
from tradingnote_technical import load_local_technical

QUOTE = {"ticker": "2330", "date": "2026-12-14", "time": "103200", "session": "盤中",
         "open": 2010, "high": 2035, "low": 2000, "last": 2020, "prev_close": 2010,
         "change_pct": 0.5, "volume_shares": 12_345_000}
CANDLES = {"ticker": "2330", "date": "2026-12-14", "prev_close": 2010, "candles": [
    {"time": "09:00", "open": 2010, "high": 2015, "low": 2005, "close": 2012, "volume_shares": 1_200_000},
    {"time": "09:01", "open": 2012, "high": 2020, "low": 2010, "close": 2008, "volume_shares": 300_000},
    {"time": "10:32", "open": 2018, "high": 2022, "low": 2016, "close": 2020, "volume_shares": 50_000},
]}


def _history(dates):
    return [{"date": d, "open": 10.0, "high": 11.0, "low": 9.0, "close": 10.0 + i,
             "change_pct": None, "volume": 1000, "trading_value": None} for i, d in enumerate(dates)]


class _Handler(BaseHTTPRequestHandler):
    routes = {}

    def do_GET(self):  # noqa: N802
        status, body = self.routes.get(self.path, (404, {"message": "查無"}))
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *_args):
        pass


class ClientTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _Handler.routes = {
            "/api/quote/2330": (200, QUOTE),
            "/api/candles/2330": (503, {"message": "回放模式沒有分時資料"}),
        }
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        cls.url = f"http://127.0.0.1:{cls.server.server_address[1]}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def test_ok_and_server_message(self):
        quote = intraday.fetch_live_quote("2330", base_url=self.url)
        self.assertTrue(quote.ok)
        self.assertEqual(quote.data["last"], 2020)
        candles = intraday.fetch_intraday_candles("2330", base_url=self.url)
        self.assertFalse(candles.ok)
        self.assertEqual(candles.message, "回放模式沒有分時資料")   # 帶伺服器自己的說明

    def test_offline_returns_message_not_exception(self):
        with socket_closed_port() as url:
            result = intraday.fetch_live_quote("2330", base_url=url)
        self.assertFalse(result.ok)
        self.assertEqual(result.message, intraday.OFFLINE_MESSAGE)


class socket_closed_port:
    """拿一個確定沒人在聽的本機 port。"""

    def __enter__(self):
        import socket
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        self.port = s.getsockname()[1]
        s.close()
        return f"http://127.0.0.1:{self.port}"

    def __exit__(self, *_args):
        return False


class MergeTests(unittest.TestCase):
    def test_appends_today_after_history(self):
        merged = intraday.merge_live_price_history(_history(["2026-12-10", "2026-12-11"]), QUOTE)
        self.assertEqual([r["date"] for r in merged], ["2026-12-10", "2026-12-11", "2026-12-14"])
        today = merged[-1]
        self.assertTrue(today["live"])
        self.assertEqual((today["open"], today["high"], today["low"], today["close"]), (2010, 2035, 2000, 2020))
        self.assertEqual(today["volume"], 12_345_000)

    def test_not_appended_when_db_already_has_today(self):
        rows = _history(["2026-12-11"])
        self.assertEqual(intraday.merge_live_price_history(rows, QUOTE, db_last_date="2026-12-14"), rows)
        self.assertEqual(intraday.merge_live_price_history(_history(["2026-12-14"]), QUOTE), _history(["2026-12-14"]))

    def test_no_trade_yet_or_no_quote(self):
        rows = _history(["2026-12-11"])
        self.assertEqual(intraday.merge_live_price_history(rows, {**QUOTE, "last": None}), rows)
        self.assertEqual(intraday.merge_live_price_history(rows, None), rows)
        # 開高低缺值時用現價補
        row = intraday.live_price_row({**QUOTE, "open": None, "high": None, "low": None})
        self.assertEqual((row["open"], row["high"], row["low"]), (2020, 2020, 2020))

    def test_does_not_mutate_input(self):
        rows = _history(["2026-12-11"])
        intraday.merge_live_price_history(rows, QUOTE)
        self.assertEqual(len(rows), 1)

    def test_technical_includes_live_day_and_db_last_date(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "history.db"
            conn = sqlite3.connect(db)
            conn.execute("CREATE TABLE daily_prices (date TEXT, ticker TEXT, close REAL, volume INTEGER, "
                         "trading_value REAL)")
            days = [f"2026-11-{d:02d}" for d in range(1, 31)] + ["2026-12-11"]
            conn.executemany("INSERT INTO daily_prices VALUES (?, '2330', ?, 1000, NULL)",
                             [(d, 2000 + i) for i, d in enumerate(days)])
            conn.commit()
            conn.close()
            self.assertEqual(intraday.db_last_price_date(db, "2330"), "2026-12-11")
            self.assertIsNone(intraday.db_last_price_date(db, "9999"))
            merged = intraday.merge_live_price_history([], QUOTE, intraday.db_last_price_date(db, "2330"))
            technical = load_local_technical(db, "2330", merged)
            self.assertEqual(technical["dates"][-1], "2026-12-14")
            # MA5 最後一筆＝資料庫最後 4 天收盤＋今天的即時價
            closes = [2000 + i for i in range(len(days))][-4:] + [2020]
            self.assertAlmostEqual(technical["charts"]["ma"]["series"]["MA5"][-1], sum(closes) / 5)


class WidgetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])

    def test_intraday_widget_plots_session_axis(self):
        from ui.charts.intraday import IntradayChartWidget
        widget = IntradayChartWidget()
        widget.set_data(CANDLES, updated="10:32")
        chart = widget.price_chart
        self.assertEqual(len(chart.dates), 271)                      # 09:00～13:30 每分鐘
        xs, ys = chart.listDataItems()[0].getData()
        self.assertEqual(list(xs), [0, 1, 92])                       # 10:32 是開盤後第 92 分鐘
        self.assertEqual(list(ys), [2012, 2008, 2020])
        prices = dict((name, values) for name, _unit, values in chart.inspect_series)
        self.assertEqual(prices["成交量"]["09:00"], 1200)               # 股 → 張
        self.assertIn("最後更新 10:32", widget.status_label.text())
        chart.select_index(1)
        self.assertIn("09:01", chart.readout.text())

    def test_intraday_widget_empty_state(self):
        from ui.charts.intraday import IntradayChartWidget
        widget = IntradayChartWidget()
        widget.set_data(None, intraday.OFFLINE_MESSAGE)
        self.assertEqual(widget.status_label.text(), intraday.OFFLINE_MESSAGE)
        self.assertEqual(widget.price_chart.listDataItems(), [])

    def test_detail_panel_live_bar_and_intraday_tab(self):
        import ui.charts.detail as detail
        panel = detail.DetailChartPanel()
        labels = [panel.tabs.tabText(i) for i in range(panel.tabs.count())]
        self.assertEqual(labels[:2], ["歷史股價", "分時走勢"])
        history = _history([f"2026-12-{d:02d}" for d in range(1, 12)])
        panel.set_data({"price_history": history})
        panel.set_live(QUOTE, CANDLES, updated="10:32")
        chart = panel._price_chart_state["chart"]
        self.assertEqual(chart.dates[-1], "2026-12-14")
        self.assertIn("含今日盤中 10:32", chart.plotItem.titleLabel.text)
        self.assertEqual(panel._technical_data()["dates"][-1], "2026-12-14")
        panel.tabs.setCurrentIndex(1)
        widget = panel._intraday_state["widget"]
        self.assertEqual(len(widget.price_chart.listDataItems()), 1)
        # 斷線：盤中棒拿掉，分時頁顯示原因
        panel.set_live(None, None, intraday.OFFLINE_MESSAGE)
        self.assertEqual(widget.status_label.text(), intraday.OFFLINE_MESSAGE)
        panel.tabs.setCurrentIndex(0)
        self.assertEqual(chart.dates[-1], "2026-12-11")


if __name__ == "__main__":
    unittest.main()
