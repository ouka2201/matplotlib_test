"""STEP3の最大値・同率最大の表示を、実際のフォントと描画幅で検証する。"""

import matplotlib.pyplot as plt
import pandas as pd
import pytest
from matplotlib.colors import to_rgba
from matplotlib.patches import Circle

from cndx_corp_batch.domains.generate_all_power_report.rendering.pages.first_page import draw_first_page
from cndx_corp_batch.domains.generate_all_power_report.rendering.pages.second_page import draw_second_page
from cndx_corp_batch.domains.generate_all_power_report.rendering.styles import WIDTH
from cndx_corp_batch.domains.generate_all_power_report.rendering.canvas import FirstPageCanvas
from cndx_corp_batch.domains.generate_all_power_report.rendering.sections.no1_daily_maximum import draw_no1
from cndx_corp_batch.domains.generate_all_power_report.services.chart_service import ChartService
from cndx_corp_batch.domains.generate_all_power_report.services.data_service import build_context


@pytest.fixture(scope="module")
def maximum_pages():
    with plt.rc_context():
        ChartService()
        frame = pd.DataFrame({
            "timestamp": pd.date_range("2025-07-01", "2026-07-01", freq="30min", inclusive="left"),
            "kw": 1_999_999_998.0,
        })
        frame.loc[frame.timestamp < pd.Timestamp("2025-07-06"), "kw"] = 2.0
        config = {
            "target_month": "202606", "contract_kw": 39,
            "customer_name": "最大値確認", "address": "東京都", "customer_number": "9999999999999999",
        }
        context, series = build_context(frame, config)
        first = draw_first_page(series, config)
        second = draw_second_page(series, context)
        first.canvas.draw()
        second.canvas.draw()
        try:
            yield context, series, first, second
        finally:
            plt.close(first)
            plt.close(second)


def test_calendar_uses_last_tied_time_but_top3_keeps_all_tied_frames(maximum_pages):
    context, series, first, _ = maximum_pages
    cells = [cell for week in context["weeks"] for cell in week if cell]
    assert {cell["time"] for cell in cells} == {"23:30"}
    assert [row["time"] for row in context["daily_top"]] == [
        "00:00〜00:30", "00:30〜01:00", "01:00〜01:30",
    ]
    assert len({row["date"] for row in context["daily_top"]}) == 1
    assert context["day_peak_time"] == "00:00〜00:30"
    assert series["daily"].kw.eq(1_999_999_998).all()
    texts = first.axes[0].texts
    values = [text for text in texts if 74 < text.get_position()[1] < 132 and text.get_fontweight() == "bold"]
    assert len([text for text in values if text.get_text() == ""]) == 30
    top3 = [text.get_text() for text in texts if text.get_text().startswith(("1位 ", "2位 ", "3位 "))]
    assert len(top3) == 3
    assert all("#" in label and "1日" in label for label in top3)


def test_axis_labels_stay_inside_their_page_regions(maximum_pages):
    _, _, first, second = maximum_pages
    for fig, axes in ((first, [(first.axes[1], 141), (first.axes[2], 141), (first.axes[3], 0)]),
                      (second, [(second.axes[1], 0), (second.axes[-2], 0)])):
        renderer = fig.canvas.get_renderer()
        for ax, boundary in axes:
            left = fig.bbox.width * boundary / WIDTH
            for text in [*ax.get_yticklabels(), ax.yaxis.label]:
                assert text.get_window_extent(renderer).x0 >= left - 1
    assert any("…" in text.get_text() for text in first.axes[3].get_yticklabels())
    assert any("M" in text.get_text() for text in first.axes[2].get_yticklabels())
    assert any("M" in text.get_text() for text in second.axes[-2].get_yticklabels())
    assert any("1,800,000,000" == text.get_text() for text in second.axes[1].get_yticklabels())


def test_monthly_labels_rotate_without_shrinking_and_keep_full_values(maximum_pages):
    _, _, first, _ = maximum_pages
    ax = first.axes[2]
    renderer = first.canvas.get_renderer()
    labels = ax.texts
    assert len(labels) == 12
    boxes = []
    for label in labels:
        assert label.get_rotation() == 90
        assert label.get_fontsize() == 6.4
        assert label.get_text() == "1,999,999,998"
        box = label.get_window_extent(renderer)
        assert box.y1 <= ax.bbox.y1 + 1
        boxes.append(box)
    assert all(left.x1 < right.x0 for left, right in zip(boxes, boxes[1:]))


