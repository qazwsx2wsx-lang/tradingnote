"""量價法人選股：量增、收盤站上 10 日線、三大法人至少一家連日買超。

跟 tradingnote_screener.py 的「每日選股」分開，條件與結果表都在這裡。
價格讀 daily_prices，法人讀 daily_institutional（沒有該日列就當淨額 0，連續天數會中斷）。
只篩產業對照表裡的四碼個股。

參數（要調整就改這裡）：
  VOLUME_RATIO_DAYS / VOLUME_RATIO_MIN   今日量 ÷ 前 N 日均量，要大於這個值
  MA_DAYS                                收盤要高於這幾日收盤均價
  MIN_STREAK                             外資／投信／自營至少一家連續買超幾天（連日＝至少 2）
  STRONG_*                               「較明顯」的加嚴門檻，只影響畫面篩選，不影響入選
"""

import json
import sqlite3
from datetime import datetime
from pathlib import Path

import tradingnote_history as history
import tradingnote_screener as screener

VOLUME_RATIO_DAYS = 5
VOLUME_RATIO_MIN = 1.0
MA_DAYS = 10
MIN_STREAK = 2
LOOKBACK_DAYS = 60
STRONG_VOLUME_RATIO = 1.5
STRONG_MA_DIST_PCT = 1.0
STRONG_STREAK = 3

INVESTORS = (
    ("foreign", "外資"),
    ("trust", "投信"),
    ("dealer", "自營"),
)


