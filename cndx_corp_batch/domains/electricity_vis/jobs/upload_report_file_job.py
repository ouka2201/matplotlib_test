import io
from typing import Optional

from cndx_corp_batch.common.context import BatchContext
from cndx_corp_batch.common.exceptions import BatchError
from cndx_corp_batch.domains.common_services.report_file_upload_service import (
    ReportFileUploadService,
)
from cndx_corp_batch.domains.electricity_vis.services.report_page_create_service import (
    ReportFileResult,
)
from cndx_corp_batch.jobs.base import BaseJob


class UploadReportFileJob(BaseJob):
    def __init__(self, context: BatchContext):
        super().__init__(context)
        self.context = context
        self.upload_service = ReportFileUploadService(
            config=context.config, logger=self.logger
        )

    def execute(
        self,
        report_results: list[ReportFileResult],
    ) -> dict[str, Optional[str]]:

        results = {}

        for r in report_results:
            upload_target_file = None
            try:
                if r.create_ret:
                    upload_target_file = self.upload_service.upload_pdf(
                        corp_number=r.corp_number,
                        pdf_stream=r.pdf_stream,
                        pdf_file_name=r.pdf_file_name,
                        repot_type_dir="electricity_vis",
                    )

            except Exception:
                self.logger.exception(
                    f"{r.creation_id}ファイルアップロード失敗しました。"
                )
            finally:
                results[r.creation_id] = upload_target_file

        return results
