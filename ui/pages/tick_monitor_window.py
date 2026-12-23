"""單股異常監控的獨立視窗。內容仍是玉山看盤頁的逐筆畫面。"""

from PySide6 import QtCore, QtWidgets

from ui.pages.live_board_page import LiveBoardPage


class TickMonitorWindow(QtWidgets.QMainWindow):
    closed = QtCore.Signal(object)

    def __init__(self, parent=None, *, autostart=True):
        super().__init__(parent)
        self.setAttribute(QtCore.Qt.WA_DeleteOnClose, True)
        self.setWindowTitle("單股異常監控")
        self.setWindowFlag(QtCore.Qt.Window, True)
        self.resize(1100, 760)
        self.board = LiveBoardPage(self, autostart=autostart, view_mode="tape")
        self.setCentralWidget(self.board)

    def closeEvent(self, event):
        self.board.dispose()
        self.closed.emit(self)
        super().closeEvent(event)
