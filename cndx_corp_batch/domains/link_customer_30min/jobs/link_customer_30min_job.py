import getpass
from collections.abc import Iterator
from datetime import date

from sqlalchemy import bindparam, text
from sqlalchemy.exc import DataError, IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.sql.elements import TextClause

from cndx_corp_batch.common.context import BatchContext
from cndx_corp_batch.common.db import get_session
from cndx_corp_batch.common.query import load_sql_file
from cndx_corp_batch.common.time import calc_offset_month, get_current_time, month_end
from cndx_corp_batch.jobs.base import BaseJob


class LinkCustomer30MinJob(BaseJob):
    """BLMMVMVBUILDING：取込済みの30分値をLecMocの顧客情報に紐付ける。"""

    def __init__(
        self,
        context: BatchContext,
        batch_date: date | None = None,
        batch_size: int = 1000,
    ) -> None:
        super().__init__(context)
        if batch_size <= 0:
            raise ValueError("取得件数は1以上を指定してください。")
        self.batch_size = batch_size
        # 更新仕様No.1・2：15日までは3か月前、16日以降は2か月前を対象とする。
        self.batch_date = batch_date or get_current_time().date()
        target = calc_offset_month(
            self.batch_date,
            self.context.config.cut_off_day,
            self.context.config.report_month_offset_before,
            self.context.config.report_month_offset_after,
        ).replace(day=1)
        self.params = {
            "target_year_month": target.strftime("%Y%m"),
            "start_date": target.strftime("%Y%m%d"),
            "end_date": month_end(target).strftime("%Y%m%d"),
            "executed_by": getpass.getuser(),
            "batch_size": batch_size,
        }
        self.select_targets = text(load_sql_file("select_customer_30min_targets.sql"))
        self.upsert_data = self._point_query("upsert_customer_30min.sql")
        self.update_linked = self._point_query("update_customer_30min_linked.sql")
        self.update_error = text(load_sql_file("update_customer_30min_error.sql"))

    @staticmethod
    def _point_query(filename: str) -> TextClause:
        return text(load_sql_file(filename)).bindparams(
            bindparam("supply_points", expanding=True)
        )

    def execute(self) -> int:
        linked_count = 0
        last_point = ""
        page_number = 0
        while True:
            points = []
            try:
                # 処理2～4：管理行をロックし、生データと紐付け日時を確定する。
                with get_session() as session:
                    params = {**self.params, "last_point": last_point}
                    points = (
                        session.execute(self.select_targets, params).scalars().all()
                    )
                    if not points:
                        break
                    page_number += 1
                    params.update(
                        supply_points=points,
                        current_time=get_current_time().replace(tzinfo=None),
                    )
                    linked = self._link_points(session, params)
                linked_count += len(linked)
                # 結合先が不足する行は未紐付けのまま残し、同一実行内での再取得を避ける。
                last_point = points[-1]
                self.logger.info(
                    "30分値紐付け%s回目完了 取得件数=%s"
                    "紐付け件数=%s 保留件数=%s 累計紐付け件数=%s",
                    page_number,
                    len(points),
                    len(linked),
                    len(points) - len(linked),
                    linked_count,
                )
                if len(linked) != len(points):
                    self.logger.warning(
                        "結合先データがないため紐付けを保留しました。"
                        "対象年月=%s 件数=%s",
                        self.params["target_year_month"],
                        len(points) - len(linked),
                    )
            except Exception as exc:
                if points and isinstance(exc, (DataError, IntegrityError)):
                    self._record_errors(params, exc)
                self.logger.exception(
                    "30分値データ連携で例外が発生しました。対象年月=%s 取得件数=%s",
                    self.params["target_year_month"],
                    len(points),
                )
                # 例外発生時は後続処理を行わず終了する。
                raise
        self.logger.info(
            "顧客情報と30分値データの紐付け完了。実行回数=%s 件数=%s",
            page_number,
            linked_count,
        )
        return linked_count

    def _link_points(self, session: Session, params: dict) -> set[str]:
        linked = set(session.execute(self.upsert_data, params).scalars())
        if linked:
            session.execute(self.update_linked, {**params, "supply_points": sorted(linked)})
        return linked

    def _failed_points(
        self, session: Session, params: dict, error: DataError | IntegrityError
    ) -> Iterator[tuple[str, str]]:
        points = params["supply_points"]
        if len(points) == 1:
            yield points[0], str(error.orig)[:100]
            return

        # 失敗した範囲だけ二分し、正常な範囲の試行も必ず取り消す。
        mid = len(points) // 2
        for group in (points[:mid], points[mid:]):
            subset = {**params, "supply_points": group}
            try:
                with session.begin_nested() as probe:
                    self._link_points(session, subset)
                    probe.rollback()
            except (DataError, IntegrityError) as exc:
                yield from self._failed_points(session, subset, exc)

    def _record_errors(self, params: dict, error: DataError | IntegrityError) -> None:
        # 更新仕様No.6：単独で失敗した地点のみ別トランザクションで記録する。
        try:
            with get_session() as session:
                failures = list(self._failed_points(session, params, error))
                if not failures:
                    self.logger.warning("地点単独でエラーが再現しないため、取込管理を更新しません。")
                    return
                self.logger.info("紐付けエラー対象地点=%s", ",".join(p for p, _ in failures))
                now = get_current_time().replace(tzinfo=None)
                session.execute(
                    self.update_error,
                    [
                        {**self.params, "supply_point": point, "error_message": message, "current_time": now}
                        for point, message in failures
                    ],
                )
        except Exception:
            self.logger.exception(
                "30分値取込管理への紐付けエラーの記録に失敗しました。"
                "対象年月=%s",
                self.params["target_year_month"],
            )
