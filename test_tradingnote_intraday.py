import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import json
import sqlite3
import tempfile
import unittest
from io import BytesIO
from urllib.error import HTTPError, URLError
from types import SimpleNamespace
from pathlib import Path
from unittest.mock import patch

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


class ClientTests(unittest.TestCase):
    def setUp(self):
        self.url = "http://127.0.0.1:8000"
        self.routes = {
            "/api/stock/2330": (200, {"source": "esun", "quote": QUOTE, "candles": None,
                                      "candles_message": "玉山分鐘資料暫不可用"}),
            "/api/health": (200, {"service": "esun", "connection": {"level": "stale", "label": "玉山資料未更新",
                                                  "detail": "快照停在 2026-12-14 10:00:00", "last_ok": "10:05:00",
                                                  "environment": "SIMULATION"}}),
        }
        def open_response(url, timeout):
            status, body = self.routes.get(url.removeprefix(self.url), (404, {"message": "查無"}))
            stream = BytesIO(json.dumps(body).encode())
            if status >= 400:
                raise HTTPError(url, status, "error", None, stream)
            return stream
        self.transport = patch.object(intraday, "urlopen", side_effect=open_response)
        self.opened = self.transport.start()
        self.addCleanup(self.transport.stop)

    def test_one_snapshot_supplies_quote_and_minutes_independently(self):
        quote, candles = intraday.fetch_live_snapshot("2330", base_url=self.url)
        self.assertTrue(quote.ok)
        self.assertEqual(quote.data["last"], 2020)
        self.assertFalse(candles.ok)
        self.assertEqual(candles.message, "玉山分鐘資料暫不可用")
        self.opened.assert_called_once_with(self.url + "/api/stock/2330", timeout=10)
        self.routes["/api/stock/2330"] = (200, {"source": "esun", "quote": None,
            "quote_message": "報價暫不可用", "candles": CANDLES, "candles_message": "已存分鐘資料"})
        quote, candles = intraday.fetch_live_snapshot("2330", base_url=self.url)
        self.assertFalse(quote.ok)
        self.assertTrue(candles.ok)
        self.assertEqual(candles.message, "已存分鐘資料")

    def test_compatibility_helpers_and_http_error(self):
        self.assertEqual(intraday.fetch_live_quote("2330", self.url).data["last"], 2020)
        self.assertFalse(intraday.fetch_intraday_candles("2330", self.url).ok)
        self.routes["/api/stock/2330"] = (503, {"message": "玉山看盤啟動中"})
        quote, candles = intraday.fetch_live_snapshot("2330", self.url)
        self.assertEqual(quote.message, "玉山看盤啟動中")
        self.assertFalse(candles.ok)

    def test_offline_returns_message_not_exception(self):
        self.opened.side_effect = URLError("connection refused")
        result = intraday.fetch_live_quote("2330", base_url=self.url)
        self.assertFalse(result.ok)
        self.assertEqual(result.message, intraday.OFFLINE_MESSAGE)

    def test_health_describes_connection(self):
        level, text, detail = intraday.describe_connection(intraday.fetch_health(base_url=self.url))
        self.assertEqual((level, text), ("stale", "玉山資料未更新（模擬環境）"))
        self.assertIn("快照停在", detail)
        self.assertIn("最後成功抓取 10:05:00", detail)

    def test_wrong_service_or_malformed_payload_is_not_accepted_as_live_data(self):
        for body in ({"quote": QUOTE}, [], {"source": "esun", "quote": {}, "candles": {}}):
            self.routes["/api/stock/2330"] = (200, body)
            quote, candles = intraday.fetch_live_snapshot("2330", self.url)
            self.assertFalse(quote.ok)
            self.assertFalse(candles.ok)
        self.routes["/api/health"] = (200, {"connection": {"level": "ok"}})
        self.assertFalse(intraday.fetch_health(self.url).ok)


class DescribeConnectionTests(unittest.TestCase):
    def test_offline_and_errors(self):
        level, text, detail = intraday.describe_connection(intraday.LiveResult(None, intraday.OFFLINE_MESSAGE))
        self.assertEqual((level, text), ("offline", "玉山看盤程式未啟動"))
        self.assertIn("登入連線", detail)
        self.assertNotIn("password", detail)
        level, text, detail = intraday.describe_connection(intraday.LiveResult(None, "查無 9999"))
        self.assertEqual((level, text, detail), ("error", "盤中資料錯誤", "查無 9999"))

    def test_ok_and_unknown_level(self):
        ok = intraday.LiveResult({"connection": {"level": "ok", "label": "玉山已連線", "detail": "即時快照"}})
        self.assertEqual(intraday.describe_connection(ok), ("ok", "玉山已連線", "即時快照"))
        weird = intraday.LiveResult({"connection": {"level": "???", "label": "x"}})
        self.assertEqual(intraday.describe_connection(weird)[0], "error")
        # 服務沒有 connection 欄位
        self.assertEqual(intraday.describe_connection(intraday.LiveResult({}))[:2], ("error", "狀態不明"))


