from cndx_corp_batch.common.constants import ReportType
from cndx_corp_batch.common.db import get_session
from cndx_corp_batch.domains.common_services.update_error_report_service import (
    MarkWorkingReportsErrorService,
)
from cndx_corp_batch.jobs.base import BaseJob


class MarkWorkingElecVisReportsErrorJob(BaseJob):
    """
    WORKING 状態の電気可視化PDFを ERROR に更新する Job
    """

    def execute(self) -> list[str]:
        self.logger.info("レポートステータスをエラーに更新開始")

        with get_session() as session:
            service = MarkWorkingReportsErrorService(
                session=session,
                logger=self.logger,
            )
            creation_ids = service.execute(report_type=ReportType.ELEC_VISUAL_PDF)

        self.logger.info(f"エラー更新Job完了。対象件数：{len(creation_ids)}")

        return creation_ids
