"""盤中資料：向本機「盤中選股」程式（../intraday-screener，預設 http://127.0.0.1:8010）要
單檔即時報價與分時 K 線，給個股視窗的線圖用。

TradingNote 自己不登入玉山、不讀取也不儲存密碼。登入發生在盤中選股程式裡：
設定頁的「登入連線」只負責打開前景終端機執行那支程式，Keychain 授權和密碼都由使用者
在終端機處理。那支程式沒開時，這裡的查詢回傳「未連線」，畫面照舊只顯示日線，不報錯。

盤中選股程式回傳的格式（成交量單位已換成「股」，跟 daily_prices 一致）：
  GET /api/quote/{ticker}   {"date", "time"(HHMMSS), "session", "open", "high", "low", "last",
                             "prev_close", "change_pct", "volume_shares", ...}
  GET /api/candles/{ticker} {"date", "prev_close", "candles": [{"time"(HH:MM), "open", "high",
                             "low", "close", "volume_shares"}]}
"""

import json
import shlex
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

from tradingnote_api_config import INTRADAY_SERVER_URL

TIMEOUT_SECONDS = 2
OFFLINE_MESSAGE = "盤中資料未連線（啟動盤中選股程式後自動更新）"


@dataclass(frozen=True)
class LiveResult:
    """data：成功時的回應 dict，否則 None；message：失敗原因（給畫面顯示）。"""
    data: dict | None
    message: str | None = None

    @property
    def ok(self):
        return self.data is not None


def _get(path, base_url=None):
    url = f"{(base_url or INTRADAY_SERVER_URL).rstrip('/')}{path}"
    try:
        with urlopen(url, timeout=TIMEOUT_SECONDS) as resp:
            return LiveResult(json.loads(resp.read()))
    except HTTPError as exc:   # 伺服器有回應但查不到（回放模式沒有分時、查無代號等），帶它的說明
        try:
            message = json.loads(exc.read()).get("message")
        except (ValueError, AttributeError):
            message = None
        return LiveResult(None, message or f"盤中資料查詢失敗（HTTP {exc.code}）")
    except (URLError, TimeoutError, ConnectionError, OSError):
        return LiveResult(None, OFFLINE_MESSAGE)
    except ValueError:
        return LiveResult(None, "盤中資料格式錯誤")


def fetch_live_quote(ticker, base_url=None):
    return _get(f"/api/quote/{ticker}", base_url)


def fetch_intraday_candles(ticker, base_url=None):
    return _get(f"/api/candles/{ticker}", base_url)


def fetch_health(base_url=None):
    return _get("/api/health", base_url)


# 連線燈號等級：ok／stale／error／starting／replay 來自盤中選股程式（見它的
# Scanner.connection_status），offline 是 TradingNote 這邊連不到盤中選股程式
CONNECTION_LEVELS = ("ok", "stale", "error", "starting", "replay", "offline")


def describe_connection(result):
    """把 fetch_health()（或帶 "connection" 欄位的 fetch_live_quote()）結果整理成
    (level, 簡短文字, 詳細說明)，給狀態列／個股視窗顯示。"""
    if not result.ok:
        if result.message == OFFLINE_MESSAGE:
            return ("offline", "盤中選股程式未啟動",
                    "到「設定」頁按「登入連線」。會打開終端機啟動盤中選股程式；"
                    "若跳出 Keychain 視窗請按允許，若終端機詢問密碼請自行輸入。"
                    "TradingNote 不會讀取或儲存密碼。")
        return "error", "盤中資料錯誤", result.message or ""
    conn = result.data.get("connection") or {}
    level = conn.get("level") if conn.get("level") in CONNECTION_LEVELS else "error"
    text = conn.get("label") or "狀態不明"
    if conn.get("environment") == "SIMULATION":
        text += "（模擬環境）"
    detail = conn.get("detail") or ""
    if conn.get("last_ok"):
        detail += f"\n最後成功抓取 {conn['last_ok']}"
    return level, text, detail.strip()


