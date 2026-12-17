"""興櫃漲跌與查詢獨立於上市上櫃行情和產業名冊。"""

import json
import os
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import tradingnote_history as history
from tradingnote_api_config import ESB_MARKET
from tradingnote_core import get_market_snapshot
from tradingnote_esb import SORT_BY_MARKET_CAP, build_esb_board, fetch_esb_board, search_esb, sort_esb
from tradingnote_finmind import fetch_valuation
from tradingnote_http import PriceFetchError


class EsbBoardTests(unittest.TestCase):
    def test_change_uses_previous_average_and_sorts_by_percent(self):
        quotes = [
            {
                "Date": "1151215",
                "SecuritiesCompanyCode": "1260",
                "CompanyName": "行情名",
                "PreviousAveragePrice": "20",
                "Average": "21",
                "LatestPrice": "22",
                "Highest": "23",
                "Lowest": "19",
                "TransactionVolume": "3000",
            },
            {
                "Date": "1151215",
                "SecuritiesCompanyCode": "2222",
                "CompanyName": "大跌",
                "PreviousAveragePrice": "10",
                "LatestPrice": "8",
                "TransactionVolume": "100",
            },
            {"SecuritiesCompanyCode": " "},
        ]
        companies = [
            {"SecuritiesCompanyCode": "1260", "CompanyAbbreviation": "富味鄉"},
            {"SecuritiesCompanyCode": "3333", "CompanyAbbreviation": "還沒成交"},
        ]
        board = build_esb_board(quotes, companies)
        self.assertEqual([quote.ticker for quote in board], ["1260", "2222", "3333"])
        first = board[0]
        self.assertEqual(first.name, "富味鄉")
        self.assertEqual(first.price, 22)
        self.assertEqual(first.change, 2)
        self.assertEqual(first.change_pct, 10)
        self.assertEqual(first.date, "2026-12-15")
        self.assertIsNone(board[2].price)
        matched = search_esb(board, "富味")
        self.assertEqual([quote.ticker for quote in matched], ["1260"])

    def test_blank_latest_uses_average_and_company_failure_keeps_quotes(self):
        quotes = [{
            "Date": "1151215",
            "SecuritiesCompanyCode": "1260",
            "CompanyName": "富味鄉",
            "PreviousAveragePrice": "",
            "Average": "30.2",
            "LatestPrice": "",
        }]
        quote = build_esb_board(quotes)[0]
        self.assertEqual(quote.price, 30.2)
        self.assertIsNone(quote.change)

        def fake(url):
            if url.endswith("tpex_esb_latest_statistics"):
                return quotes
            raise PriceFetchError("公司名單中斷")

        with patch("tradingnote_esb.http_get_json", side_effect=fake):
            board = fetch_esb_board()
        self.assertEqual(board[0].name, "富味鄉")

    def test_market_cap_uses_paid_in_capital_and_can_sort(self):
        quotes = [
            {"SecuritiesCompanyCode": "1111", "CompanyName": "小", "PreviousAveragePrice": "10", "LatestPrice": "20"},
            {"SecuritiesCompanyCode": "2222", "CompanyName": "大", "PreviousAveragePrice": "10", "LatestPrice": "11"},
            {"SecuritiesCompanyCode": "3333", "CompanyName": "無面額股", "PreviousAveragePrice": "10", "LatestPrice": "50"},
        ]
        companies = [
            {"SecuritiesCompanyCode": "1111", "CompanyAbbreviation": "小", "Paidin.Capital.NTDollars": "1000", "ParValueOfCommonStock": "新台幣 10.0000元", "PreferredStock.shares": "20"},
            {"SecuritiesCompanyCode": "2222", "CompanyAbbreviation": "大", "Paidin.Capital.NTDollars": "10000", "ParValueOfCommonStock": "新台幣 10.0000元"},
            {"SecuritiesCompanyCode": "3333", "CompanyAbbreviation": "無面額股", "Paidin.Capital.NTDollars": "999999", "ParValueOfCommonStock": "無面額"},
        ]
        board = build_esb_board(quotes, companies)
        by_ticker = {quote.ticker: quote for quote in board}
        self.assertEqual(by_ticker["1111"].market_cap, 20 * (1000 / 10 - 20))
        self.assertEqual(by_ticker["2222"].market_cap, 11 * (10000 / 10))
        self.assertIsNone(by_ticker["3333"].market_cap)
        ranked = sort_esb(board, SORT_BY_MARKET_CAP)
        self.assertEqual([quote.ticker for quote in ranked], ["2222", "1111", "3333"])


