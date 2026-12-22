"""即時看盤：啟動指令不得含密碼，連線探測只認玉山看盤頁。"""

import os
import tempfile
import threading
import unittest

from PySide6 import QtCore
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import tradingnote_esun_board as board


class _QuietHandler(BaseHTTPRequestHandler):
    body = b""

    def do_GET(self):
        payload = type(self).body
        self.send_response(200)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, fmt, *args):
        return


class BoardLaunchTests(unittest.TestCase):
    def test_plan_uses_existing_esun_tree_without_secrets(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "main.py").write_text("print('hi')\n", encoding="utf-8")
            (root / "config.simulation.ini").write_text("[Core]\n", encoding="utf-8")
            python = root / ".venv" / "bin" / "python"
            python.parent.mkdir(parents=True)
            python.write_text("", encoding="utf-8")
            plan = board.board_launch_plan(root)
        self.assertTrue(plan.ready)
        self.assertIn("main.py", plan.command)
        self.assertIn(str(python), plan.command)
        self.assertNotIn("config.simulation.ini", plan.command)
        self.assertNotIn("password", plan.command.lower())
        self.assertNotIn(".p12", plan.command)

    def test_plan_refuses_missing_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "main.py").write_text("", encoding="utf-8")
            plan = board.board_launch_plan(root)
        self.assertFalse(plan.ready)
        self.assertIn("憑證", plan.message)

    def test_probe_accepts_esun_page_and_rejects_other_servers(self):
        class Handler(_QuietHandler):
            body = "<title>玉山看盤</title>".encode()

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        url = f"http://127.0.0.1:{server.server_address[1]}"
        try:
            result = board.probe_board(url)
            self.assertTrue(result.ok)
            self.assertEqual(result.data["url"], url + "/")
            Handler.body = b"other app"
            other = board.probe_board(url)
            self.assertFalse(other.ok)
            self.assertIn("不是玉山看盤", other.message)
        finally:
            server.shutdown()
            server.server_close()

    def test_tape_view_uses_tick_hash(self):
        self.assertEqual(board.board_view_url("http://127.0.0.1:8000", "tape"), "http://127.0.0.1:8000/#tick")
        self.assertEqual(board.board_view_url("http://127.0.0.1:8000/", "board"), "http://127.0.0.1:8000/")

    def test_probe_offline(self):
        result = board.probe_board("http://127.0.0.1:9")
        self.assertFalse(result.ok)
        self.assertEqual(result.message, board.OFFLINE_MESSAGE)


class LiveBoardPageTests(unittest.TestCase):
    def test_launch_button_opens_terminal_without_reading_config(self):
        from PySide6 import QtWidgets

        from ui.pages.live_board_page import LiveBoardPage

        app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
        page = LiveBoardPage(autostart=False)
        opened = []
        plan = board.board_launch_plan
        ready = type("P", (), {"ready": True, "message": "", "command": "cd '/tmp/esun' && '/tmp/python' main.py"})()
        with patch("ui.pages.live_board_page.board_launch_plan", return_value=ready), \
             patch("ui.pages.live_board_page.open_login_terminal", side_effect=opened.append):
            page.launch_button.click()
            app.processEvents()
        self.assertEqual(opened, [ready.command])
        self.assertFalse(page.launch_button.isEnabled())
        self.assertIs(plan, board.board_launch_plan)

    def test_monitor_opens_as_its_own_window(self):
        from PySide6 import QtWidgets

        from ui.pages.live_board_page import LiveBoardPage
        from ui.pages.tick_monitor_window import TickMonitorWindow

        app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
        page = LiveBoardPage(autostart=False)
        opened = []
        page.open_monitor.connect(lambda: opened.append(True))
        page.monitor_button.click()
        app.processEvents()
        self.assertEqual(opened, [True])
        self.assertEqual(page.mode, "board")

        window = TickMonitorWindow(autostart=False)
        self.assertEqual(window.windowTitle(), "單股異常監控")
        self.assertEqual(window.board.mode, "tape")
        self.assertTrue(window.windowFlags() & QtCore.Qt.Window)
        window.close()
