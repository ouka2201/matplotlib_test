import tableauserverclient as TSC

from cndx_corp_batch.common.entity.t_report_storage_info_entity import (
    TReportStorageInfo,
)
from cndx_corp_batch.common.exceptions import BatchError
from cndx_corp_batch.domains.cn_karte.services.report_page_create_service import (
    ReportPageCreateService,
)
from cndx_corp_batch.jobs.base import BaseJob


class CreateReportPagesJob(BaseJob):

    def __init__(self, context):
        super().__init__(context)
        self.context = context
        self.service = ReportPageCreateService(context, self.logger)

    def execute(self, tableau_server: TSC.Server, targets: list[TReportStorageInfo]):
        self.logger.info("CNカルテのCreateReportPagesJob start")

        try:
            report_ret = self.service.create(tableau_server, targets)
            return report_ret

        except Exception as e:
            self.logger.exception("CNカルテのCreateReportPagesJob failed")
            raise BatchError("CNカルテのCreateReportPagesJob failed") from e
