"""バッチ処理内容定義書6／帳票出力項目仕様説明書_No.0：契約情報設定。"""

from matplotlib.patches import Rectangle

from ..styles import WIDTH

HEADER_BLUE = "#41aed6"
HEADER_CENTER_BLUE = "#6ebadc"
LABEL_BLUE = "#41aed6"
TEXT_COLOR = "#000000"


def draw_no0(page, config):
    """No.0のタイトル帯と契約情報を、既存のページFigureに描画する。

    左上を原点とし、位置と寸法をmm単位で指定する。契約情報の文字幅を
    実測し、必要に応じて縮小する。名義と住所が収まらなければ末尾を省略する。
    Figureの作成・保存はページ側で行う。

    Args:
        page (FirstPageCanvas): 1ページ目の共通描画先。
        config (dict): customer_name、address、customer_number、contract_kwが必須。
            is_sampleがTrueの場合は「架空データ」を表示する。

    Raises:
        ValueError: 名義・住所以外の値が5.4pt以上で収まらない場合。
        KeyError: 必須の契約設定がない場合。
    """
    canvas = page.canvas
    # タイトル帯と白い細線。寸法は完成した帳票上のmmで指定する。
    canvas.add_patch(
        Rectangle((0.85, 0.85), 138.8, 17.2, facecolor=HEADER_BLUE, edgecolor="none")
    )
    canvas.add_patch(
        Rectangle(
            (0.85, 4.9), 138.8, 9.1, facecolor=HEADER_CENTER_BLUE, edgecolor="none"
        )
    )
    for y in (4.22, 14.66):
        canvas.add_patch(
            Rectangle((0.85, y), 138.8, 0.65, facecolor="white", edgecolor="none")
        )
    canvas.text(
        70.25,
        9.4,
        "電力使用状況見える化レポート",
        ha="center",
        va="center",
        fontsize=11.5,
        fontweight="bold",
        color="#101010",
    )
    customer_number = str(config["customer_number"])
    # ARVEの16桁は事業所コード3桁とお客さま番号13桁で表示する。
    if (
        len(customer_number) == 16
        and customer_number.isascii()
        and customer_number.isdigit()
    ):
        customer_number = f"{customer_number[:3]}-{customer_number[3:]}"
    rows = [
        ("ご契約名義", str(config["customer_name"])),
        ("ご契約住所", str(config["address"])),
        ("お客さま番号", customer_number),
        ("契約電力", f'{float(config["contract_kw"]):,.0f}kW'),
    ]
    value_texts = []
    # 青いラベルと契約情報の値を対応させ、4行を同じ間隔で並べる。
    for index, (label, value) in enumerate(rows):
        top = 21.75 + index * 8.42
        canvas.add_patch(
            Rectangle((7.05, top), 23.35, 7.75, facecolor=LABEL_BLUE, edgecolor="none")
        )
        canvas.text(
            8.1,
            top + 3.875,
            label,
            ha="left",
            va="center",
            fontsize=7.2,
            fontweight="bold",
            color="white",
        )
        value_texts.append(
            canvas.text(
                31.8,
                top + 3.875,
                value,
                ha="left",
                va="center",
                fontsize=7.7,
                fontweight="normal",
                color=TEXT_COLOR,
            )
        )
    if config.get("is_sample", False):
        canvas.text(
            136.9875,
            56.5284,
            "架空データ",
            ha="right",
            va="center",
            fontsize=5.2,
            color="#778d97",
        )

    # HTMLでは画像内の文字を検査できないため、右余白までの幅をここで実測する。
    page.fig.canvas.draw()
    renderer = page.fig.canvas.get_renderer()
    available_width = canvas.get_window_extent(renderer).width * 103.97 / WIDTH
    for index, text in enumerate(value_texts):
        width = text.get_window_extent(renderer).width
        if width > available_width:
            size = text.get_fontsize() * available_width / width * 0.98
            if size < 5.4:
                if index >= 2:
                    raise ValueError("No.0の契約情報が長すぎます")
                text.set_fontsize(5.4)
                original = text.get_text()
                low, high = 0, len(original)
                while low < high:
                    middle = (low + high + 1) // 2
                    text.set_text(original[:middle] + "...")
                    if text.get_window_extent(renderer).width <= available_width:
                        low = middle
                    else:
                        high = middle - 1
                text.set_text(original[:low] + "...")
            else:
                text.set_fontsize(size)
