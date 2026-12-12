"""盤中資料：向本機「盤中選股」程式（../intraday-screener，預設 http://127.0.0.1:8010）要
單檔即時報價與分時 K 線，給個股視窗的線圖用。

TradingNote 自己不登入玉山、不碰密碼：登入與抓快照都由盤中選股程式負責。那支程式沒開時，
這裡的查詢回傳「未連線」，畫面照舊只顯示日線，不報錯。

盤中選股程式回傳的格式（成交量單位已換成「股」，跟 daily_prices 一致）：
  GET /api/quote/{ticker}   {"date", "time"(HHMMSS), "session", "open", "high", "low", "last",
                             "prev_close", "change_pct", "volume_shares", ...}
  GET /api/candles/{ticker} {"date", "prev_close", "candles": [{"time"(HH:MM), "open", "high",
                             "low", "close", "volume_shares"}]}
"""

import json
from dataclasses import dataclass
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
