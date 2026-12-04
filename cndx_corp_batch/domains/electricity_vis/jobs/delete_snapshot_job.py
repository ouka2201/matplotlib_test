from cndx_corp_batch.common.context import BatchContext
from cndx_corp_batch.common.db import get_session
from cndx_corp_batch.domains.electricity_vis.services.electricity_vis_snapshot_cleanup_service import (
    ElectricityVisSnapshotCleanupService,
)
from cndx_corp_batch.domains.repository.elec_snapshot_repository import (
    ElectricityVisFlgSnapshotRepository,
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
        logger.info(
            "DeleteSnapshotJob start",
            # extra={"count": len(delete_creation_ids)},
        )

        if not delete_creation_ids:
            logger.info("処理対象取得できないため、終了します。")
            return

        # session = self.context.db_session
        with get_session() as session:
            repo = ElectricityVisFlgSnapshotRepository(session)
            service = ElectricityVisSnapshotCleanupService(repo, logger)

            service.cleanup_by_creation_ids(delete_creation_ids)

        logger.info(
            "snapshotの論理削除実行しました。",
            # extra={
            #     "deleted_count": deleted_count,
            #     "creation_id_count": len(delete_creation_ids),
            # },
        )
