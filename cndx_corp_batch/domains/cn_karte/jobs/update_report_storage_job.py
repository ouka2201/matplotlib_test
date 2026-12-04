from typing import Optional

from cndx_corp_batch.common.constants import ReportType
from cndx_corp_batch.common.context import BatchContext
from cndx_corp_batch.common.db import get_session
from cndx_corp_batch.domains.cn_karte.services.report_page_create_service import (
    ReportFileResult,
)
from cndx_corp_batch.domains.common_services.report_storage_update_service import (
    ReportStorageUpdateService,
)
from cndx_corp_batch.domains.repository.treport_repository import (
    ReportStorageRepository,
)
from cndx_corp_batch.jobs.base import BaseJob


class UpdateReportStorageJob(BaseJob):
    def __init__(self, context: BatchContext):
        super().__init__(context)
        self.context = context

    def execute_one(
        self, target_report: ReportFileResult, upload_file_path: Optional[str]
    ) -> str:
        logger = self.logger

        logger.info("レポート格納情報更新処理開始...")

        if not target_report:
            logger.warning("処理対象取得されていないため、終了します。")
            return []

        with get_session() as session:
            repo = ReportStorageRepository(session)
            service = ReportStorageUpdateService(session, repo, logger)

            # delete_creation_ids = service.update_from_results(target_reports, upload_results)

            creation_id = service.update_from_result(
                target_report,
                upload_file_path,
                report_type=ReportType.CN_REPORT_PDF,
                batch_id=self.context.batch_id,
            )

        logger.info(f"レポート格納情報更新処理完了。対象：{creation_id}")

        return creation_id

    def execute(
        self, target_reports: list[ReportFileResult], upload_results: dict[str, bool]
    ) -> list[str]:
        logger = self.logger

        logger.info("レポート格納情報更新処理開始...")

        if not target_reports:
            logger.warning("処理対象取得されていないため、終了します。")
            return []

        with get_session() as session:
            # session = self.context.db_session
            repo = ReportStorageRepository(session)
            service = ReportStorageUpdateService(session, repo, logger)

            # delete_creation_ids = service.update_from_results(target_reports, upload_results)

            creation_ids = service.update_from_results(
                target_reports,
                upload_results,
                report_type=ReportType.CN_REPORT_PDF,
                batch_id=self.context.batch_id,
            )

        logger.info(f"レポート格納情報更新処理完了。対象：{creation_ids[0]}")

        return creation_ids
