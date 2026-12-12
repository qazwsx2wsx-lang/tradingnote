import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import unittest
from PySide6 import QtCore, QtGui, QtWidgets
from ui.theme import STYLESHEET
from ui.charts.base import CandlestickItem
from ui.stock_charts import StockChart, ComparisonWidget, chart_page, LazyTabBuilder
import ui.charts.detail as detail


def _check_series(widget, key, checked=True):
    """在 ComparisonWidget 左側分類樹裡找到 key（"分類／名稱"）對應的項目，
    設 checkState 模擬使用者打勾／取消打勾（會觸發 itemChanged，跟真的點擊
    效果相同）。"""
    for i in range(widget.tree.topLevelItemCount()):
        group_item = widget.tree.topLevelItem(i)
        for j in range(group_item.childCount()):
            child = group_item.child(j)
            if child.data(0, QtCore.Qt.UserRole) == key:
                child.setCheckState(0, QtCore.Qt.Checked if checked else QtCore.Qt.Unchecked)
                return
    raise AssertionError(f"key not found in comparison tree: {key}")


class StockChartTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
        cls.app.setFont(QtGui.QFont("Microsoft JhengHei", 10))
        cls.app.setStyleSheet(STYLESHEET)

    @classmethod
    def tearDownClass(cls):
        # QApplication 是整個測試 process 共用的單例，setFont／setStyleSheet
        # 不重設的話會漏到後面才跑的其他測試檔（這份 STYLESHEET 的
        # QPushButton padding/min-height 會讓別的測試檔視窗裡固定高度的卡片
        # 被壓縮到遠小於預期尺寸，跟這裡的圖表測試完全無關卻被牽連而失敗）。
        cls.app.setStyleSheet("")
        cls.app.setFont(QtGui.QFont())

    def test_comparison_adds_and_removes_arbitrary_number_of_series_normalized_to_percent(self):
        price, margin = StockChart(), StockChart()
        detail._populate_price_chart(price, [dict(date="2026-09-10", close=100), dict(date="2026-09-14", close=110)])
        detail._populate_margin_chart(margin, {"dates": ["2026-09-11", "2026-09-14"], "series": {"融資餘額": [20, 25], "融券餘額": [10, 12]}})
        compare = ComparisonWidget()
        compare.resize(900, 500)
        compare.show()
        compare.set_sources([("股價", price), ("融資融券", margin)])
        self.app.processEvents()
        self.assertIn("股價／收盤價", compare.catalog)
        self.assertIn("融資融券／融資餘額", compare.catalog)
        self.assertIn("融資融券／融券餘額", compare.catalog)

        # 一開始沒有任何勾選，是空圖，不是舊版那樣預設硬選兩條。
        self.assertEqual(compare.chart.listDataItems(), [])

        _check_series(compare, "股價／收盤價")
        _check_series(compare, "融資融券／融資餘額")
        _check_series(compare, "融資融券／融券餘額")
        self.app.processEvents()
        self.assertEqual(compare.chart.dates, ["2026-09-10", "2026-09-11", "2026-09-14"])
        self.assertEqual(len(compare.chart.listDataItems()), 3)  # 三條同時疊圖，不是只能選 2 條

        # 100→110 是 +10%；20→25 是 +25%；10→12 是 +20%：各自以自己第一筆
        # 資料為基準換算成%，不是原始數字直接疊圖。
        curves = {curve.name(): curve for curve in compare.chart.listDataItems()}
        _, price_ys = curves["股價／收盤價"].getData()
        self.assertAlmostEqual(price_ys[-1], 10.0)
        _, margin_ys = curves["融資融券／融資餘額"].getData()
        self.assertAlmostEqual(margin_ys[-1], 25.0)
        _, short_ys = curves["融資融券／融券餘額"].getData()
        self.assertAlmostEqual(short_ys[-1], 20.0)

        compare.chart.select_index(1)  # 2026-09-11：股價那天沒資料，融資融券兩條都有
        self.assertIn("股價／收盤價：無資料", compare.chart.readout.text())
        self.assertIn("融資融券／融資餘額：20.00", compare.chart.readout.text())
        self.assertIn("融資融券／融券餘額：10.00", compare.chart.readout.text())
        compare.grab().save("_qa_gui/stock_comparison.png")

        # 取消勾選一項，圖上立刻少一條，不用重新呼叫 set_sources 才生效。
        _check_series(compare, "融資融券／融券餘額", checked=False)
        self.app.processEvents()
        self.assertEqual(len(compare.chart.listDataItems()), 2)

        price.cleared.connect(compare.clear)
        price.clear()
        self.assertFalse(compare.chart.dates)
        self.assertEqual(compare.tree.topLevelItemCount(), 0)
        compare.close()
        price.close()
        margin.close()

    def test_comparison_skips_series_with_zero_or_missing_baseline(self):
        """第一筆資料剛好是 0 沒辦法換算成漲跌%（除以 0），這條序列直接跳過
        不畫，不是硬除出 inf／NaN 畫出一條壞掉的線。"""
        compare = ComparisonWidget()
        compare.set_sources([
            ("測試", [
                ("零起點", "元", {"2026-09-10": 0.0, "2026-09-11": 5.0}),
                ("正常", "元", {"2026-09-10": 10.0, "2026-09-11": 12.0}),
            ]),
        ])
        _check_series(compare, "測試／零起點")
        _check_series(compare, "測試／正常")
        self.app.processEvents()
        names = {curve.name() for curve in compare.chart.listDataItems()}
        self.assertNotIn("測試／零起點", names)
        self.assertIn("測試／正常", names)
        compare.close()

    def test_comparison_keeps_checked_selection_across_set_sources(self):
        """換股票／資料重新整理時會重新呼叫 set_sources()，使用者已經勾選的
        比較組合要維持勾選，不能每次換股票就被清空重選。"""
        compare = ComparisonWidget()
        compare.set_sources([("股價", [("收盤價", "元", {"2026-09-10": 100.0})])])
        _check_series(compare, "股價／收盤價")
        self.app.processEvents()
        self.assertEqual(len(compare.chart.listDataItems()), 1)

        compare.set_sources([("股價", [("收盤價", "元", {"2026-09-11": 120.0})])])  # 模擬換股票
        self.app.processEvents()
        self.assertEqual(len(compare.chart.listDataItems()), 1)
        compare.close()

    def test_click_readout_uses_cumulative_values_and_clears(self):
        chart = StockChart()
        page = chart_page(chart)
        detail._populate_flow_chart(chart, {"dates": ["2026-09-10", "2026-09-11"], "series": {"外資": [10, -3], "投信": [2, 4]}})
        page.resize(800, 400)
        page.show()
        self.app.processEvents()
        scene_pos = chart.getViewBox().mapViewToScene(QtCore.QPointF(1, 7))
        class Click:
            def button(self): return QtCore.Qt.LeftButton
            def scenePos(self): return scene_pos
        chart._clicked(Click())
        self.assertIn("2026-09-11", chart.readout.text())
        self.assertIn("外資：7.00", chart.readout.text())
        self.assertIn("投信：6.00", chart.readout.text())
        chart.clear()
        self.assertFalse(chart.dates)
        self.assertIsNone(chart.marker)
        self.assertNotIn("2026", chart.readout.text())
        page.close()

    def test_chart_series_helpers_match_populated_chart_series(self):
        """`_xxx_chart_series(data)`（資料比較延遲分頁用，見圖表架構統整
        第二階段）必須跟「先 populate 真正的 StockChart 再呼叫 .series()」
        產生完全一致的結果，否則延遲分頁時「資料比較」會跟其他分頁的資料
        對不起來。"""
        cases = [
            (detail._populate_price_chart, detail._price_chart_series,
             [dict(date="2026-09-10", close=100.0), dict(date="2026-09-11", close=102.0)]),
            (detail._populate_flow_chart, detail._flow_chart_series,
             {"dates": ["2026-09-10", "2026-09-11"], "series": {"外資": [10, -3], "投信": [2, 4]}}),
            (detail._populate_institutional_detail_chart, detail._institutional_detail_chart_series,
             {"dates": ["2026-09-10", "2026-09-11"], "series": {"外資": [10, -3], "投信": [2, 4]}}),
            (detail._populate_margin_chart, detail._margin_chart_series,
             {"dates": ["2026-09-10", "2026-09-11"], "series": {"融資餘額": [20, 25], "融券餘額": [10, 12]}}),
            (detail._populate_vpt_chart, detail._vpt_chart_series,
             {"dates": ["2026-09-10", "2026-09-11"], "vpt": [5.0, 9.0], "mfi": [40.0, 55.0]}),
            (detail._populate_mfi_chart, detail._mfi_chart_series,
             {"dates": ["2026-09-10", "2026-09-11"], "vpt": [5.0, 9.0], "mfi": [40.0, 55.0]}),
            (detail._populate_short_sale_balance_chart, detail._short_sale_balance_chart_series,
             {"dates": ["2026-09-10", "2026-09-11"], "series": {"借券賣出餘額": [300000, 301000]}}),
            (detail._populate_lending_volume_chart, detail._lending_volume_chart_series,
             {"dates": ["2026-09-10", "2026-09-11"], "series": {"借券成交量": [50, 62]}}),
        ]
        for populate_fn, series_fn, data in cases:
            with self.subTest(populate_fn.__name__):
                chart = StockChart()
                populate_fn(chart, data)
                self.assertEqual(sorted(chart.series()), sorted(series_fn(data)))
                chart.close()

    def test_price_chart_candle_mode_draws_candlesticks_and_sets_inspect_series(self):
        chart = StockChart()
        # chart_page() 把 chart 塞進回傳的 page 的 layout，page 變成 chart 的
        # Qt parent；page 沒有 Python 參照會被回收，連帶把 chart 也刪掉
        # （沒掛 readout 的其他測試用不到 page，才沒遇到這個問題），所以要留
        # 著參照到測試結束。
        page = chart_page(chart)
        history = [
            dict(date="2026-09-10", open=100.0, high=105.0, low=98.0, close=102.0),
            dict(date="2026-09-11", open=102.0, high=103.0, low=99.0, close=97.0),
        ]
        detail._populate_price_chart(chart, history, mode="candle")
        candles = [item for item in chart.plotItem.items if isinstance(item, CandlestickItem)]
        self.assertEqual(len(candles), 1)
        chart.select_index(1)
        self.assertIn("開盤：102.00", chart.readout.text())
        self.assertIn("最高：103.00", chart.readout.text())
        self.assertIn("最低：99.00", chart.readout.text())
        self.assertIn("收盤：97.00", chart.readout.text())
        page.close()

    def test_price_chart_candle_mode_skips_days_missing_ohlc(self):
        """FinMind 某些日期只有收盤價，沒有完整 open／high／low：那天不猜測
        要畫在哪裡，直接跳過（見 ui.charts.base.candlestick 的說明）。"""
        chart = StockChart()
        history = [
            dict(date="2026-09-10", open=None, high=None, low=None, close=100.0),
            dict(date="2026-09-11", open=100.0, high=104.0, low=99.0, close=103.0),
        ]
        detail._populate_price_chart(chart, history, mode="candle")
        candles = [item for item in chart.plotItem.items if isinstance(item, CandlestickItem)]
        self.assertEqual(len(candles[0]._bars), 1)
        self.assertEqual(candles[0]._bars[0][0], 1)  # 跳過的是第一天（index 0），留下的是 index 1
        chart.close()


