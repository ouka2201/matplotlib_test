"""バッチ処理内容定義書9／帳票出力項目仕様説明書_No.1：①日ごとの最大電力。"""

import calendar
from datetime import timedelta
from typing import Any

import pandas as pd
from matplotlib.patches import Circle, Rectangle

from ...services.data_service import calendar_power
from ..styles import WIDTH, fit_label

TITLE_BLUE = "#00b0f0"
SUNDAY = "#f6bbc6"
SATURDAY = "#89b9df"
WEEKDAY = "#c0c0c0"
SUNDAY_BG = "#ffd7de"
WEEKDAY_BG = "#f2f2f2"
SATURDAY_BG = "#e7f0fb"
NOTE_BG = "#fff2cc"
TEXT = "#202020"


def draw_no1(page: Any, daily: Any, config: Any, top3: Any = None):
    """No.1のカレンダーとTOP3を、既存のページFigureに描画する。

    左上を原点とし、mm単位で配置する。対象月の4〜6週を固定領域に収め、
    日曜・平日・土曜の背景を仕様で定められた色で表示する。TOP3は丸め前の最大値から
    選び、日別最大に同率の枠があればTOP3にも含める。表示電力はkWhを四捨五入して2倍する。

    Args:
        page (FirstPageCanvas): 1ページ目の共通描画先。
        daily (pandas.DataFrame): 各日1行のtimestamp・kw列を持つ日別最大電力。
        config (dict): target_monthに対象年月をYYYY-MM形式で指定する。
        top3 (pandas.DataFrame | None): 日別最大に一致する30分枠の上位3件。

    Raises:
        KeyError: 対象月の日別データまたは必須設定がない場合。
    """
    month = pd.Timestamp(str(config["target_month"]).replace("-", "") + "01")
    weeks = calendar.Calendar(firstweekday=6).monthdayscalendar(month.year, month.month)
    by_day = {row.timestamp.day: row for _, row in daily.iterrows()}
    canvas = page.canvas
    renderer = page.fig.canvas.get_renderer()
    pixels_per_mm = canvas.get_window_extent(renderer).width / WIDTH

    # 帳票No.1 項番1・2：固定タイトルとレポート作成対象年月を青文字で表示する。
    canvas.add_patch(Circle((3.8, 59.9), 1.75, facecolor=TITLE_BLUE, edgecolor="none"))
    canvas.text(
        3.8,
        59.9,
        "1",
        fontsize=9.6,
        color="white",
        ha="center",
        va="center",
        fontweight="bold",
    )
    canvas.text(
        7.306,
        59.9,
        f"日ごとの最大電力：{month:%Y年%m月}",
        fontsize=11.5,
        fontweight="bold",
        color=TITLE_BLUE,
        ha="left",
        va="center",
    )
    canvas.text(
        5.62,
        66.3,
        "日ごとの最大電力［kW］を表示したものです",
        fontsize=6.9,
        color=TEXT,
        ha="left",
        va="center",
    )

    left, width = 1.05, 86.55
    cell_width = width / 7
    header_top, header_height = 68.95, 5.4
    for column, weekday in enumerate("日月火水木金土"):
        color = SUNDAY if column == 0 else SATURDAY if column == 6 else WEEKDAY
        canvas.add_patch(
            Rectangle(
                (left + column * cell_width, header_top),
                cell_width,
                header_height,
                facecolor=color,
                edgecolor="none",
            )
        )
        canvas.text(
            left + (column + 0.5) * cell_width,
            header_top + header_height / 2,
            weekday,
            fontsize=7.3,
            color="white",
            ha="center",
            va="center",
        )

    # 56.8808mmの表領域を週数で等分し、月の日数が変わっても下端を揃える。
    row_height = 56.8808 / len(weeks)
    for row_index, week in enumerate(weeks):
        top = header_top + header_height + row_index * row_height
        for column, day in enumerate(week):
            x = left + column * cell_width
            background = (
                SUNDAY_BG if column == 0 else SATURDAY_BG if column == 6 else WEEKDAY_BG
            )
            canvas.add_patch(
                Rectangle(
                    (x + 0.1405, top + 0.1164),
                    cell_width - 0.281,
                    row_height - 0.2328,
                    facecolor=background,
                    edgecolor="none",
                )
            )
            # 前月・翌月の空白セルは背景だけ描く。
            if not day:
                continue
            item = by_day.get(day)
            # 実績のない日には時刻や電力を補わず、実績がないことを表示する。
            labels = [
                f"{month.month}/{day:02d}",
                (
                    item.get("calendar_timestamp", item.timestamp).strftime("%H:%M")
                    if item is not None else "--:--"
                ),
                f"{calendar_power(item.kw):,}kW" if item is not None else "実績なし",
            ]
            for line_index, label in enumerate(labels):
                item_text = canvas.text(
                    x + cell_width / 2,
                    top + row_height * (0.27 + 0.23 * line_index),
                    label,
                    fontsize=5.5 if len(weeks) <= 5 else 5.2,
                    color=TEXT,
                    ha="center",
                    va="center",
                    fontweight="bold",
                )
                if line_index == 2 and item is not None:
                    item_text.set_text(fit_label(
                        label, (cell_width - 0.281) * pixels_per_mm,
                        renderer, item_text.get_fontproperties(), "",
                    ))

    note_x, note_y, note_width, note_height = 87.3, 95.25, 52.0, 16.6
    canvas.add_patch(
        Rectangle(
            (note_x, note_y),
            note_width,
            note_height,
            facecolor=NOTE_BG,
            edgecolor="none",
        )
    )
    note_texts = [
        canvas.text(
            note_x + 1.405,
            note_y + 1.9,
            (
                "TOP3は以下のとおりでした"
                if not daily.empty
                else "対象月の実績はありません"
            ),
            fontsize=7.1,
            color=TEXT,
            ha="left",
            va="center",
            fontweight="normal",
        )
    ]
    # 表示時の丸めで順位が変わらないよう、元のkwと日時で選ぶ。
    if top3 is None:
        top3 = daily.sort_values(["kw", "timestamp"], ascending=[False, True]).head(3)
    for rank, (_, item) in enumerate(top3.iterrows(), start=1):
        ts = item.timestamp
        weekday = "月火水木金土日"[ts.weekday()]
        prefix = (
            f"{rank}位  {ts.day:02d}日({weekday})  {ts:%H:%M}〜"
            f"{ts + timedelta(minutes=30):%H:%M} "
        )
        label = prefix + f"{calendar_power(item.kw):,}kW"
        note_texts.append(
            canvas.text(
                note_x + 1.405,
                note_y + 1.9 + rank * 3.9,
                label,
                fontsize=7.0,
                color=TEXT,
                ha="left",
                va="center",
            )
        )
    available_width = (
        canvas.get_window_extent(renderer).width * (note_width - 2.81) / WIDTH
    )
    for text in note_texts[1:]:
        prefix, value = text.get_text().rsplit(" ", 1)
        properties = text.get_fontproperties()
        prefix_width = renderer.get_text_width_height_descent(
            prefix + " kW", properties, False
        )[0]
        number = fit_label(
            value[:-2], available_width - prefix_width, renderer, properties, "#"
        )
        text.set_text(prefix + " " + number + "kW")
