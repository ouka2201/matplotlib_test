"""電力見える化レポートのレビュー観点を再現するケース別データを登録する。"""

import argparse
import json
from pathlib import Path

import pandas as pd

from .insert_test_data import SeedOptions, _quality_columns, seed_database
from ..domains.generate_all_power_report.services.database_source_service import DATE, POINT, SLOTS


CASES = {
    "standard": ("12か月・対象月の単独ピーク、通常レイアウト", "9-14,25-27,32-34,38-46,57-59,63"),
    "long_text": ("名義1300文字・住所255文字と環境依存文字", "5-6"),
    "daily_ties": ("対象月の異なる日と同じ日の最大電力同値", "14-21"),
    "monthly_ties": ("月間電力量・月間最大電力の同値と複数の最小月", "26-30,33-36"),
    "top50_ties": ("年内51枠の同値ピーク、50・51位境界、特定曜日・時間帯へ集中", "39-54"),
    "top50_month_counts": ("10か月に5回ずつTOP50が発生", "45-47,54"),
    "top50_weekday_counts": ("6曜日に8回ずつTOP50が発生", "48-50,54"),
    "top50_hour_counts": ("16時間帯に3回ずつTOP50が発生", "51-54"),
    "peak_first_week": ("対象期間の初日のピーク", "57-63"),
    "peak_last_week": ("対象月の最終日23:30のピーク", "57-63"),
    "short_history": ("直近90日だけの実績", "25-27,32-34,38-40,45-46,57-63"),
    "large_values": ("9桁の30分使用電力量", "13-14,19,27,34,40"),
    "leap_year": ("2月29日を含む366日分の実績", "38-40"),
}
CASES.update({
    f"week_{days}_days": (f"対象期間が{days}日で終わるロードカーブ", "57-63")
    for days in range(1, 8)
})
DEFAULT_CASES = tuple(name for name in CASES if name != "leap_year")


def case_start(name, start, end):
    if name in ("long_text", "daily_ties"):
        return end - pd.DateOffset(months=1)
    if name == "short_history":
        return end - pd.Timedelta(days=90)
    if name.startswith("week_"):
        return end - pd.Timedelta(days=int(name.split("_")[1]))
    return start


def review_rows(point, serial, start, end, options, settings, name):
    """各ケースの48枠を同じ基準値から生成する。保存単位はkWh。"""
    first = case_start(name, start, end)
    month = end - pd.DateOffset(months=1)
    previous_month = month - pd.DateOffset(months=1)
    high_frames = set()
    if name == "top50_ties":
        high_frames = {
            ((start + pd.Timedelta(days=7 * i)).strftime("%Y%m%d"), 20)
            for i in range(51)
        }
    elif name == "top50_month_counts":
        for month_start in pd.date_range(end - pd.DateOffset(months=10), end, freq="MS", inclusive="left"):
            high_frames.update(
                ((month_start + pd.Timedelta(days=i)).strftime("%Y%m%d"), 20)
                for i in range(5)
            )
    elif name == "top50_weekday_counts":
        days = pd.date_range(start, end, freq="D", inclusive="left")
        for weekday in range(7):
            high_frames.update(
                (day.strftime("%Y%m%d"), 20)
                for day in days[days.dayofweek == weekday][:8 if weekday < 6 else 2]
            )
    elif name == "top50_hour_counts":
        for hour in range(16):
            high_frames.update({(start.strftime("%Y%m%d"), 2 * hour),
                                (start.strftime("%Y%m%d"), 2 * hour + 1),
                                ((start + pd.Timedelta(days=1)).strftime("%Y%m%d"), 2 * hour)})
        high_frames.update({(start.strftime("%Y%m%d"), 32),
                            (start.strftime("%Y%m%d"), 34)})
    for date in pd.date_range(first, end, freq="D", inclusive="left"):
        values = ["0" if name == "monthly_ties" else "1"] * 48
        if name in ("standard", "long_text", "short_history", "leap_year"):
            if date == month + pd.Timedelta(days=14):
                values[34] = "100"
        elif name == "daily_ties":
            if date.day in (1, 23):
                values[2] = values[25] = "100"
        elif name == "monthly_ties":
            if date in (month, previous_month):
                values[0] = "100"
        elif name.startswith("top50_"):
            for slot in range(48):
                if (date.strftime("%Y%m%d"), slot) in high_frames:
                    values[slot] = "100"
        elif name == "large_values" and date == month + pd.Timedelta(days=14):
            values[34] = "999999999"
        elif name == "peak_first_week" and date == start:
            values[0] = "100"
        elif name == "peak_last_week" and date == end - pd.Timedelta(days=1):
            values[47] = "100"
        elif name.startswith("week_") and date == end - pd.Timedelta(days=1):
            values[47] = "100"
        yield {
            POINT: point,
            DATE: date.strftime("%Y%m%d"),
            **dict(zip(SLOTS, values, strict=True)),
            **{column: "0" for column in _quality_columns(settings)},
        }