class LazyTabBuilderTests(unittest.TestCase):
    """圖表架構統整第三階段（延遲建立）：LazyTabBuilder 本身的通用行為，不依賴
    任何實際的 StockChart／DetailChartPanel。"""

    @classmethod
    def setUpClass(cls):
        cls.app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])

    def test_builds_only_active_tab_once_and_rebuilds_only_after_reset(self):
        tabs = QtWidgets.QTabWidget()
        calls = {0: 0, 1: 0, 2: 0}

        def make_build(index):
            def build(container):
                calls[index] += 1
            return build

        lazy = LazyTabBuilder(tabs)
        for i in range(3):
            lazy.add_tab(f"tab{i}", make_build(i))

        # 分頁 0 是預設作用中的分頁，建構時應該已經被建立；其餘兩個還沒有。
        self.assertEqual(calls, {0: 1, 1: 0, 2: 0})

        tabs.setCurrentIndex(1)
        self.assertEqual(calls, {0: 1, 1: 1, 2: 0})
        tabs.setCurrentIndex(2)
        self.assertEqual(calls, {0: 1, 1: 1, 2: 1})

        # 切回已經造訪過的分頁不應該重建。
        tabs.setCurrentIndex(0)
        tabs.setCurrentIndex(1)
        self.assertEqual(calls, {0: 1, 1: 1, 2: 1})

        # reset() 本身不會立刻重建任何分頁；activate_current() 只重建目前分頁；
        # 沒被重新切到的分頁維持原本次數，直到真的被切到才會再 +1。
        lazy.reset()
        self.assertEqual(calls, {0: 1, 1: 1, 2: 1})
        lazy.activate_current()
        self.assertEqual(calls, {0: 1, 1: 2, 2: 1})
        tabs.setCurrentIndex(2)
        self.assertEqual(calls, {0: 1, 1: 2, 2: 2})
        tabs.close()