@dataclass(frozen=True)
class LoginLaunch:
    """「登入連線」要不要打開終端機。command 是給終端機執行的一行指令，不含任何密碼。"""
    ready: bool
    message: str
    command: str = ""


def screener_root():
    """盤中選股程式的資料夾，跟 TradingNote 同一層。"""
    return Path(__file__).resolve().parent.parent / "intraday-screener"


def _screener_python(root):
    for relative in (Path(".venv") / "bin" / "python", Path(".venv") / "Scripts" / "python.exe"):
        path = root / relative
        if path.exists():
            return path
    return None


def login_launch_plan(root=None):
    """檢查盤中選股程式在不在，組成終端機指令。不啟動任何程式、不讀密碼。"""
    root = Path(root) if root is not None else screener_root()
    main = root / "main.py"
    if not main.is_file():
        return LoginLaunch(False, f"找不到盤中選股程式：{main}")
    python = _screener_python(root)
    if python is None:
        return LoginLaunch(False, f"找不到盤中選股程式的 Python 環境：{root / '.venv'}\n請先在該資料夾建立 .venv 並安裝套件。")
    command = f"cd {shlex.quote(str(root))} && {shlex.quote(str(python))} main.py"
    return LoginLaunch(True, "", command)


def terminal_argv(command):
    """把登入指令包成「打開前景終端機」的系統呼叫。只有 macOS：Keychain 授權視窗需要前景程式。"""
    if sys.platform != "darwin":
        raise OSError("登入連線目前只在 macOS 打開終端機。請改在終端機執行盤中選股程式的 main.py。")
    escaped = command.replace("\\", "\\\\").replace('"', '\\"')
    script = (
        f'tell application "Terminal" to do script "{escaped}"\n'
        'tell application "Terminal" to activate'
    )
    return ["osascript", "-e", script]


def open_login_terminal(command, popen=subprocess.Popen):
    """打開終端機執行 command。呼叫端不應把密碼放進 command。"""
    popen(terminal_argv(command))


def format_time(hhmmss):
    text = str(hhmmss or "").zfill(6)
    return f"{text[:2]}:{text[2:4]}"


def live_price_row(quote):
    """即時報價 → price_history 格式的一列（同 tradingnote_technical.build_price_history），
    另加 "live": True 標記，畫圖時用來標「盤中」。還沒成交（沒有現價）回傳 None。
    開／高／低缺值時用現價補，K 棒至少畫得出一條線。"""
    last = quote.get("last")
    if last is None:
        return None
    return {
        "date": quote["date"],
        "open": quote.get("open") if quote.get("open") is not None else last,
        "high": quote.get("high") if quote.get("high") is not None else last,
        "low": quote.get("low") if quote.get("low") is not None else last,
        "close": last,
        "change_pct": quote.get("change_pct"),
        "volume": quote.get("volume_shares"),
        "trading_value": None,
        "live": True,
    }


def merge_live_price_history(price_history, quote, db_last_date=None):
    """把今天的即時列接到日線最後面。只有快照日期比既有日線（含資料庫最後一天 db_last_date）
    都新的時候才接；資料庫已經有今天（16:30 排程跑完後）就不接，以資料庫為準。
    回傳新的 list，不改動傳入的 price_history。"""
    rows = list(price_history or ())
    if not quote:
        return rows
    row = live_price_row(quote)
    if row is None:
        return rows
    known = [r["date"] for r in rows] + ([db_last_date] if db_last_date else [])
    if known and row["date"] <= max(known):
        return rows
    return rows + [row]


def db_last_price_date(db_path, ticker):
    """這檔在 daily_prices 的最後一個交易日（唯讀）；沒有回傳 None。"""
    import sqlite3
    from pathlib import Path

    path = Path(db_path)
    if not path.exists():
        return None
    with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True) as conn:
        row = conn.execute("SELECT MAX(date) FROM daily_prices WHERE ticker = ? AND close IS NOT NULL",
                           (ticker,)).fetchone()
    return row[0] if row else None
