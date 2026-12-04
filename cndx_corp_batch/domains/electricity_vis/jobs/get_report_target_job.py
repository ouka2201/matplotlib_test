from cndx_corp_batch.common.constants import ReportType
from cndx_corp_batch.common.context import BatchContext
from cndx_corp_batch.common.entity.t_report_storage_info_entity import (
    TReportStorageInfo,
)
from cndx_corp_batch.domains.cn_karte.services.report_page_create_service import (
    ReportFileResult,
)
from cndx_corp_batch.domains.common_services.get_report_target_service import (
    ReportTargetsGetService,
)
from cndx_corp_batch.domains.common_services.report_storage_update_service import (
    ReportStorageUpdateService,
)
from cndx_corp_batch.domains.repository.treport_repository import (
    ReportStorageRepository,
)
from cndx_corp_batch.jobs.base import BaseJob


class GetReportTargetJob(BaseJob):
    def __init__(self, context: BatchContext):
        super().__init__(context)
        self.context = context

    def execute(self) -> list[TReportStorageInfo]:
        logger = self.logger

        logger.info("処理対象取得処理開始...")

        service = ReportTargetsGetService(self.context, logger)

        report_targes = service.get_report_target(ReportType.ELEC_VISUAL_PDF)

        return report_targes