def test_rank_numbers_use_hashes_and_load_table_keeps_full_values(maximum_pages):
    _, series, _, second = maximum_pages
    for ax, row in ((second.axes[2], 1), (second.axes[3], 0)):
        cell = ax.tables[0][row, 3]
        assert set(cell.get_text().get_text()) == {"#"}
        assert cell.get_text().get_fontsize() == 4.2
    assert second.axes[-1].tables[0][1, 1].get_text().get_text() == "47,999,999,952"
    assert second.axes[-1].tables[0][1, 2].get_text().get_text() == "1,999,999,998"
    bars = second.axes[-2].patches
    assert len(bars) == 336
    assert all(bar.get_facecolor() == to_rgba("#e15759") for bar in bars)
    assert series["top"].kw.eq(1_999_999_998).all()


def test_tied_month_comments_use_calendar_order_and_ellipsis(maximum_pages):
    _, series, _, _ = maximum_pages
    times = pd.date_range("2025-07-01", "2026-07-01", freq="30min", inclusive="left")
    frame = pd.DataFrame({"timestamp": times, "kw": 2.0})
    for start in ("2025-09-01", "2025-12-01", "2026-03-01"):
        peaks = pd.date_range(start, periods=16, freq="30min")
        frame.loc[frame.timestamp.isin(peaks), "kw"] = 200.0
    context, _ = build_context(frame, {"target_month": "202606"})
    assert context["top_month"] == "03月 09月 12月"
    context.update(
        top_month=" ".join(f"{month:02d}月" for month in range(1, 13)),
        top_weekdays="日曜日 月曜日 火曜日 水曜日 木曜日 金曜日 土曜日",
        top_hours=" ".join(f"{hour:02d}時" for hour in range(24)),
    )
    with plt.rc_context():
        ChartService()
        fig = draw_second_page(series, context)
        try:
            features = next(text for text in fig.axes[0].texts if text.get_text().startswith("TOP50を見ると"))
            lines = features.get_text().splitlines()[1:]
            assert lines == [
                "月別で多いのは01月 02月 03月 04月 …",
                "曜日別で多いのは日曜日 月曜日 火曜日 …",
                "時間帯別で多いのは00時 01時 02時 …",
            ]
            fig.canvas.draw()
            assert features.get_window_extent(fig.canvas.get_renderer()).width <= fig.bbox.width * 51 / WIDTH
        finally:
            plt.close(fig)


def test_updated_excel_layout_is_preserved(maximum_pages):
    context, _, first, second = maximum_pages
    texts = first.axes[0].texts
    assert any(text.get_text() == "999-9999999999999" for text in texts)
    assert any(text.get_text() == "6/01" for text in texts)
    assert context["top_rows"][0]["date"] == "2025/07/06(日)"
    for fig in (first, second):
        circles = [patch for patch in fig.axes[0].patches if isinstance(patch, Circle)]
        assert circles and all(patch.get_radius() == 1.75 for patch in circles)
    energy_note = next(text for text in texts if text.get_text().startswith("使用電力量が最も"))
    assert energy_note.get_ha() == "left"
    assert energy_note.get_va() == "center"
    assert energy_note.get_position()[1] == pytest.approx(76.4 + 10.6 / 2)
    top_table = second.axes[2].tables[0]
    assert top_table[1, 0].get_text().get_ha() == "center"
    assert top_table[1, 0].get_width() == pytest.approx(0.13)
    assert second.axes[4].get_position().x0 * WIDTH == pytest.approx(120)
    assert second.axes[5].get_position().x0 * WIDTH == pytest.approx(167)
    assert second.axes[5].patches[0].get_width() == pytest.approx(0.45)
    assert second.axes[6].get_position().x0 * WIDTH == pytest.approx(208)
    legend = [patch for patch in second.axes[0].patches if patch.get_facecolor() == to_rgba("#f28e2b")]
    assert len(legend) == 1 and legend[0].get_x() == 170
    assert any(text.get_text() == "8-12時 / 13-18時" for text in second.axes[0].texts)


def test_five_digit_daily_values_keep_updated_date_format():
    with plt.rc_context():
        ChartService()
        page = FirstPageCanvas()
        daily = pd.DataFrame({
            "timestamp": pd.to_datetime(["2026-06-11 10:00", "2026-06-12 12:00", "2026-06-30 23:30"]),
            "kw": [99998] * 3,
        })
        try:
            draw_no1(page, daily, {"target_month": "202606"})
            labels = [text.get_text() for text in page.canvas.texts]
            assert "1位  11日(木)  10:00〜10:30 99,998kW" in labels
            assert "3位  30日(火)  23:30〜00:00 99,998kW" in labels
            assert labels.count("99,998kW") == 3
        finally:
            plt.close(page.fig)