def prepare_review_cases(settings, report_month, names=DEFAULT_CASES, *,
                         start_id=1000, point_prefix="999901", dry_run=False,
                         init_sqlite=False):
    """選択したケースを1トランザクションで登録し、確認用一覧を返す。"""
    if len(set(names)) != len(names) or any(name not in CASES for name in names):
        raise ValueError("ケース名が不正か重複しています")
    if not names:
        raise ValueError("ケースを1件以上指定してください")
    options = SeedOptions(
        report_month=report_month, count=len(names), start_id=start_id,
        point_prefix=point_prefix, dry_run=dry_run,
        init_sqlite=init_sqlite,
    )
    start, end = options.period()
    if "leap_year" in names and not any(
        day.month == 2 and day.day == 29
        for day in pd.date_range(start, end, freq="D", inclusive="left")
    ):
        raise ValueError("leap_yearは対象の12か月に2月29日を含む年月で指定してください")
    by_serial = dict(zip(range(start_id, start_id + len(names)), names, strict=True))

    def customer_values(serial, point, first, last, mapping):
        if by_serial[serial] != "long_text":
            return {}
        address_prefix = "東京都①Ⅲⅲ神塚—ー"
        return {
            mapping["customer_name"]: "㈱﨑濵" + "名" * 1297,
            mapping["address"]: address_prefix + "あ" * (255 - len(address_prefix)),
        }

    def daily_rows(point, serial, first, last, current_options, current_settings):
        return review_rows(
            point, serial, first, last, current_options, current_settings,
            by_serial[serial],
        )

    result = seed_database(
        settings, options, customer_values=customer_values,
        daily_rows_factory=daily_rows,
    )
    result["report_month"] = (end - pd.Timedelta(days=1)).strftime("%Y%m")
    result["cases"] = [
        {
            "case": name,
            "point": point_prefix + str(serial).zfill(22 - len(point_prefix)),
            "company_id": f"TEST{serial:010d}",
            "actual_start": case_start(name, start, end).strftime("%Y-%m-%d"),
            "actual_end": (end - pd.Timedelta(days=1)).strftime("%Y-%m-%d"),
            "review_rows": CASES[name][1],
            "condition": CASES[name][0],
        }
        for serial, name in by_serial.items()
    ]
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--list-cases", action="store_true")
    parser.add_argument("--db-config", type=Path)
    parser.add_argument("--report-month", help="対象年月（YYYYMMまたはYYYY-MM）")
    parser.add_argument("--cases", nargs="+", choices=tuple(CASES), default=DEFAULT_CASES)
    parser.add_argument("--start-id", type=int, default=1000)
    parser.add_argument("--point-prefix", default="999901")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--init-sqlite", action="store_true")
    parser.add_argument("--manifest", type=Path, default=Path("output/power_report_review_cases.json"))
    args = parser.parse_args(argv)
    if args.list_cases:
        for name, (condition, rows) in CASES.items():
            print(f"{name}: Excel {rows}行 / {condition}")
        return
    if args.db_config is None or args.report_month is None:
        parser.error("--db-configと--report-monthが必要です")
    settings = json.loads(args.db_config.read_text(encoding="utf-8-sig"))
    result = prepare_review_cases(
        settings, args.report_month, args.cases, start_id=args.start_id,
        point_prefix=args.point_prefix, dry_run=args.dry_run,
        init_sqlite=args.init_sqlite,
    )
    args.manifest.parent.mkdir(parents=True, exist_ok=True)
    args.manifest.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
