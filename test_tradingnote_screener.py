import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

import tradingnote_chips as chips
import tradingnote_history as history
import tradingnote_screener as screener


def price_days():
    days = []
    day = date(2026, 9, 21)
    while len(days) < screener.MA_YEAR_DAYS:
        if day.weekday() < 5:
            days.append(day.isoformat())
        day -= timedelta(days=1)
    return days[::-1]


class RuleTests(unittest.TestCase):
    def test_mfi_all_up_is_100_and_needs_enough_data(self):
        closes = list(range(1, 17))
        self.assertEqual(screener.calculate_mfi(closes, [10.0] * 16), 100.0)
        self.assertIsNone(screener.calculate_mfi(closes[:10], [10.0] * 10))

    def test_mfi_balanced(self):
        closes = [10, 11, 10, 11, 10, 11, 10, 11, 10, 11, 10, 11, 10, 11, 10]
        self.assertAlmostEqual(screener.calculate_mfi(closes, [1.0] * 15), 100 * 7 / 14)

    def test_holder_window_uses_calendar_gap(self):
        ok = ["2026-09-25", "2026-10-02", "2026-10-09"]
        base, latest, trail, problem = screener.holder_window(ok, "2026-10-14")
        self.assertEqual((base, latest, trail, problem), ("2026-09-25", "2026-10-09", ok, None))
        # 漏掉 10-02 時，不能拿更早的 09-18（21 天前）當兩週前
        missing = ["2026-09-18", "2026-10-09"]
        self.assertIsNone(screener.holder_window(missing, "2026-10-14")[0])
        self.assertIsNotNone(screener.holder_window(missing, "2026-10-14")[3])

    def test_holder_window_stale(self):
        _, latest, _, problem = screener.holder_window(
            ["2026-09-04", "2026-09-11", "2026-09-18"], "2026-10-14")
        self.assertIsNone(latest)
        self.assertIn("已", problem)

    def test_margin_down_days(self):
        self.assertEqual(screener._margin_down_days([10, 9, 8, 7]), 3)
        self.assertEqual(screener._margin_down_days([10, 12, 8, 7]), 2)
        self.assertEqual(screener._margin_down_days([10, 11]), 0)

    def test_rules_require_all_and_none_fails(self):
        good = {"big_delta": 0.5, "margin_down_days": 3, "volume_ratio": 1.2, "mfi": 60.0,
                "ma5_up": True, "ma_month": 110.0, "ma_year": 100.0, "close": 120.0, "ticker": "1111"}
        down = dict(good, ma5_up=False, ticker="2222")
        missing = dict(good, ma5_up=None, ticker="3333")
        bearish = dict(good, ma_month=99.0, ticker="4444")
        equal = dict(good, ma_month=100.0, ticker="5555")
        no_year = dict(good, ma_year=None, ticker="6666")
        below_month = dict(good, close=109.0, ticker="7777")
        equal_month = dict(good, close=110.0, ticker="8888")
        no_close = dict(good, close=None, ticker="9999")
        no_month = dict(good, ma_month=None, ticker="1212")
        matched, counts = screener.apply_rules(
            {m["ticker"]: m for m in (good, down, missing, bearish, equal, no_year,
                                      below_month, equal_month, no_close, no_month)})
        self.assertEqual([m["ticker"] for m in matched], ["1111"])
        self.assertEqual(counts, {"ma5_up": 8, "volume_ratio": 10, "ma_month_year_bullish": 6,
                                  "close_above_ma_month": 6})

    def test_saved_run_with_old_conditions_needs_refresh(self):
        old = {"rule_counts": {"ma5_up": 5, "volume_ratio": 3, "ma_month_year_bullish": 2}}
        new = {"rule_counts": {**old["rule_counts"], "close_above_ma_month": 3}}
        self.assertFalse(screener.has_current_rules(None))
        self.assertFalse(screener.has_current_rules(old))
        self.assertTrue(screener.has_current_rules(new))


