import io
from typing import Optional

from cndx_corp_batch.common.context import BatchContext
from cndx_corp_batch.common.exceptions import BatchError
from cndx_corp_batch.domains.cn_karte.services.report_page_create_service import (
    ReportFileResult,
)
from cndx_corp_batch.domains.common_services.report_file_upload_service import (
    ReportFileUploadService,
)
from cndx_corp_batch.jobs.base import BaseJob


class UploadReportFileJob(BaseJob):
    def __init__(self, context: BatchContext):
        super().__init__(context)
        self.context = context
        self.upload_service = ReportFileUploadService(
            # file_upload=context.file_upload,
            config=context.config,
            logger=self.logger,
        )

    def execute_one(
        self,
        report_result: ReportFileResult,
    ) -> str:

        upload_target_file = None
        try:
            if report_result.create_ret:
                upload_target_file = self.upload_service.upload_pdf(
                    corp_number=report_result.corp_number,
                    pdf_stream=report_result.pdf_stream,
                    pdf_file_name=report_result.pdf_file_name,
                    repot_type_dir="cn_profile",
                )

        except Exception:
            self.logger.exception(
                f"{report_result.creation_id}ファイルアップロード失敗しました。"
            )

        return upload_target_file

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
                        repot_type_dir="cn_profile",
                    )

            except Exception:
                self.logger.exception(
                    f"{r.creation_id}ファイルアップロード失敗しました。"
                )
            finally:
                results[r.creation_id] = upload_target_file

        return results
