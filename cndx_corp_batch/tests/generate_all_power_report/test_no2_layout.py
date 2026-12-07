"""No.2の48本の棒グラフ、配色、日時表記を仕様書と照合する。"""

import unittest
import warnings

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.colors import to_rgba

from cndx_corp_batch.domains.generate_all_power_report.rendering.canvas import (
    FirstPageCanvas,
)
from cndx_corp_batch.domains.generate_all_power_report.rendering.pages.first_page import (
    draw_first_page,
)
from cndx_corp_batch.domains.generate_all_power_report.rendering.sections.no2_daily_demand import (
    draw_no2,
)
from cndx_corp_batch.domains.generate_all_power_report.services.data_service import (
    bounds,
    build_context,
)


class No2LayoutTests(unittest.TestCase):
    """No.2の描画結果を、文字と棒グラフのデータで検証する。"""

    def test_48_bars_colors_labels_and_midnight(self):
        """仕様色、0〜23時の目盛り、曜日付きの日付、日付をまたぐピーク表示を確認する。"""
        start, end, _ = bounds("2026-06")
        df = pd.DataFrame(
            {
                "timestamp": pd.date_range(start, end, freq="30min", inclusive="left"),
                "kw": 10.0,
            }
        )
        df.loc[df.timestamp == pd.Timestamp("2026-06-30 23:30"), "kw"] = 30.0
        config = {
            "target_month": "2026-06",
            "contract_kw": 39,
            "customer_name": "テスト会社",
            "address": "東京都",
            "customer_number": "000-000",
        }
        _, series = build_context(df, config)
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", message="Glyph .* missing from font")
            fig = draw_first_page(series, config)
        try:
            ax = fig.axes[-1]
            self.assertEqual(len(ax.patches), 48)
            self.assertEqual(
                [bar.get_height() for bar in ax.patches], series["day"].kw.tolist()
            )
            self.assertEqual(
                [bar.get_facecolor() for bar in ax.patches[:-1]],
                [to_rgba("#72a3c9")] * 47,
            )
            self.assertEqual(ax.patches[-1].get_facecolor(), to_rgba("#e15759"))
            self.assertEqual(ax.get_ylabel(), "電力(kW)")
            self.assertEqual(
                [label.get_text() for label in ax.get_xticklabels()],
                [str(i) for i in range(24)],
            )
            text = [item.get_text() for item in fig.axes[0].texts]
            self.assertIn("30分ごとの需要電力の推移：2026年06月30日(火)", text)
            self.assertIn("最大電力は、23:30〜00:00に\n発生しています", text)
        finally:
            plt.close(fig)

    def test_tied_maxima_are_all_red_and_message_uses_earliest_frame(self):
        """離れた同率最大枠と全48枠同値の場合も、全て赤にして文言は1件にする。"""
        for peak_slots in ([20, 28, 47], list(range(48))):
            with self.subTest(peak_slots=peak_slots):
                day = pd.DataFrame(
                    {
                        "timestamp": pd.date_range("2026-06-01", periods=48, freq="30min"),
                        "kw": 10.24,
                    }
                )
                day.loc[peak_slots, "kw"] = 10.25
                page = FirstPageCanvas()
                try:
                    with warnings.catch_warnings():
                        warnings.filterwarnings("ignore", message="Glyph .* missing from font")
                        draw_no2(page, {"day": day})
                    bars = page.fig.axes[-1].patches
                    self.assertEqual(len(bars), 48)
                    self.assertEqual([bar.get_height() for bar in bars], day.kw.tolist())
                    self.assertEqual(
                        [bar.get_facecolor() for bar in bars],
                        [
                            to_rgba("#e15759" if i in peak_slots else "#72a3c9")
                            for i in range(48)
                        ],
                    )
                    messages = [
                        item.get_text() for item in page.canvas.texts
                        if item.get_text().startswith("最大電力は、")
                    ]
                    start = day.iloc[peak_slots[0]].timestamp
                    end = start + pd.Timedelta(minutes=30)
                    self.assertEqual(
                        messages,
                        [f"最大電力は、{start:%H:%M}〜{end:%H:%M}に\n発生しています"],
                    )
                finally:
                    plt.close(page.fig)