class DetailChartPanelTests(unittest.TestCase):
    """圖表架構統整第三階段：StockDetailDialog 用的
    DetailChartPanel（8 張明細圖＋技術分析＋資料比較，10 分頁延遲建立）。"""

    @classmethod
    def setUpClass(cls):
        cls.app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
        cls.app.setFont(QtGui.QFont("Microsoft JhengHei", 10))
        cls.app.setStyleSheet(STYLESHEET)

    @classmethod
    def tearDownClass(cls):
        # 理由同 StockChartTests.tearDownClass：QApplication 是整個測試
        # process 共用的單例，這裡的 setStyleSheet／setFont 不還原會漏到
        # 之後才跑的其他測試檔。
        cls.app.setStyleSheet("")
        cls.app.setFont(QtGui.QFont())

    @staticmethod
    def _sample_data(dates):
        n = len(dates)

        def series(base, step):
            return [base + step * i for i in range(n)]

        return {
            "price_history": [dict(date=d, close=100.0 + i) for i, d in enumerate(dates)],
            "institutional_history": {"dates": dates, "series": {"外資": series(10, -3), "投信": series(2, 4)}},
            "institutional_detail_history": {"dates": dates, "series": {"外資": series(10, -3)}},
            "margin_history": {"dates": dates, "series": {"融資餘額": series(20, 5), "融券餘額": series(10, 2)},
                                "latest": {"date": dates[-1], "margin_balance": 25, "margin_change": 5, "short_balance": 12, "short_change": 2}},
            "vpt_mfi_history": {"dates": dates, "vpt": series(5.0, 4.0), "mfi": series(40.0, 15.0)},
            "sbl_short_balance": {"dates": dates, "series": {"借券賣出餘額": series(300000, 1000)},
                                   "date": dates[-1], "balance": 301000, "change": 1000},
            "lending": {"dates": dates, "series": {"借券成交量": series(50, 12)},
                        "date": dates[-1], "volume": 62, "avg_fee_rate": 1.2},
        }

    def test_only_active_tab_builds_widget_at_construction(self):
        panel = detail.DetailChartPanel()
        self.assertIsNotNone(panel._chart_states[0]["chart"])  # 歷史股價＝預設分頁
        for state in panel._chart_states[1:]:
            self.assertIsNone(state["chart"])
        self.assertIsNone(panel._technical_state["widget"])
        self.assertIsNone(panel._comparison_state["widget"])
        panel.tabs.close()

    def test_comparison_tab_works_without_visiting_other_tabs(self):
        panel = detail.DetailChartPanel()
        data = self._sample_data(["2026-09-10", "2026-09-11"])
        panel.set_data(data)
        comparison_index = panel.tabs.count() - 1
        panel.tabs.setCurrentIndex(comparison_index)
        self.app.processEvents()

        # 「資料比較」以外的 8 個明細分頁（index 1~7；index 0 是預設分頁，
        # 一開始就會建立）都還沒被造訪過，widget 應該仍是 None。
        for state in panel._chart_states[1:]:
            self.assertIsNone(state["chart"])
        comparison = panel._comparison_state["widget"]
        self.assertIsNotNone(comparison)
        self.assertIn("股價／收盤價", comparison.catalog)
        self.assertIn("三大法人累計／外資", comparison.catalog)
        self.assertIn("借券成交／借券成交量", comparison.catalog)
        panel.tabs.close()

    def test_reset_repopulates_existing_widget_instead_of_rebuilding(self):
        panel = detail.DetailChartPanel()
        panel.set_data(self._sample_data(["2026-09-10", "2026-09-11"]))
        flow_index = 1  # 「三大法人」在 _DETAIL_CHART_SPECS 的位置
        # 分頁位置跟 _chart_states 不一定相同（「歷史股價」後面插了「分時走勢」），依標題找分頁
        flow_tab = next(i for i in range(panel.tabs.count()) if panel.tabs.tabText(i) == "三大法人")
        panel.tabs.setCurrentIndex(flow_tab)
        self.app.processEvents()
        chart = panel._chart_states[flow_index]["chart"]
        self.assertIsNotNone(chart)
        self.assertEqual(chart.dates, ["2026-09-10", "2026-09-11"])

        panel.tabs.setCurrentIndex(0)
        panel.set_data(self._sample_data(["2026-09-12", "2026-09-13", "2026-09-14"]))
        # 目前作用中的分頁（index 0）立刻用新資料重新 populate，未造訪的
        # flow_index 分頁維持舊內容，直到真的被切到才更新——不是立刻全部重建。
        self.assertEqual(chart.dates, ["2026-09-10", "2026-09-11"])

        panel.tabs.setCurrentIndex(flow_tab)
        self.app.processEvents()
        self.assertIs(panel._chart_states[flow_index]["chart"], chart)  # 同一個 widget，沒有重建
        self.assertEqual(chart.dates, ["2026-09-12", "2026-09-13", "2026-09-14"])
        panel.tabs.close()

    def test_price_chart_mode_toggle_switches_display_without_rebuilding_widget(self):
        panel = detail.DetailChartPanel()
        data = self._sample_data(["2026-09-10", "2026-09-11"])
        data["price_history"] = [
            dict(date="2026-09-10", open=100.0, high=103.0, low=98.0, close=101.0),
            dict(date="2026-09-11", open=101.0, high=106.0, low=100.0, close=105.0),
        ]
        panel.set_data(data)
        chart = panel._chart_states[0]["chart"]
        self.assertEqual(panel._price_chart_mode, "trend")
        self.assertFalse(any(isinstance(item, CandlestickItem) for item in chart.plotItem.items))

        panel._set_price_chart_mode("candle")
        self.assertEqual(panel._price_chart_mode, "candle")
        self.assertIs(panel._chart_states[0]["chart"], chart)  # 同一個 widget，沒有重建
        self.assertTrue(any(isinstance(item, CandlestickItem) for item in chart.plotItem.items))

        panel._set_price_chart_mode("trend")
        self.assertFalse(any(isinstance(item, CandlestickItem) for item in chart.plotItem.items))
        self.assertTrue(chart.listDataItems())  # 切回趨勢線重新畫出收盤價那條線
        panel.tabs.close()

    def test_comparison_legend_reflects_current_checked_selection_only(self):
        """2026-12-10 改版拿掉了舊版雙軸、手動塞圖例那段邏輯（2026-09-17
        發現的圖例累積 bug 的根源——雙軸那條線的圖例是手動塞進 legend，不是
        透過 self.chart.addItem()，StockChart.clear() 的 removeItem() 迴圈看
        不到它，永遠不會被移除）；新版每條線都走同一條 chart.addItem() 路徑，
        這裡驗證反覆勾選／取消勾選好幾輪之後，圖例項目數量就是目前勾選的
        項目數，不會累積殘留。"""
        panel = detail.DetailChartPanel()
        dates = ["2026-09-10", "2026-09-11"]
        panel.set_data({
            "price_history": [dict(date=d, close=100.0 + i) for i, d in enumerate(dates)],
            "institutional_history": {"dates": dates, "series": {"外資": [10, -3]}},
            "vpt_mfi_history": {"dates": dates, "vpt": [5.0, 9.0], "mfi": [40.0, 55.0]},
        })
        comparison_index = panel.tabs.count() - 1
        panel.tabs.setCurrentIndex(comparison_index)
        self.app.processEvents()
        compare = panel._comparison_state["widget"]

        for key in ("股價／收盤價", "三大法人累計／外資", "VPT／VPT", "MFI／MFI"):
            _check_series(compare, key)
            _check_series(compare, key, checked=False)
            _check_series(compare, key)
            self.app.processEvents()

        self.assertEqual(len(compare.chart.plotItem.legend.items), 4)
        panel.tabs.close()

    def test_clear_shows_empty_state_on_active_tab(self):
        panel = detail.DetailChartPanel()
        panel.set_data(self._sample_data(["2026-09-10", "2026-09-11"]))
        panel.clear()
        self.assertFalse(panel._chart_states[0]["chart"].dates)
        panel.tabs.close()


if __name__ == "__main__":
    unittest.main()
