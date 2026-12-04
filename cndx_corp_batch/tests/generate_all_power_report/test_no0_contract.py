"""No.0をページへ直接描画し、契約値が領域に収まることを検証する。"""

import unittest
import warnings

import matplotlib.pyplot as plt

from cndx_corp_batch.domains.generate_all_power_report.rendering.canvas import (
    FirstPageCanvas,
)
from cndx_corp_batch.domains.generate_all_power_report.rendering.sections.no0_contract import (
    draw_no0,
)


class No0ContractTests(unittest.TestCase):
    """同じFigureへの描画と、長い契約情報の扱いを確認する。"""

    def setUp(self):
        """既存ページと4項目の契約情報を準備する。"""
        self.page = FirstPageCanvas()
        self.config = {
            "customer_name": "テスト会社",
            "address": "東京都",
            "customer_number": "000-000",
            "contract_kw": 1600,
        }

    def tearDown(self):
        """検証に使ったページFigureを閉じる。"""
        plt.close(self.page.fig)

    def test_contract_texts_drawn_on_existing_page(self):
        """Figure・Axes・画像を増やさずに、4項目を描画する。"""
        figures = set(plt.get_fignums())
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", message="Glyph .* missing from font")
            draw_no0(self.page, self.config)
        self.assertEqual(set(plt.get_fignums()), figures)
        self.assertEqual(len(self.page.fig.axes), 1)
        self.assertEqual(len(self.page.canvas.images), 0)
        texts = [text.get_text() for text in self.page.canvas.texts]
        for value in [
            "電力使用状況見える化レポート",
            "テスト会社",
            "東京都",
            "000-000",
            "1,600kW",
        ]:
            self.assertIn(value, texts)
        self.assertEqual(tuple(self.page.canvas.get_xlim()), (0, 281))
        self.assertEqual(tuple(self.page.canvas.get_ylim()), (194, 0))

    def test_long_contract_value_does_not_close_shared_figure(self):
        """長い名義と住所を表示幅で省略し、Figureを閉じない。"""
        self.config["customer_name"] = "長" * 1300
        self.config["address"] = "W" * 500
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", message="Glyph .* missing from font")
            draw_no0(self.page, self.config)
        renderer = self.page.fig.canvas.get_renderer()
        available_width = self.page.canvas.get_window_extent(renderer).width * 103.97 / 281
        values = [item for item in self.page.canvas.texts if item.get_text().startswith(("長", "W"))]
        self.assertEqual(len(values), 2)
        for value in values:
            self.assertTrue(value.get_text().endswith("..."))
            self.assertLess(value.get_window_extent(renderer).width, available_width)
        self.assertTrue(plt.fignum_exists(self.page.fig.number))
