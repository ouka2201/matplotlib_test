"""ページ寸法・仕様色・数値表示・共通注記の定義。"""

from decimal import ROUND_HALF_UP, Decimal
from typing import Any

# A4横の用紙から左右上下8mmの余白を除いた、外枠内の寸法。
WIDTH, HEIGHT = 281, 194
TITLE = "#00b0f0"
# 2ページ目の描画でも参照する共通色。
DURATION_BLUE = "#72a3c9"
# No.2の棒色は帳票出力項目仕様に合わせる。他のグラフの配色とは個別に管理する。
DAILY_BLUE = "#72a3c9"
DAILY_RED = "#e15759"
# 仕様書No.4（③月別使用電力量）の棒と最小値の点線に使う色。
ENERGY_BLUE = "#72a3c9"
ENERGY_RED = "#e15759"
# 仕様書No.5（④月別最大電力）の棒と契約電力の点線に使う色。
POWER_BLUE = "#72a3c9"
POWER_RED = "#e15759"
BLACK = "#202020"

TOP_BLUE = "#72a3c9"
TOP_RED = "#e15759"
LOAD_ORANGE = "#f28e2b"


# No.3・No.7で使用する、仕様書の共通注記。
DEFAULT_NOTES = (
    "最大電力とは30分ごとの需要電力の最大値のことです。また、使用電力量とは\n"
    "30分ごとの使用電力量を対象期間（月初〜月末）において合計した値のことです。\n"
    "この対象期間は、料金の算定期間とは異なる場合がありますのでご留意ください。"
)


def format_number(value: float) -> str:
    """帳票の電力・電力量を四捨五入し、整数の桁区切りで表示する。

    Args:
        value (float): 表示対象の電力（kW）または電力量（kWh）。

    Returns:
        str: 指数表記を使わない、桁区切りの電力値。
    """
    return f"{Decimal(str(value)).quantize(Decimal('1'), rounding=ROUND_HALF_UP):,}"


def fit_label(
    label: str, width: float, renderer: Any, properties: Any,
    overflow: str = "…", whole_words: bool = False,
) -> str:
    """STEP3の固定幅欄に合わせ、幅不足時は非表示・#・末尾省略にする。"""
    def fits(value: str) -> bool:
        measured = renderer.get_text_width_height_descent(value, properties, False)[0]
        return measured <= width

    if fits(label):
        return label
    if not overflow:
        return ""
    if overflow == "#":
        hash_width = renderer.get_text_width_height_descent("#", properties, False)[0]
        return "#" * max(0, int(width / hash_width))
    if not fits(overflow):
        return ""
    if whole_words:
        words = label.split(" ")
        while words and not fits(" ".join(words) + overflow):
            words.pop()
        return " ".join(words) + overflow
    low, high = 0, len(label)
    while low < high:
        middle = (low + high + 1) // 2
        if fits(label[:middle] + overflow):
            low = middle
        else:
            high = middle - 1
    return label[:low].rstrip() + overflow