def _connect(db_path):
    p = Path(db_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(p, timeout=30)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS momentum_results (
            date TEXT NOT NULL,
            ticker TEXT NOT NULL,
            name TEXT,
            industry TEXT,
            market TEXT,
            close REAL,
            change_pct REAL,
            volume_ratio REAL,
            ma_dist_pct REAL,
            foreign_streak INTEGER NOT NULL,
            trust_streak INTEGER NOT NULL,
            dealer_streak INTEGER NOT NULL,
            foreign_shares INTEGER NOT NULL,
            trust_shares INTEGER NOT NULL,
            dealer_shares INTEGER NOT NULL,
            PRIMARY KEY (date, ticker)
        );
        CREATE TABLE IF NOT EXISTS momentum_runs (
            date TEXT PRIMARY KEY,
            universe INTEGER NOT NULL,
            matched INTEGER NOT NULL,
            rule_counts TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        """
    )
    return conn


def buy_streak(values):
    """從最新一天往回，淨買超（> 0）連續幾天。最新一天不是買超就回 0。"""
    if not values or values[-1] <= 0:
        return 0
    count = 0
    for value in reversed(values):
        if value <= 0:
            break
        count += 1
    return count


def is_strong(row):
    """量比、離均線、連買天數都達到加嚴門檻。"""
    streaks = (row["foreign_streak"], row["trust_streak"], row["dealer_streak"])
    return (
        row.get("volume_ratio") is not None
        and row["volume_ratio"] >= STRONG_VOLUME_RATIO
        and row.get("ma_dist_pct") is not None
        and row["ma_dist_pct"] >= STRONG_MA_DIST_PCT
        and max(streaks) >= STRONG_STREAK
    )


def streak_text(row):
    parts = [f"{label} {row[key + '_streak']} 日"
             for key, label in INVESTORS if row[key + "_streak"] >= MIN_STREAK]
    return "、".join(parts)


def shares_text(row):
    """連買那一方在篩選日的淨買超，單位是張。"""
    parts = []
    for key, label in INVESTORS:
        if row[key + "_streak"] >= MIN_STREAK:
            parts.append(f"{label} {row[key + '_shares'] / 1000:+.1f}")
    return "、".join(parts)


def compute(db_path, as_of, directory=None):
    """回傳 (入選列, rule_counts, universe)。母體是 as_of 當天有收盤價的四碼個股。"""
    directory = directory if directory is not None else history.get_industry_directory(
        db_path, max_age_days=10 ** 6)
    dates = [d for d in screener.screen_dates(db_path) if d <= as_of][-LOOKBACK_DAYS:]
    empty = {"volume": 0, "ma10": 0, "streak": 0}
    if as_of not in dates:
        return [], empty, 0
    conn = history._connect(db_path)
    try:
        prices = {}
        for date, ticker, close, change, volume in conn.execute(
                "SELECT date, ticker, close, change_pct, volume FROM daily_prices "
                "WHERE date >= ? AND date <= ?", (dates[0], as_of)):
            if ticker in directory and close is not None:
                prices[(date, ticker)] = (close, change, volume)
    finally:
        conn.close()

    conn = _connect(db_path)
    try:
        inst = {}
        for date, ticker, foreign, trust, dealer in conn.execute(
                "SELECT date, ticker, foreign_net_shares, trust_net_shares, dealer_net_shares "
                "FROM daily_institutional WHERE date >= ? AND date <= ?", (dates[0], as_of)):
            if ticker in directory:
                inst[(date, ticker)] = (foreign or 0, trust or 0, dealer or 0)
    finally:
        conn.close()

    matched = []
    counts = {"volume": 0, "ma10": 0, "streak": 0}
    universe = 0
    ma_dates = dates[-MA_DAYS:]
    vol_dates = dates[-(VOLUME_RATIO_DAYS + 1):-1]
    for ticker, info in directory.items():
        if not (len(ticker) == 4 and ticker.isdigit()):
            continue
        today = prices.get((as_of, ticker))
        if today is None:
            continue
        universe += 1
        closes = [prices[(d, ticker)][0] for d in ma_dates if (d, ticker) in prices]
        ma_dist = None
        if len(closes) == MA_DAYS:
            average = sum(closes) / MA_DAYS
            if average:
                ma_dist = (closes[-1] / average - 1) * 100
        prev = []
        for d in vol_dates:
            row = prices.get((d, ticker))
            if row is None or row[2] is None:
                prev = []
                break
            prev.append(row[2])
        volume_ratio = None
        if len(prev) == VOLUME_RATIO_DAYS and today[2] is not None and sum(prev) > 0:
            volume_ratio = today[2] / (sum(prev) / VOLUME_RATIO_DAYS)
        series = [inst.get((d, ticker), (0, 0, 0)) for d in dates]
        streaks = tuple(buy_streak([day[i] for day in series]) for i in range(3))
        shares = inst.get((as_of, ticker), (0, 0, 0))
        above = ma_dist is not None and ma_dist > 0
        volume_up = volume_ratio is not None and volume_ratio > VOLUME_RATIO_MIN
        buying = max(streaks) >= MIN_STREAK
        counts["volume"] += volume_up
        counts["ma10"] += above
        counts["streak"] += buying
        if not (volume_up and above and buying):
            continue
        matched.append({
            "ticker": ticker,
            "name": info.get("name"),
            "industry": info.get("industry"),
            "market": info.get("market"),
            "close": today[0],
            "change_pct": today[1],
            "volume_ratio": volume_ratio,
            "ma_dist_pct": ma_dist,
            "foreign_streak": streaks[0],
            "trust_streak": streaks[1],
            "dealer_streak": streaks[2],
            "foreign_shares": shares[0],
            "trust_shares": shares[1],
            "dealer_shares": shares[2],
        })
    matched.sort(key=lambda row: (-(row["volume_ratio"] or 0), row["ticker"]))
    return matched, counts, universe


def run_screen(db_path, as_of=None, directory=None):
    """篩最新一個完整交易日（或指定 as_of）並覆蓋該日結果。沒有可篩的日子回傳 None。"""
    dates = screener.screen_dates(db_path)
    if as_of is None:
        as_of = dates[-1] if dates else None
    if as_of is None or as_of not in dates:
        return None
    rows, counts, universe = compute(db_path, as_of, directory)
    conn = _connect(db_path)
    try:
        conn.execute("DELETE FROM momentum_results WHERE date = ?", (as_of,))
        conn.executemany(
            "INSERT INTO momentum_results VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            [(as_of, m["ticker"], m["name"], m["industry"], m["market"], m["close"], m["change_pct"],
              m["volume_ratio"], m["ma_dist_pct"], m["foreign_streak"], m["trust_streak"],
              m["dealer_streak"], m["foreign_shares"], m["trust_shares"], m["dealer_shares"])
             for m in rows])
        conn.execute(
            "INSERT OR REPLACE INTO momentum_runs VALUES (?,?,?,?,?)",
            (as_of, universe, len(rows), json.dumps(counts),
             datetime.now().isoformat(timespec="seconds")))
        conn.commit()
    finally:
        conn.close()
    return {"date": as_of, "universe": universe, "matched": len(rows),
            "rule_counts": counts, "rows": rows}


def run_dates(db_path):
    """已存的篩選日期（新到舊）。"""
    conn = _connect(db_path)
    try:
        return [r[0] for r in conn.execute("SELECT date FROM momentum_runs ORDER BY date DESC")]
    finally:
        conn.close()


def load_run(db_path, date):
    """讀回某天已存的結果（格式同 run_screen）；沒有回傳 None。"""
    conn = _connect(db_path)
    try:
        run = conn.execute(
            "SELECT universe, matched, rule_counts FROM momentum_runs WHERE date = ?",
            (date,)).fetchone()
        if run is None:
            return None
        conn.row_factory = sqlite3.Row
        rows = [dict(r) for r in conn.execute(
            "SELECT * FROM momentum_results WHERE date = ? ORDER BY volume_ratio DESC, ticker",
            (date,))]
    finally:
        conn.close()
    for row in rows:
        row.pop("date", None)
    return {"date": date, "universe": run[0], "matched": run[1],
            "rule_counts": json.loads(run[2]), "rows": rows}
