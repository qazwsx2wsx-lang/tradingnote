"""設定頁的盤中連線：燈號，以及「登入連線」按鈕。

燈號文字來自 tradingnote_intraday.describe_connection。連不到玉山看盤程式時按鈕可按，
按下後打開終端機讓使用者自己完成玉山登入；這裡不收集密碼。
"""

from PySide6 import QtCore, QtWidgets

from tradingnote_intraday import describe_connection, fetch_health, login_launch_plan, open_login_terminal

from ui.components.intraday_status import IntradayStatusLabel
from ui.widgets import accent_button
from ui.workers import run_task_in_thread

HEALTH_INTERVAL_MS = 30_000
LOGIN_HOLD_MS = 30_000  # 按過登入後暫時不能再按，避免連續打開好幾個終端機


class IntradaySessionBar(QtWidgets.QWidget):
    def __init__(self, parent=None, *, autostart=True):
        super().__init__(parent)
        self._busy = False
        self._login_hold = False
        layout = QtWidgets.QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        self.status_label = IntradayStatusLabel(prefix="即時報價")
        self.login_button = accent_button("登入連線", self._login)
        self.login_button.setToolTip(
            "打開終端機啟動 esun 看盤並登入玉山。密碼只在終端機或 Keychain 處理，不會進入 TradingNote。"
        )
        layout.addWidget(self.status_label)
        layout.addWidget(self.login_button)
        layout.addStretch(1)

        self._timer = QtCore.QTimer(self)
        self._timer.setInterval(HEALTH_INTERVAL_MS)
        self._timer.timeout.connect(self.refresh)
        if autostart:
            self._timer.start()
            self.refresh()

    def apply_connection(self, level, text, detail):
        self.status_label.set_status(level, text, detail)
        offline = level == "offline"
        if not offline:
            self._login_hold = False
        self.login_button.setEnabled(offline and not self._login_hold)

    def refresh(self):
        """背景問 /api/health；上一次還沒回來就略過。"""
        if self._busy:
            return
        self._busy = True
        self._task = run_task_in_thread(self, fetch_health, self._on_health, self._on_health_error)

    def _on_health(self, result):
        self._busy = False
        self.apply_connection(*describe_connection(result))

    def _on_health_error(self, message):
        self._busy = False
        self.apply_connection("error", "狀態檢查失敗", message)

    def _login(self):
        plan = login_launch_plan()
        if not plan.ready:
            QtWidgets.QMessageBox.warning(self, "無法登入", plan.message)
            return
        self._login_hold = True
        self.login_button.setEnabled(False)
        try:
            open_login_terminal(plan.command)
        except OSError as exc:
            self._login_hold = False
            self.login_button.setEnabled(True)
            QtWidgets.QMessageBox.warning(self, "無法登入", str(exc))
            return
        self.status_label.set_status(
            "starting",
            "請在終端機完成登入",
            "終端機已打開。允許 Keychain 或輸入密碼後，玉山看盤程式會開始提供即時報價。",
        )
        QtCore.QTimer.singleShot(LOGIN_HOLD_MS, self._release_login_hold)

    def _release_login_hold(self):
        self._login_hold = False
        if self.status_label.level == "offline":
            self.login_button.setEnabled(True)
