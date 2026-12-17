"""盤中資料連線燈號：「● 玉山已連線」這種一行文字＋顏色，滑鼠停上去看詳細原因。

主視窗狀態列（常駐）與個股視窗 hero 區共用。等級與文字由
tradingnote_intraday.describe_connection() 決定，這裡只管外觀。"""

from PySide6 import QtWidgets

from ui.theme import COLOR_GAIN, COLOR_LOSS, COLOR_MUTED, COLOR_WARNING

# 連線燈號用一般「綠＝正常、黃＝注意、紅＝有問題」的直覺，跟股價紅漲綠跌無關；
# 顏色常數借用主題裡現成的綠（COLOR_LOSS）、紅（COLOR_GAIN），不另外發明新顏色。
LEVEL_COLORS = {
    "ok": COLOR_LOSS,
    "stale": COLOR_WARNING,
    "error": COLOR_GAIN,
    "offline": COLOR_MUTED,
    "starting": COLOR_MUTED,
    "replay": COLOR_MUTED,
}


class IntradayStatusLabel(QtWidgets.QLabel):
    def __init__(self, prefix="盤中資料", parent=None):
        super().__init__(parent)
        self.prefix = prefix
        self.level = None
        self.set_status("starting", "檢查中...", "")

    def set_status(self, level, text, detail):
        self.level = level
        color = LEVEL_COLORS.get(level, COLOR_MUTED)
        prefix = f"{self.prefix}：" if self.prefix else ""
        self.setText(f"<span style='color:{color}'>●</span> {prefix}{text}")
        self.setToolTip(detail or text)
