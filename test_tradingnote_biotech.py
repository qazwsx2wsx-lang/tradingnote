"""生技醫療類股：只挑官方產業與四條價值鏈，畫面搜尋不開詳細視窗。"""

import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from tradingnote_biotech import BIOTECH_OFFICIAL_INDUSTRY, BIOTECH_VALUE_CHAINS, biotech_groups


def _concept(name, tickers, classification_type):
    return {
        "name": name,
        "classification_type": classification_type,
        "stock_ids": list(tickers),
    }


class BiotechGroupTests(unittest.TestCase):
    def test_picks_official_industry_and_value_chains_only(self):
        concepts = [
            _concept("產業｜生技醫療業", ["1111", "2222"], "official_industry"),
            _concept("產業｜半導體業", ["2330"], "official_industry"),
            _concept("價值鏈｜製藥｜中、西藥製劑", ["2222", "3333"], "official_value_chain"),
            _concept("價值鏈｜醫療器材｜醫療器材研發、設計、製造｜醫療耗材", ["4444"], "official_value_chain"),
            _concept("價值鏈｜食品生技｜原料", ["5555"], "official_value_chain"),
            _concept("價值鏈｜再生醫療｜幹細胞開發", ["6666"], "official_value_chain"),
            _concept("價值鏈｜體驗科技｜垂直應用方案｜醫療", ["7777"], "official_value_chain"),
            _concept("價值鏈｜半導體｜晶圓", ["2330"], "official_value_chain"),
        ]
        groups, universe = biotech_groups(concepts)
        self.assertEqual(list(groups), [BIOTECH_OFFICIAL_INDUSTRY, *BIOTECH_VALUE_CHAINS])
        self.assertEqual(groups["生技醫療業"], frozenset({"1111", "2222"}))
        self.assertEqual(groups["製藥"], frozenset({"2222", "3333"}))
        self.assertEqual(groups["醫療器材"], frozenset({"4444"}))
        self.assertNotIn("7777", universe)
        self.assertNotIn("2330", universe)
        self.assertEqual(universe, frozenset({"1111", "2222", "3333", "4444", "5555", "6666"}))

    def test_skips_empty_chains(self):
        groups, universe = biotech_groups([
            _concept("產業｜生技醫療業", ["1111"], "official_industry"),
        ])
        self.assertEqual(list(groups), ["生技醫療業"])
        self.assertEqual(universe, frozenset({"1111"}))

    def test_empty_concepts(self):
        self.assertEqual(biotech_groups([]), ({}, frozenset()))
        self.assertEqual(biotech_groups(None), ({}, frozenset()))


class BiotechPageTests(unittest.TestCase):
    def test_lists_groups_and_filters_without_opening_detail(self):
        from PySide6 import QtWidgets

        from ui.pages.biotech_page import BiotechPage

        concepts = [
            _concept("產業｜生技醫療業", ["1111"], "official_industry"),
            _concept("價值鏈｜製藥｜中、西藥製劑", ["3333"], "official_value_chain"),
        ]
        app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
        page = BiotechPage(concepts, token_getter=lambda: "token")
        page.set_market(
            {
                "1111": {"name": "生技甲", "industry": "生技醫療業", "market": "TWSE"},
                "3333": {"name": "製藥乙", "industry": "化學工業", "market": "TPEX"},
            },
            {
                "1111": SimpleNamespace(name="生技甲", close=10.5, change=0.5),
                "3333": SimpleNamespace(name="製藥乙", close=20, change=-1),
            },
        )
        self.assertEqual(page.summary.text(), "共 2 檔（已去重）")
        labels = [page.tree.topLevelItem(i).text(0) for i in range(page.tree.topLevelItemCount())]
        self.assertEqual(labels, ["生技醫療業（1）", "製藥（1）"])
        official = page.tree.topLevelItem(0).child(0)
        self.assertEqual(official.text(2), "生技醫療業")
        self.assertEqual(official.text(3), "10.50")

        page.search_edit.setText("製藥")
        page._filter_timer.stop()
        page._apply_filter("製藥")
        app.processEvents()
        self.assertTrue(page.tree.topLevelItem(0).isHidden())
        self.assertFalse(page.tree.topLevelItem(1).isHidden())
        dialog = unittest.mock.MagicMock()
        with patch("ui.pages.biotech_page.StockDetailDialog", return_value=dialog) as ctor:
            page.tree.itemDoubleClicked.emit(page.tree.topLevelItem(1).child(0), 0)
        ctor.assert_called_once_with(page, "3333", "製藥乙", "token", market="TPEX")
        dialog.exec.assert_called_once()
