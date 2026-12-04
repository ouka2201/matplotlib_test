from datetime import datetime

from cndx_corp_batch.common.context import BatchContext
from cndx_corp_batch.domains.common_services.delete_old_log import (
    cleanup_all_logs,
    cleanup_old_logs,
    delete_old_logs,
)
from cndx_corp_batch.jobs.base import BaseJob


class DeleteOldFileJob(BaseJob):
    """
    古くなったファイル削除する
    """

    def __init__(self, context: BatchContext):
        super().__init__(context)
        self.context = context

    def execute(self) -> None:
        logger = self.logger
        logger.info("旧ファイル削除処理 start")

        today = datetime.now().strftime("%Y%m%d")
        delete_old_logs(base_dir="/bd-fs-mnt/TenantShare/log/batch", cutoff_date=today)

        RETENTION_DAYS = 30
        # cleanup_old_logs(RETENTION_DAYS, BASE_LOG_DIR)

        logger.info(f"旧ファイル削除処理")
