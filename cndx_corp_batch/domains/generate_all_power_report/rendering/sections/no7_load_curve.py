"""バッチ処理内容定義書16／帳票出力項目仕様説明書_No.7：⑥ロードカーブ。"""

from datetime import timedelta
from typing import Any

from matplotlib.patches import Rectangle

from ...services.data_service import date_label
from ..styles import (
    BLACK,
    DEFAULT_NOTES,
    LOAD_ORANGE,
    TOP_BLUE,
    TOP_RED,
    format_number,
)
from .no3_footer import draw_notes


def draw_no7(page: Any, s: Any, context: Any):
    """No.6の1位を含む週の電力を時系列で描画する。

    Args:
        page (SecondPageCanvas): 2ページ目の描画用ページ。
        s (dict): build_contextの対象週・TOP50。値はkWに換算済みである。
        context (dict): 週の期間と日別のkWh・最大kWを含む辞書。
    """
    text, title, note, axes, table = (
        page.text,
        page.title,
        page.note,
        page.axes,
        page.table,
    )
    peak = s["top"].iloc[0].timestamp
    peak_text = f"{peak:%m月%d日%H:%M}〜{peak + timedelta(minutes=30):%H:%M}"
    title(107.2, 6, f"ロードカーブ（{context['week_period']}）")
    week = s["week"]
    week_days = week.timestamp.dt.normalize().nunique()
    week_frames = len(week)
    week_label = "1週間" if week_days == 7 else f"{week_days}日間"
    text(
        6,
        115.5,
        (
            f"⑤におけるピーク発生日を含む{week_label}について、30分ごとの需要電力［kW］"
            f"{week_frames}コマを時系列に並べたものです（48コマ/日×{week_days}日={week_frames}コマ）"
        ),
        size=6.8,
    )
    # 通常は7日×48枠。期間を選ぶ処理で7日未満になった場合も実データの件数で描画する。
    ax = axes(12.55, 127.1, 206.8, 48.0, "電力(kW)")
    # 昼休みの12:00・12:30も青。同率の最大枠はすべて赤にする。
    max_kw = week.kw.max()
    colors = [
        (
            TOP_RED
            if kw == max_kw
            else LOAD_ORANGE if 8 <= ts.hour < 12 or 13 <= ts.hour < 18 else TOP_BLUE
        )
        for ts, kw in zip(week.timestamp, week.kw)
    ]
    colors[week.timestamp.tolist().index(peak)] = TOP_RED
    ax.bar(range(week_frames), week.kw, width=0.9, color=colors)
    ax.set_xlim(-0.5, week_frames - 0.5)
    ax.set_ylim(0, max(1, max_kw) * 1.08)
    page.fit_y_axis(ax, mode="compact")
    xt, xtlabels = [], []
    # 1日48枠を基準に日付の境界線と0・6・12・18時の目盛りを置く。
    for i in range(week_days):
        ts = week.iloc[i * 48].timestamp
        ax.axvline(i * 48 - 0.5, color="#8d969e", lw=0.5)
        ax.text(
            i * 48 + 23.5,
            1.105,
            date_label(ts),
            transform=ax.get_xaxis_transform(),
            ha="center",
            fontsize=6,
            color=BLACK,
        )
        xt.extend([i * 48, i * 48 + 12, i * 48 + 24, i * 48 + 36])
        xtlabels.extend(["0", "6", "12", "18"])
    ax.set_xticks(xt, xtlabels, fontsize=5.5)
    # 1時間は30分値2枠。6時間ごとの主目盛りを含め、薄い線を1時間間隔で描く。
    # 補助線は棒の背面へ配置し、日付の境界線より薄くする。
    ax.set_xticks(range(0, week_frames, 2), minor=True)
    ax.grid(axis="x", which="both", color="#e4e4e4", lw=0.25)
    ax.tick_params(axis="x", which="minor", length=0)
    ax.xaxis.tick_top()
    ax.tick_params(axis="x", pad=2)
    for x, color, label in (
        (170, LOAD_ORANGE, "8-12時 / 13-18時"),
        (188, TOP_BLUE, "その他"),
    ):
        page.canvas.add_patch(
            Rectangle((x, 116.3), 1.5, 1.5, facecolor=color, edgecolor="none")
        )
        text(x + 2.5, 116.3, label, size=4.2)
    # 帳票No.7 項番7：電力量は日別48枠の合計、
    # 最大電力は最大枠の電力量×2。ここでは換算済み。
    rows = [
        [r["date"], format_number(r["kwh"]), format_number(r["kw"])]
        for r in context["week_rows"]
    ]
    table(
        220.5,
        136.8,
        59,
        26,
        ["年月日", "電力量(kWh)", "最大電力(kW)"],
        rows,
        [0.45, 0.28, 0.27],
        5.7,
    )
    note(
        6.5,
        179.4,
        70.6,
        11.3,
        [
            f"ピークは、{peak_text}に発生しています",
            (
                f"当該日を含む{'一週間' if week_days == 7 else week_label}の"
                "電力の使い方に注目してください"
            ),
        ],
    )
    note(
        96.2,
        179.5,
        81.9,
        11.2,
        [
            "年間を通じて日中を中心に電気を使用しており、",
            "かつ土・日曜日も使用している場合、",
            "特に太陽光発電システムの導入が効果的です",
        ],
        advice=True,
    )
    # 帳票No.7 項番10：最大電力・使用電力量説明。No.3 項番2と共通の固定文を使う。
    draw_notes(page.canvas, DEFAULT_NOTES, 197.0, 179.6, 81, 9, (5.5,))
    text(278, 190.5, "発行元：©東京電力エナジーパートナー株式会社", size=5.3, ha="right")