class LoginLaunchTests(unittest.TestCase):
    def test_plan_builds_terminal_command_without_secrets(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "main.py").write_text("print('hi')\n", encoding="utf-8")
            (root / "config.simulation.ini").write_text("[Core]\n", encoding="utf-8")
            python = root / ".venv" / "bin" / "python"
            python.parent.mkdir(parents=True)
            python.write_text("", encoding="utf-8")
            plan = intraday.login_launch_plan(root)
        self.assertTrue(plan.ready)
        self.assertIn("main.py", plan.command)
        self.assertIn(str(python), plan.command)
        self.assertNotIn("password", plan.command.lower())

    def test_plan_reports_missing_esun(self):
        with tempfile.TemporaryDirectory() as tmp:
            plan = intraday.login_launch_plan(tmp)
        self.assertFalse(plan.ready)
        self.assertIn("找不到玉山看盤程式", plan.message)

    def test_terminal_argv_is_macos_only_and_carries_the_command(self):
        with patch.object(intraday.sys, "platform", "darwin"):
            argv = intraday.terminal_argv("cd '/tmp/esun' && '/tmp/python' main.py")
        self.assertEqual(argv[0], "osascript")
        self.assertIn("cd '/tmp/esun'", argv[-1])
        self.assertIn("Terminal", argv[-1])
        with patch.object(intraday.sys, "platform", "win32"):
            with self.assertRaises(OSError):
                intraday.terminal_argv("echo hi")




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


class UnifiedDialogTests(unittest.TestCase):
    def test_refresh_calls_only_one_esun_snapshot(self):
        from ui.dialogs import stock_detail
        quote, candles = intraday.LiveResult(QUOTE), intraday.LiveResult(CANDLES)
        dialog = SimpleNamespace(_live_busy=False, ticker="2330", _cached_price_history=[],
                                 _db_last_date=QUOTE["date"], _on_live_done=lambda value: None,
                                 _on_live_error=lambda message: None)
        received = []
        def run(parent, work, done, error):
            received.append(work())
            return None
        with patch.object(stock_detail, "fetch_live_snapshot", return_value=(quote, candles)) as fetch, \
             patch.object(stock_detail, "run_task_in_thread", side_effect=run):
            stock_detail.StockDetailDialog._refresh_live(dialog)
        fetch.assert_called_once_with("2330")
        self.assertIs(received[0][0], quote)
        self.assertIs(received[0][1], candles)


    def test_quote_failure_keeps_saved_candles_visible(self):
        from ui.dialogs.stock_detail import StockDetailDialog
        from unittest.mock import Mock
        dialog = SimpleNamespace(_live_busy=True, live_label=Mock(), intraday_widget=Mock(),
                                 _apply_live_to_full_panel=Mock())
        quote = intraday.LiveResult(None, "玉山報價暫不可用")
        candles = intraday.LiveResult({**CANDLES, "cached": True}, "已存分鐘資料")
        StockDetailDialog._on_live_done(dialog, (quote, candles, None))
        dialog.intraday_widget.set_data.assert_called_once_with(candles.data, "已存分鐘資料")
        self.assertEqual(dialog._last_live, (None, candles.data, "已存分鐘資料", None))

    def test_default_source_and_launch_plan_are_shared_with_board(self):
        from unittest.mock import Mock
        import tradingnote_esun_board as board
        self.assertEqual(intraday.INTRADAY_SERVER_URL, board.ESUN_BOARD_URL)
        self.assertTrue(str(board.esun_root()).endswith("/esun"))
        plan = intraday.LoginLaunch(True, "", "shared-command")
        with patch.object(board, "board_launch_plan", return_value=plan) as launch:
            self.assertIs(intraday.login_launch_plan(), plan)
        launch.assert_called_once_with(None)
        self.assertEqual(intraday.format_time(None), "—")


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

    def test_status_label_colors(self):
        from ui.components.intraday_status import LEVEL_COLORS, IntradayStatusLabel
        label = IntradayStatusLabel()
        label.set_status("ok", "玉山已連線", "即時快照 10:32")
        self.assertIn(LEVEL_COLORS["ok"], label.text())
        self.assertIn("盤中資料：玉山已連線", label.text())
        self.assertEqual(label.toolTip(), "即時快照 10:32")
        label.set_status("error", "玉山斷線", "")
        self.assertIn(LEVEL_COLORS["error"], label.text())
        self.assertEqual(label.toolTip(), "玉山斷線")
        self.assertNotEqual(LEVEL_COLORS["ok"], LEVEL_COLORS["error"])

    def test_login_button_enables_only_when_offline_and_opens_terminal(self):
        from ui.intraday_session import IntradaySessionBar
        bar = IntradaySessionBar(autostart=False)
        bar.apply_connection("offline", "玉山看盤程式未啟動", "按登入連線")
        self.assertTrue(bar.login_button.isEnabled())
        bar.apply_connection("ok", "玉山已連線", "即時快照")
        self.assertFalse(bar.login_button.isHidden())
        self.assertFalse(bar.login_button.isEnabled())
        bar.apply_connection("offline", "玉山看盤程式未啟動", "按登入連線")
        plan = intraday.LoginLaunch(True, "", "cd '/tmp/esun' && '/tmp/python' main.py")
        opened = []
        with patch("ui.intraday_session.login_launch_plan", return_value=plan), \
             patch("ui.intraday_session.open_login_terminal", side_effect=opened.append):
            bar.login_button.click()
        self.assertEqual(opened, [plan.command])
        self.assertFalse(bar.login_button.isEnabled())
        self.assertIn("終端機", bar.status_label.text())

    def test_cached_chart_labels_its_actual_date_and_last_minute(self):
        from ui.charts.intraday import IntradayChartWidget
        widget = IntradayChartWidget()
        widget.set_data({**CANDLES, "cached": True}, "已保存資料", updated="13:30")
        self.assertIn("2026-12-14", widget.status_label.text())
        self.assertIn("10:32", widget.status_label.text())
        self.assertIn("已保存資料", widget.status_label.text())
        self.assertNotIn("13:30", widget.status_label.text())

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
