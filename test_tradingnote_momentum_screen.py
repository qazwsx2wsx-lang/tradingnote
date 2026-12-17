"""量價法人選股：三條件都要過，缺一天法人資料會打斷連買。"""

import tempfile
import unittest
from pathlib import Path

import tradingnote_history as history
import tradingnote_institutional_history as ih
import tradingnote_momentum_screen as momentum
import tradingnote_screener as screener


def _pad_prices(days):
    rows = []
    for day in days:
        for market, base in (("TWSE", 1000), ("TPEX", 5000)):
            for k in range(screener.MIN_PRICE_ROWS):
                rows.append((day, f"{base + k:04d}"[-4:], market, "x", 10.0, 0.0, 1000, 1e4))
    return rows


class StreakTests(unittest.TestCase):
    def test_buy_streak_stops_at_zero_or_sell(self):
        self.assertEqual(momentum.buy_streak([1, 2, 3]), 3)
        self.assertEqual(momentum.buy_streak([5, 0, 4, 3]), 2)
        self.assertEqual(momentum.buy_streak([5, -1]), 0)
        self.assertEqual(momentum.buy_streak([]), 0)

    def test_strong_needs_all_three_tighter_bars(self):
        row = {"volume_ratio": 1.5, "ma_dist_pct": 1.0, "foreign_streak": 3,
               "trust_streak": 0, "dealer_streak": 0}
        self.assertTrue(momentum.is_strong(row))
        self.assertFalse(momentum.is_strong(dict(row, volume_ratio=1.49)))
        self.assertFalse(momentum.is_strong(dict(row, ma_dist_pct=0.9)))
        self.assertFalse(momentum.is_strong(dict(row, foreign_streak=2)))


class ScreenTests(unittest.TestCase):
    def test_requires_volume_ma_and_two_day_buy(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "h.db"
            days = [f"2026-09-{n:02d}" for n in range(1, 13)]
            prices = _pad_prices(days)
            stocks = {
                "2330": "pass",
                "2331": "flat_volume",
                "2332": "one_day_buy",
                "2333": "below_ma",
                "2334": "gap_in_buys",
            }
            for i, day in enumerate(days):
                for ticker, kind in stocks.items():
                    close = (100 + i) if kind != "below_ma" else (200 - i)
                    volume = 5000 if (kind != "flat_volume" and i == len(days) - 1) else 1000
                    prices.append((day, ticker, "TWSE", ticker, float(close), 1.0, volume, 1e6))
            history.upsert_daily_prices(db, prices)

            conn = ih._connect(db)
            for i, day in enumerate(days):
                age = len(days) - 1 - i
                for ticker, kind in stocks.items():
                    if kind == "one_day_buy":
                        foreign = 1000 if age == 0 else 0
                    elif kind == "gap_in_buys":
                        foreign = 1000 if age in (0, 2) else 0
                    else:
                        foreign = 1000 if age < 3 else 0
                    conn.execute(
                        "INSERT INTO daily_institutional VALUES (?,?,?,?,?,?,?)",
                        (day, ticker, "TWSE", ticker, foreign, 0, 0))
            conn.commit()
            conn.close()

            directory = {t: {"name": t, "industry": "半導體業", "market": "TWSE"} for t in stocks}
            result = momentum.run_screen(db, directory=directory)
            self.assertEqual(result["date"], days[-1])
            self.assertEqual(result["universe"], len(stocks))
            self.assertEqual([row["ticker"] for row in result["rows"]], ["2330"])
            row = result["rows"][0]
            self.assertEqual(row["foreign_streak"], 3)
            self.assertGreater(row["volume_ratio"], 1)
            self.assertGreater(row["ma_dist_pct"], 0)
            self.assertEqual(momentum.streak_text(row), "外資 3 日")
            self.assertEqual(momentum.shares_text(row), "外資 +1.0")

            loaded = momentum.load_run(db, days[-1])
            self.assertEqual([r["ticker"] for r in loaded["rows"]], ["2330"])
            self.assertEqual(loaded["rule_counts"], {"volume": 4, "ma10": 4, "streak": 3})
            self.assertEqual(momentum.run_dates(db), [days[-1]])