class PipelineTests(unittest.TestCase):
    def test_long_history_does_not_extend_existing_short_term_rules(self):
        with tempfile.TemporaryDirectory() as d:
            db = Path(d) / "h.db"
            days = price_days()
            prices = []
            for i, day in enumerate(days):
                prices.append((day, "5000", "TPEX", "x", 10.0, 0.0, 1000, 1e4))
                # 長期有報價，最近 20 個交易日卻只有篩選日才有成交。
                if i < len(days) - 20 or i == len(days) - 1:
                    prices.append((day, "2330", "TWSE", "台積電", 100.0 + i, 0.0, 5000, 1e6))
            history.upsert_daily_prices(db, prices)
            chips._connect(db).close()
            directory = {"2330": {"name": "台積電", "industry": "半導體業", "market": "TWSE"}}
            metrics, _ = screener.compute_metrics(db, days[-1], directory=directory)
            row = metrics["2330"]
            self.assertGreater(row["ma_month"], row["ma_year"])
            self.assertIsNone(row["ma5_up"])
            self.assertIsNone(row["volume_ratio"])
            self.assertIsNone(row["mfi"])
            self.assertEqual(screener.apply_rules(metrics)[0], [])

    @patch.object(screener, "MIN_PRICE_ROWS", 2)
    def test_run_screen_end_to_end(self):
        with tempfile.TemporaryDirectory() as d:
            db = Path(d) / "h.db"
            days = price_days()
            prices = []
            for i, day in enumerate(days):
                for market, base in (("TWSE", 1000), ("TPEX", 5000)):
                    # 補足兩個市場的筆數門檻用的假股票
                    for k in range(screener.MIN_PRICE_ROWS):
                        prices.append((day, f"{base + k}", market, "x", 10.0 + i * 0.1, 0.0, 1000, 1e4))
                # 2330 月線高於年線，今日放量
                prices.append((day, "2330", "TWSE", "台積電", 100.0 + i * 0.5, 0.0,
                               5000 if i == len(days) - 1 else 1000, 1e6))
                volume = 5000 if i == len(days) - 1 else 1000
                # 2317 短期反彈但月線仍低於年線；2454 兩線相等；2303 少一個交易日。
                prices.append((day, "2317", "TWSE", "鴻海", 200.0 if i < 220 else 100.0 + i - 220,
                               0.0, volume, 1e6))
                # 5.18 的兩個平均值可能有浮點末位誤差，仍須視為相等。
                prices.append((day, "2454", "TWSE", "聯發科", 5.18, 0.0, volume, 1e6))
                if i:
                    prices.append((day, "2303", "TWSE", "聯電", 100.0 + i * 0.5, 0.0, volume, 1e6))
                # 2324 的前三項條件通過，但當日收盤價仍低於月線。
                below_month_close = 100.0 if i < 220 else 200.0
                if i >= 234:
                    below_month_close = 150.0 + (i - 234) * 4
                prices.append((day, "2324", "TWSE", "仁寶", below_month_close, 0.0, volume, 1e6))
            history.upsert_daily_prices(db, prices)
            conn = chips._connect(db)
            for day in days[-4:]:
                for market in ("TWSE", "TPEX"):
                    conn.execute("INSERT INTO daily_margin VALUES (?,?,?,0,0,0,?,0,0,0,0,0)",
                                 (day, "2330" if market == "TWSE" else "5000", market,
                                  {days[-4]: 100, days[-3]: 90, days[-2]: 80, days[-1]: 70}[day]))
            for date, pct in (("2026-09-06", 50.0), ("2026-09-13", 50.5), ("2026-09-20", 51.0)):
                conn.execute("INSERT INTO tdcc_holders VALUES (?,?,?,?,?,?)", (date, "2330", 15, 1, 1, pct))
            conn.commit()
            conn.close()
            directory = {ticker: {"name": name, "industry": "半導體業", "market": "TWSE"}
                         for ticker, name in (("2330", "台積電"), ("2317", "鴻海"),
                                              ("2454", "聯發科"), ("2303", "聯電"), ("2324", "仁寶"))}
            result = screener.run_screen(db, directory=directory)
            self.assertEqual(result["date"], days[-1])
            self.assertEqual(result["universe"], 5)
            self.assertEqual([r["ticker"] for r in result["rows"]], ["2330"])
            row = result["rows"][0]
            self.assertAlmostEqual(row["ma_month"], 214.75)
            self.assertAlmostEqual(row["ma_year"], 159.75)
            self.assertEqual(result["rule_counts"]["ma_month_year_bullish"], 2)
            self.assertEqual(result["rule_counts"]["close_above_ma_month"], 3)
            metrics, _ = screener.compute_metrics(db, days[-1], directory=directory)
            self.assertTrue(all(rule.test(metrics["2324"]) for rule in screener.RULES[:-1]))
            self.assertLess(metrics["2324"]["close"], metrics["2324"]["ma_month"])
            self.assertTrue(any("1 檔因歷史報價不足" in warning for warning in result["warnings"]))
            # 回測較早的日期時不能使用隔日資料湊足年線。
            earlier, _ = screener.compute_metrics(db, days[-2], directory=directory)
            self.assertIsNone(earlier["2330"]["ma_year"])
            self.assertAlmostEqual(row["big_delta"], 1.0)
            self.assertEqual(row["margin_down_days"], 3)
            self.assertAlmostEqual(row["volume_ratio"], 5.0)
            self.assertEqual(len(row["big_trail"]), 3)
            self.assertEqual(screener.run_dates(db), [days[-1]])
            loaded = screener.load_run(db, days[-1])
            self.assertEqual(loaded["matched"], 1)
            self.assertTrue(screener.has_current_rules(loaded))
            self.assertEqual(loaded["rule_counts"]["ma_month_year_bullish"], 2)
            self.assertEqual(loaded["rule_counts"]["close_above_ma_month"], 3)
            self.assertEqual(loaded["rows"][0]["industry"], "半導體業")
            self.assertEqual([p for _d, p in loaded["rows"][0]["big_trail"]], [50.0, 50.5, 51.0])

    @patch.object(screener, "MIN_PRICE_ROWS", 2)
    def test_run_screen_does_not_require_margin_data(self):
        """最新一天沒有融資融券資料（例如尚未公布）時，screen_dates／run_screen 仍要能選到那一天。"""
        with tempfile.TemporaryDirectory() as d:
            db = Path(d) / "h.db"
            days = price_days()
            prices = []
            for i, day in enumerate(days):
                for market, base in (("TWSE", 1000), ("TPEX", 5000)):
                    for k in range(screener.MIN_PRICE_ROWS):
                        prices.append((day, f"{base + k}", market, "x", 10.0 + i * 0.1, 0.0, 1000, 1e4))
                prices.append((day, "2330", "TWSE", "台積電", 100.0 + i * 0.5, 0.0,
                               5000 if i == len(days) - 1 else 1000, 1e6))
            history.upsert_daily_prices(db, prices)
            # 刻意不寫入任何 daily_margin 資料。
            for date, pct in (("2026-09-06", 50.0), ("2026-09-13", 50.5), ("2026-09-20", 51.0)):
                conn = chips._connect(db)
                conn.execute("INSERT INTO tdcc_holders VALUES (?,?,?,?,?,?)", (date, "2330", 15, 1, 1, pct))
                conn.commit()
                conn.close()
            directory = {"2330": {"name": "台積電", "industry": "半導體業", "market": "TWSE"}}
            self.assertEqual(screener.screen_dates(db)[-1], days[-1])
            result = screener.run_screen(db, directory=directory)
            self.assertEqual(result["date"], days[-1])
            row = result["rows"][0]
            self.assertIsNone(row["margin_down_days"])
            self.assertIsNone(row["margin_change_pct"])


if __name__ == "__main__":
    unittest.main()
