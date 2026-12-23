"""即時看盤：沿用旁邊 esun 專案已經申請好的憑證，不在 TradingNote 再申請一張。

esun/main.py 讀自己目錄裡的 config.simulation.ini（.p12 路徑、API Key）並用系統
Keychain 裡既有的帳戶／憑證密碼登入。TradingNote 只負責打開那支程式、再把
http://127.0.0.1:8000 嵌進「即時看盤」頁。這裡不讀設定檔內容、不讀密碼、不複製憑證。
"""

import shlex
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import urlopen
from urllib.parse import quote

from tradingnote_intraday import LoginLaunch, TIMEOUT_SECONDS

from tradingnote_api_config import ESUN_SERVER_URL

ESUN_BOARD_URL = ESUN_SERVER_URL
OFFLINE_MESSAGE = "玉山看盤尚未啟動"
BOARD_MARK = "玉山看盤"


def esun_root():
    """玉山看盤程式的資料夾，跟 TradingNote 同一層。"""
    return Path(__file__).resolve().parent.parent / "esun"


def _esun_python(root):
    for relative in (Path(".venv") / "bin" / "python", Path(".venv") / "Scripts" / "python.exe"):
        path = root / relative
        if path.exists():
            return path
    return None


def board_launch_plan(root=None):
    """組成啟動 esun/main.py 的終端機指令。不啟動程式、不讀設定檔內容。"""
    root = Path(root) if root is not None else esun_root()
    main = root / "main.py"
    if not main.is_file():
        return LoginLaunch(False, f"找不到玉山看盤程式：{main}")
    config = root / "config.simulation.ini"
    if not config.is_file():
        return LoginLaunch(
            False,
            f"找不到既有玉山設定檔：{config}\n"
            "看盤沿用這份設定裡的憑證，不另外申請。",
        )
    python = _esun_python(root)
    if python is None:
        return LoginLaunch(False, f"找不到玉山看盤的 Python 環境：{root / '.venv'}")
    command = f"cd {shlex.quote(str(root))} && {shlex.quote(str(python))} main.py"
    return LoginLaunch(True, "", command)


def board_view_url(base_url, mode, monitor_id=None):
    """看盤頁網址。tape 只顯示單股即時明細，其餘模式是完整看盤。"""
    root = f"{(base_url or ESUN_BOARD_URL).rstrip('/')}/"
    if mode == "tape":
        return root + ("?monitor=" + quote(monitor_id, safe="") if monitor_id else "") + "#tick"
    return root


def probe_board(base_url=None):
    """看本機看盤頁是否已是玉山看盤。成功時 data 含 url。"""
    from tradingnote_intraday import LiveResult

    url = f"{(base_url or ESUN_BOARD_URL).rstrip('/')}/"
    try:
        with urlopen(url, timeout=TIMEOUT_SECONDS) as resp:
            chunk = resp.read(4096)
    except HTTPError:
        return LiveResult(None, "看盤程式有回應，但頁面打不開")
    except (URLError, TimeoutError, ConnectionError, OSError):
        return LiveResult(None, OFFLINE_MESSAGE)
    except ValueError:
        return LiveResult(None, "看盤程式回應格式錯誤")
    if BOARD_MARK.encode() not in chunk:
        return LiveResult(None, f"{url} 不是玉山看盤（埠已被其他程式占用）")
    return LiveResult({"url": url})
