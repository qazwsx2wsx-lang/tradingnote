"""興櫃漲跌與查詢。不進上市上櫃行情快照，也不進產業名冊。

現價用最後成交價，沒有成交就用成交均價。漲跌是這個價格減前一日均價，
不是上市櫃的收盤對收盤。公司名單抓不到時仍用行情列的名稱。

估算市值＝（實收資本額 ÷ 普通股面額 − 特別股股數）× 現價。
面額寫「無面額」、或扣完特別股沒有正股數時不估。
"""

import re
from dataclasses import dataclass

from tradingnote_api_config import ESB_COMPANY_URL, ESB_QUOTES_URL
from tradingnote_http import PriceFetchError, http_get_json, to_float, to_int


@dataclass(frozen=True)
class EsbQuote:
    ticker: str
    name: str
    price: float | None
    change: float | None
    change_pct: float | None
    high: float | None
    low: float | None
    average: float | None
    previous_average: float | None
    volume: int | None
    date: str
    market_cap: float | None = None


SORT_BY_CHANGE = "change_pct"
SORT_BY_MARKET_CAP = "market_cap"
_PAR_VALUE = re.compile(r"(\d+(?:\.\d+)?)")


def _roc_to_iso(roc_date):
    roc_date = str(roc_date or "").strip()
    if len(roc_date) < 6:
        return ""
    year = int(roc_date[:-4]) + 1911
    return f"{year:04d}-{roc_date[-4:-2]}-{roc_date[-2:]}"


def _par_value(text):
    text = str(text or "").strip()
    if not text or "無面額" in text:
        return None
    match = _PAR_VALUE.search(text)
    if match is None:
        return None
    value = float(match.group(1))
    return value or None


def estimate_market_cap(price, capital, par, preferred_shares=0):
    """現價乘上由實收資本額換算的普通股股數。缺面額或股數不是正數就回 None。"""
    if price is None or capital is None or par is None or par <= 0:
        return None
    shares = capital / par - (preferred_shares or 0)
    if shares <= 0:
        return None
    return price * shares


def _quote_from_row(rec, company=None):
    code = (rec.get("SecuritiesCompanyCode") or "").strip()
    if not code:
        return None
    latest = to_float(rec.get("LatestPrice"))
    average = to_float(rec.get("Average"))
    previous = to_float(rec.get("PreviousAveragePrice"))
    price = latest if latest is not None else average
    change = None if price is None or previous is None else price - previous
    change_pct = None if change is None or not previous else change / previous * 100
    company = company or {}
    label = (company.get("name") or rec.get("CompanyName") or "").strip() or code
    return EsbQuote(
        ticker=code,
        name=label,
        price=price,
        change=change,
        change_pct=change_pct,
        high=to_float(rec.get("Highest")),
        low=to_float(rec.get("Lowest")),
        average=average,
        previous_average=previous,
        volume=to_int(rec.get("TransactionVolume")),
        date=_roc_to_iso(rec.get("Date", "")),
        market_cap=estimate_market_cap(
            price, company.get("capital"), company.get("par"), company.get("preferred") or 0
        ),
    )


def _companies(company_rows):
    profiles = {}
    for rec in company_rows or []:
        code = (rec.get("SecuritiesCompanyCode") or "").strip()
        if not code:
            continue
        profiles[code] = {
            "name": (rec.get("CompanyAbbreviation") or rec.get("CompanyName") or "").strip(),
            "capital": to_float(rec.get("Paidin.Capital.NTDollars")),
            "par": _par_value(rec.get("ParValueOfCommonStock")),
            "preferred": to_float(rec.get("PreferredStock.shares")) or 0,
        }
    return profiles


def sort_esb(board, mode=SORT_BY_CHANGE, descending=None):
    """沒有該欄數值的排在最後。數字預設由大到小，名稱與代號預設由小到大。

    同值再以代號由小到大固定次序。descending 省略時用上面的預設方向。
    """
    text_mode = mode in ("name", "ticker")
    if descending is None:
        descending = not text_mode

    def key(quote):
        value = getattr(quote, mode, None)
        if text_mode:
            text = (value or "").lower()
            missing = not text
            ranked = tuple(-ord(ch) for ch in text) if descending else text
            return (missing, ranked, quote.ticker)
        missing = value is None
        number = 0 if value is None else value
        ranked = -number if descending else number
        return (missing, ranked, quote.ticker)

    return tuple(sorted(board, key=key))


def build_esb_board(quote_rows, company_rows=None):
    """合併行情與公司名單。預設依漲跌幅由大到小。"""
    companies = _companies(company_rows)
    board = {}
    for rec in quote_rows or []:
        code = (rec.get("SecuritiesCompanyCode") or "").strip()
        quote = _quote_from_row(rec, companies.get(code))
        if quote is not None:
            board[quote.ticker] = quote
    for code, company in companies.items():
        if code not in board:
            board[code] = EsbQuote(
                ticker=code,
                name=company["name"] or code,
                price=None,
                change=None,
                change_pct=None,
                high=None,
                low=None,
                average=None,
                previous_average=None,
                volume=None,
                date="",
                market_cap=None,
            )
    return sort_esb(board.values())


def search_esb(board, keyword):
    text = (keyword or "").strip().lower()
    if not text:
        return list(board)
    return [quote for quote in board if text in quote.ticker.lower() or text in quote.name.lower()]


def fetch_esb_board():
    """行情失敗就拋出。公司名單失敗時只留行情列，查詢仍可用。"""
    quote_rows = http_get_json(ESB_QUOTES_URL)
    try:
        company_rows = http_get_json(ESB_COMPANY_URL)
    except PriceFetchError:
        company_rows = []
    return build_esb_board(quote_rows, company_rows)
