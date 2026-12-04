import tableauserverclient as TSC

from cndx_corp_batch.common.entity.t_report_storage_info_entity import (
    TReportStorageInfo,
)
from cndx_corp_batch.common.exceptions import BatchError
from cndx_corp_batch.domains.electricity_vis.config import ElectricVisJobConfig
from cndx_corp_batch.domains.electricity_vis.services.report_page_create_service import (
    ReportPageCreateService,
)
from cndx_corp_batch.jobs.base import BaseJob


class CreateReportPagesJob(BaseJob):

    def __init__(self, context):
        super().__init__(context)
        self.context = context
        self.service = ReportPageCreateService(context, self.logger)

    def execute_bk(self, targets: list[TReportStorageInfo]):
        self.logger.info("CreateReportPagesJob start")

        try:
            with self.context.tableau.signed_in() as server:
                return self.service.create(server, targets)

        except Exception as e:
            self.logger.exception("CreateReportPagesJob failed")
            raise BatchError("CreateReportPagesJob failed") from e

    def execute(self, tableau_server: TSC.Server, targets: list[TReportStorageInfo]):
        self.logger.info("CreateReportPagesJob start")

        try:
            report_ret = self.service.create(tableau_server, targets)
            return report_ret

        except Exception as e:
            self.logger.exception("CreateReportPagesJob failed")
            raise BatchError("CreateReportPagesJob failed") from e
