"""バッチ設計書_定期削除の物理削除処理。"""

import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

from sqlalchemy import text

from cndx_corp_batch.common.db import get_session
from cndx_corp_batch.common.time import calc_offset_month
from cndx_corp_batch.jobs.base import BaseJob

PAGE_SIZE = 1000
DELETE_SIZE = 10000


def months_before(value: datetime, months: int) -> datetime:
    """指定した月数だけ日時を戻す。

    戻した先に同じ日がない場合は、PostgreSQLの月減算と同じく月末を使う。

    Args:
        value: 基準となる日時。
        months: 戻す月数。

    Returns:
        月数を戻した日時。
    """
    import calendar

    year, month = divmod(value.year * 12 + value.month - 1 - months, 12)
    month += 1
    return value.replace(
        year=year, month=month, day=min(value.day, calendar.monthrange(year, month)[1])
    )


def _delete_file(path: str | None) -> None:
    """パスで指定されたZIPファイルを削除する。

    Args:
        path: 削除するファイルのパス。空の場合は何もしない。

    Raises:
        ValueError: パスが絶対パスでない、またはZIPファイルを指していない場合。
    """
    if not path:
        return
    target = Path(path)
    if target.suffix.lower() != ".zip" or not target.is_absolute():
        raise ValueError(f"削除対象のZIPパスが不正です: {path}")
    target.unlink(missing_ok=True)


def _delete_zip_rows(
    logger, table: str, key: tuple[str, ...], cutoff: datetime | str, cutoff_column: str
) -> None:
    """期限切れのZIPファイルとDB行を削除する。

    ファイルを先に削除し、再実行時には削除済みのファイルも許容する。

    Args:
        logger: Job名を含むログ出力先。
        table: 管理テーブルの物理名。
        key: DB行を識別する列名。
        cutoff: 削除対象を判定する境界日時または対象年月。
        cutoff_column: 境界値と比較する列名。
    """

    def delete_one(row):
        """対象のファイルを削除してから、対応するDB行を削除する。

        Args:
            row: 主キー列とファイルパスを含むDB行。
        """
        values = tuple(row[column] for column in key)
        _delete_file(row["file_path"])
        where = " AND ".join(f"{column} = :key_{i}" for i, column in enumerate(key))
        params = {
            "cutoff": cutoff,
            **{f"key_{i}": value for i, value in enumerate(values)},
        }
        with get_session() as session:
            session.execute(
                text(
                    f"DELETE FROM db_corp.{table} WHERE {where} "
                    f"AND {cutoff_column} < :cutoff"
                ),
                params,
            )

    cursor = None
    while True:
        order = ", ".join(key)
        after = (
            ""
            if cursor is None
            else "AND ("
            + order
            + ") > ("
            + ", ".join(f":key_{i}" for i in range(len(key)))
            + ")"
        )
        params = {"cutoff": cutoff, "limit": PAGE_SIZE}
        if cursor is not None:
            params.update({f"key_{i}": value for i, value in enumerate(cursor)})
        query = text(
            f"SELECT {order}, file_path FROM db_corp.{table} "
            f"WHERE {cutoff_column} < :cutoff {after} ORDER BY {order} LIMIT :limit"
        )
        with get_session() as session:
            rows = session.execute(query, params).mappings().all()
        if not rows:
            break
        cursor = tuple(rows[-1][column] for column in key)
        with ThreadPoolExecutor(max_workers=os.cpu_count() or 1) as pool:
            list(pool.map(delete_one, rows))
        logger.info("%s: %d件処理", table, len(rows))


def _delete_old_rows(logger, table: str, column: str, cutoff: str) -> None:
    """期限切れのDB行を一定件数ずつ削除する。

    Args:
        logger: Job名を含むログ出力先。
        table: 削除対象テーブルの物理名。
        column: 境界値と比較する列名。
        cutoff: 削除対象を判定する年月または年月日。
    """
    # ctidはパーティション間で重複するため、格納先のtableoidと組にして照合する。
    query = text(
        f"DELETE FROM db_corp.{table} WHERE {column} < :cutoff "
        f"AND (tableoid, ctid) IN ("
        f"SELECT tableoid, ctid FROM db_corp.{table} WHERE {column} < :cutoff LIMIT :limit)"
    )
    total = 0
    while True:
        with get_session() as session:
            count = session.execute(
                query, {"cutoff": cutoff, "limit": DELETE_SIZE}
            ).rowcount
        total += count
        if count < DELETE_SIZE:
            break
    logger.info("%s: %d件削除", table, total)


class PeriodicDeleteJob(BaseJob):
    """保持期間を過ぎたZIPファイルとDB行を物理削除する。"""

    def __init__(self, context, batch_at: datetime):
        """削除基準となる実行日時を設定する。

        Args:
            context: DB接続とログ出力に使うバッチコンテキスト。
            batch_at: バッチ実行日時。設定された切替日と月数で計算基準を補正する。

        Raises:
            TypeError: 基準日時がdatetimeでない場合。
        """
        super().__init__(context)
        if not isinstance(batch_at, datetime):
            raise TypeError("batch_at は datetime を指定してください")
        self.batch_at = batch_at

    def execute(self) -> None:
        """設計書の処理順で期限切れのデータを物理削除する。

        取込・レポート作成と同じ切替日と月数で対象の基準日時を決める。
        境界日時または境界年月と同じ値のデータは削除しない。
        """
        reference_at = calc_offset_month(
            self.batch_at,
            self.context.config.cut_off_day,
            self.context.config.report_month_offset_before,
            self.context.config.report_month_offset_after,
        )
        two_years = months_before(reference_at, 24)
        five_years = months_before(reference_at, 60)
        six_months = months_before(reference_at, 6)

        # 担当者別電力見える化レポート管理情報
        _delete_zip_rows(
            self.logger,
            "t_user_power_report_mng_info",
            ("file_id",),
            two_years.strftime("%Y%m"),
            "target_year_month",
        )
        # 電力見える化レポート管理情報
        _delete_old_rows(
            self.logger,
            "t_power_report_mng_info",
            "target_year_month",
            two_years.strftime("%Y%m"),
        )
        # EPデータ参照基盤30分値
        _delete_old_rows(
            self.logger,
            "t_ep_electricity_data_30min",
            "t01_get_ymd",
            five_years.strftime("%Y%m%d"),
        )
        # 30分値取込管理
        _delete_old_rows(
            self.logger,
            "t_30min_import_mng",
            "target_year_month",
            five_years.strftime("%Y%m"),
        )
        # 過去分ARVEお客さま情報
        _delete_old_rows(
            self.logger,
            "t_historical_arve_customer_info",
            "acquisition_year_month",
            six_months.strftime("%Y%m"),
        )