class SeparationTests(unittest.TestCase):
    def test_cached_snapshot_drops_emerging_rows(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        cache = Path(tmp.name) / "cache.json"
        cache.write_text(json.dumps({
            "fetched_at": datetime.now().isoformat(),
            "prices": {
                "2330": {
                    "ticker": "2330", "name": "台積電", "open": 1, "high": 1, "low": 1,
                    "close": 100, "change": 1, "volume": 1, "date": "2026-12-15",
                    "market": "TWSE", "trading_value": 1,
                },
                "1260": {
                    "ticker": "1260", "name": "富味鄉", "open": None, "high": None, "low": None,
                    "close": 30, "change": 1, "volume": 1, "date": "2026-12-15",
                    "market": "ESB", "trading_value": None,
                },
            },
        }), encoding="utf-8")
        with patch("tradingnote_core.fetch_twse_all") as fetch:
            snapshot = get_market_snapshot(cache, force_refresh=False)
        fetch.assert_not_called()
        self.assertEqual(set(snapshot), {"2330"})

    def test_fresh_directory_deletes_stored_emerging_rows(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        db = Path(tmp.name) / "history.db"
        conn = history._connect(db)
        conn.executemany(
            "INSERT INTO industry_map (ticker, name, industry, market, updated_at) VALUES (?, ?, ?, ?, ?)",
            [
                ("2330", "台積電", "半導體業", "TWSE", "2026-12-15T00:00:00"),
                ("1260", "富味鄉", "興櫃", ESB_MARKET, "2026-12-15T00:00:00"),
            ],
        )
        conn.commit()
        conn.close()
        with patch("tradingnote_history.http_get_json") as fetch:
            directory = history.get_industry_directory(db)
        fetch.assert_not_called()
        self.assertEqual(set(directory), {"2330"})
        conn = history._connect(db)
        left = conn.execute("SELECT ticker FROM industry_map").fetchall()
        conn.close()
        self.assertEqual(left, [("2330",)])

    def test_valuation_does_not_call_finmind(self):
        with patch("tradingnote_finmind._fetch_dataset") as fetch:
            self.assertIsNone(fetch_valuation("1260", "token", market=ESB_MARKET))
        fetch.assert_not_called()


class EsbPageTests(unittest.TestCase):
    def test_search_filters_without_loading_quotes(self):
        from PySide6 import QtWidgets

        from ui.pages.esb_page import EsbPage

        app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
        page = EsbPage(autoload=False)
        page.set_board(build_esb_board(
            [
                {"SecuritiesCompanyCode": "1260", "CompanyName": "富味鄉", "PreviousAveragePrice": "20", "LatestPrice": "22"},
                {"SecuritiesCompanyCode": "2222", "CompanyName": "大跌", "PreviousAveragePrice": "10", "LatestPrice": "8"},
            ]
        ))
        self.assertEqual(page.tree.topLevelItemCount(), 2)
        self.assertEqual(page.tree.topLevelItem(0).text(1), "1260")
        page._filter_timer.stop()
        page._render("大跌")
        app.processEvents()
        self.assertEqual(page.tree.topLevelItemCount(), 1)
        self.assertEqual(page.tree.topLevelItem(0).text(1), "2222")
        self.assertIn("-20.00%", page.tree.topLevelItem(0).text(4))

    def test_header_click_sorts_by_that_column_and_toggles(self):
        from PySide6 import QtWidgets

        from ui.pages.esb_page import EsbPage

        app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
        page = EsbPage(autoload=False)
        page.set_board(build_esb_board(
            [
                {"SecuritiesCompanyCode": "1111", "PreviousAveragePrice": "10", "LatestPrice": "20"},
                {"SecuritiesCompanyCode": "2222", "PreviousAveragePrice": "10", "LatestPrice": "11"},
            ],
            [
                {"SecuritiesCompanyCode": "1111", "CompanyAbbreviation": "小", "Paidin.Capital.NTDollars": "100000000", "ParValueOfCommonStock": "10"},
                {"SecuritiesCompanyCode": "2222", "CompanyAbbreviation": "大", "Paidin.Capital.NTDollars": "1000000000", "ParValueOfCommonStock": "10"},
            ],
        ))
        self.assertEqual(page.tree.topLevelItem(0).text(1), "1111")
        page.tree.header().sectionClicked.emit(5)
        app.processEvents()
        self.assertEqual(page.tree.topLevelItem(0).text(1), "2222")
        self.assertIn("億", page.tree.topLevelItem(0).text(5))
        page.tree.header().sectionClicked.emit(5)
        app.processEvents()
        self.assertEqual(page.tree.topLevelItem(0).text(1), "1111")
        page.tree.header().sectionClicked.emit(1)
        app.processEvents()
        self.assertEqual(page.tree.topLevelItem(0).text(1), "1111")
        self.assertEqual(page.tree.topLevelItem(1).text(1), "2222")
