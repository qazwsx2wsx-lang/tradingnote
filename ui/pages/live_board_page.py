"""「即時看盤」頁：啟動既有的玉山看盤程式，並把畫面嵌在 TradingNote 裡。

憑證留在 esun/config.simulation.ini 與系統 Keychain。這頁不收集密碼。
"""

from uuid import uuid4

from PySide6 import QtCore, QtWidgets

from tradingnote_esun_board import (
    ESUN_BOARD_URL,
    OFFLINE_MESSAGE,
    board_launch_plan,
    board_view_url,
    probe_board,
)
from tradingnote_intraday import open_login_terminal

from ui.components.intraday_status import IntradayStatusLabel
from ui.widgets import accent_button
from ui.workers import run_task_in_thread

PROBE_INTERVAL_MS = 3_000
LAUNCH_HOLD_MS = 30_000


class LiveBoardPage(QtWidgets.QWidget):
    open_monitor = QtCore.Signal()

    def __init__(self, parent=None, *, autostart=True, board_url=ESUN_BOARD_URL, view_mode="board"):
        super().__init__(parent)
        self.board_url = board_url
        self.mode = "tape" if view_mode == "tape" else "board"
        self.monitor_id = str(uuid4()) if self.mode == "tape" else None
        self._disposed = False
        self._busy = False
        self._launch_hold = False
        self._view = None

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        bar = QtWidgets.QHBoxLayout()
        bar.setSpacing(8)
        self.status_label = IntradayStatusLabel(prefix="單股監控" if self.mode == "tape" else "即時看盤")
        self.launch_button = accent_button("啟動看盤", self._launch)
        self.launch_button.setToolTip(
            "用既有的玉山憑證啟動看盤程式。密碼只在終端機或 Keychain 處理，不會進入 TradingNote。"
        )
        bar.addWidget(self.status_label)
        bar.addWidget(self.launch_button)
        if self.mode == "board":
            self.monitor_button = accent_button("單股異常監控", self.open_monitor.emit)
            self.monitor_button.setToolTip("每次另開一個視窗，可同時監控不同股票的逐筆與疑似異常")
            bar.addWidget(self.monitor_button)
        bar.addStretch(1)
        layout.addLayout(bar)

        self._stack = QtWidgets.QStackedWidget()
        self.placeholder = QtWidgets.QLabel(
            (
                "單股逐筆、內外盤與疑似異常由玉山看盤程式提供。\n"
                if self.mode == "tape"
                else "自選股、分時、日 K、五檔與成交明細由玉山看盤程式提供。單股異常監控在另一個視窗。\n"
            ) + "\n"
            "沿用 esun 資料夾裡已經申請好的憑證與 Keychain 密碼，不重新申請、也不複製到 TradingNote。\n"
            "按「啟動看盤」後，若終端機詢問密碼或跳出 Keychain，請在那裡完成。"
        )
        self.placeholder.setWordWrap(True)
        self.placeholder.setAlignment(QtCore.Qt.AlignTop | QtCore.Qt.AlignLeft)
        self.placeholder.setProperty("muted", True)
        self._stack.addWidget(self.placeholder)
        layout.addWidget(self._stack, 1)

        self._timer = QtCore.QTimer(self)
        self._timer.setInterval(PROBE_INTERVAL_MS)
        self._timer.timeout.connect(self.refresh)
        if autostart:
            self._timer.start()
            self.refresh()
        else:
            self.apply_offline()

    def apply_offline(self):
        self.status_label.set_status(
            "offline",
            OFFLINE_MESSAGE,
            "啟動後會使用 esun/config.simulation.ini 的既有憑證。TradingNote 不讀取密碼。",
        )
        self.launch_button.setEnabled(not self._launch_hold)

    def apply_online(self, url):
        self._launch_hold = False
        self.status_label.set_status("ok", "已連上玉山看盤", url)
        self.launch_button.setEnabled(False)
        self._show_board(url)

    def refresh(self):
        if self._disposed or self._busy:
            return
        self._busy = True
        self._task = run_task_in_thread(self, lambda: probe_board(self.board_url), self._on_probe, self._on_probe_error)

    def _on_probe(self, result):
        self._busy = False
        if result.ok:
            self.apply_online(result.data["url"])
        else:
            self.status_label.set_status("offline", result.message or OFFLINE_MESSAGE, result.message or "")
            self.launch_button.setEnabled(not self._launch_hold)

    def _on_probe_error(self, message):
        self._busy = False
        self.status_label.set_status("error", "看盤狀態檢查失敗", message)
        self.launch_button.setEnabled(not self._launch_hold)

    def _show_board(self, url):
        if self._view is not None:
            return
        try:
            from PySide6.QtWebEngineWidgets import QWebEngineView
        except ImportError:
            self.placeholder.setText(
                f"看盤程式已在執行，這個環境無法內嵌瀏覽器。請用瀏覽器打開 {url}"
            )
            return
        from PySide6.QtCore import QUrl

        view = QWebEngineView()
        view.setUrl(QUrl(board_view_url(url, self.mode, self.monitor_id)))
        self._stack.addWidget(view)
        self._stack.setCurrentWidget(view)
        self._view = view

    def dispose(self):
        self._disposed = True
        self._timer.stop()
        if getattr(self, "_task", None) is not None:
            self._task.cancel()
        if self._view is not None:
            self._view.stop()
            self._view.setUrl(QtCore.QUrl("about:blank"))

    def _launch(self):
        plan = board_launch_plan()
        if not plan.ready:
            QtWidgets.QMessageBox.warning(self, "無法啟動看盤", plan.message)
            return
        self._launch_hold = True
        self.launch_button.setEnabled(False)
        try:
            open_login_terminal(plan.command)
        except OSError as exc:
            self._launch_hold = False
            self.launch_button.setEnabled(True)
            QtWidgets.QMessageBox.warning(self, "無法啟動看盤", str(exc))
            return
        self.status_label.set_status(
            "starting",
            "請在終端機完成登入",
            "終端機已打開。若 Keychain 已有密碼，看盤程式會直接起來；否則請在終端機輸入。",
        )
        QtCore.QTimer.singleShot(LAUNCH_HOLD_MS, self._release_launch_hold)

    def _release_launch_hold(self):
        self._launch_hold = False
        if self.status_label.level != "ok":
            self.launch_button.setEnabled(True)
