from cndx_corp_batch.common.context import BatchContext
from cndx_corp_batch.common.db import get_session
from cndx_corp_batch.domains.cn_karte.services.cnkarte_snapshot_cleanup_service import (
    CnKarteSnapshotCleanupService,
)
from cndx_corp_batch.domains.repository.cn_ranking_snapshot_repository import (
    TCnRankingSnapshotRepository,
)
from cndx_corp_batch.domains.repository.cn_snapshot_repository import (
    TCnReportSnapshotRepository,
)
from cndx_corp_batch.jobs.base import BaseJob


class DeleteSnapshotJob(BaseJob):
    """
    作成済み・エラーとなった snapshot を論理削除する
    """

    def __init__(self, context: BatchContext):
        super().__init__(context)
        self.context = context

    def execute(self, delete_creation_ids: list[str]) -> None:
        logger = self.logger
        logger.info("後処理cleanup処理 start")

        if not delete_creation_ids:
            logger.warning("処理対象取得できないため、終了します。")
            return

        # session = self.context.db_session
        with get_session() as session:
            report_repo = TCnReportSnapshotRepository(session)
            rank_repo = TCnRankingSnapshotRepository(session)
            service = CnKarteSnapshotCleanupService(report_repo, rank_repo, logger)

            deleted_report_count, deleted_rank_count = service.cleanup_by_creation_ids(
                delete_creation_ids
            )

        logger.info(
            f"論理削除実行しました。report snapshot削除件数：{deleted_report_count}; rank snapshot削除件数：{deleted_rank_count}"
        )
