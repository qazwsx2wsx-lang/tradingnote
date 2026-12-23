"""個股盤中資料統一由 esun 看盤服務提供，預設 localhost:8000。

/api/stock/{ticker} 一次回傳標準化報價與分鐘線；成交量使用股，日期保留來源交易日。
TradingNote 不登入玉山或讀取密碼；設定頁與即時看盤都啟動相同的 esun/main.py。
"""

import json
import subprocess
import sys
from dataclasses import dataclass
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

from tradingnote_api_config import INTRADAY_SERVER_URL

TIMEOUT_SECONDS = 2
OFFLINE_MESSAGE = "盤中資料未連線（啟動玉山看盤後自動更新）"


@dataclass(frozen=True)
class LiveResult:
    """data：成功時的回應 dict，否則 None；message：失敗原因（給畫面顯示）。"""
    data: dict | None
    message: str | None = None

    @property
    def ok(self):
        return self.data is not None


def _get(path, base_url=None, timeout=TIMEOUT_SECONDS):
    url = f"{(base_url or INTRADAY_SERVER_URL).rstrip('/')}{path}"
    try:
        with urlopen(url, timeout=timeout) as resp:
            data = json.loads(resp.read())
            if not isinstance(data, dict):
                return LiveResult(None, "盤中資料格式錯誤")
            return LiveResult(data)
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


def fetch_live_snapshot(ticker, base_url=None):
    """一次向 esun 取報價和分鐘線，各自保留錯誤，允許只顯示已存分鐘資料。"""
    from urllib.parse import quote
    result = _get(f"/api/stock/{quote(str(ticker), safe='')}", base_url, timeout=10)
    if not result.ok:
        return result, result
    payload = result.data
    if payload.get("source") != "esun":
        error = LiveResult(None, "行情服務不是 esun，請確認服務網址並重啟玉山看盤")
        return error, error
    q, candles = payload.get("quote"), payload.get("candles")
    valid_quote = isinstance(q, dict) and bool(q.get("date"))
    valid_candles = isinstance(candles, dict) and isinstance(candles.get("candles"), list)
    return (LiveResult(q if valid_quote else None,
                       payload.get("quote_message") or (None if valid_quote else "玉山個股報價暫不可用")),
            LiveResult(candles if valid_candles else None,
                       payload.get("candles_message") or (None if valid_candles else "玉山分鐘資料暫不可用")))


def fetch_live_quote(ticker, base_url=None):
    return fetch_live_snapshot(ticker, base_url)[0]


def fetch_intraday_candles(ticker, base_url=None):
    return fetch_live_snapshot(ticker, base_url)[1]


def fetch_health(base_url=None):
    result = _get("/api/health", base_url)
    if result.ok and result.data.get("service") != "esun":
        return LiveResult(None, "行情服務不是 esun，請確認服務網址並重啟玉山看盤")
    return result


# 連線燈號來自 esun，offline 表示本機服務尚未啟動。
CONNECTION_LEVELS = ("ok", "stale", "error", "starting", "replay", "offline")


def describe_connection(result):
    """把 fetch_health()（或帶 "connection" 欄位的 fetch_live_quote()）結果整理成
    (level, 簡短文字, 詳細說明)，給狀態列／個股視窗顯示。"""
    if not result.ok:
        if result.message == OFFLINE_MESSAGE:
            return ("offline", "玉山看盤程式未啟動",
                    "到「設定」頁按「登入連線」。會打開終端機啟動玉山看盤程式；"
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


def login_launch_plan(root=None):
    """設定頁與即時看盤共用相同的 esun 啟動檢查與指令。"""
    from tradingnote_esun_board import board_launch_plan
    return board_launch_plan(root)


def terminal_argv(command):
    """把登入指令包成「打開前景終端機」的系統呼叫。只有 macOS：Keychain 授權視窗需要前景程式。"""
    if sys.platform != "darwin":
        raise OSError("登入連線目前只在 macOS 打開終端機。請改在終端機執行玉山看盤程式的 main.py。")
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
    if hhmmss is None or hhmmss == "":
        return "—"
    text = str(hhmmss).zfill(6)
    if len(text) != 6 or not text.isdigit() or int(text[:2]) > 23 or int(text[2:4]) > 59:
        return "—"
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
