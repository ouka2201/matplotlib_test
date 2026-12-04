from cndx_corp_batch.common.constants import ReportStatus, ReportType
from cndx_corp_batch.common.context import BatchContext
from cndx_corp_batch.domains.cn_karte.config import CnkarteJobConfig
from cndx_corp_batch.domains.common_services.tableau_refresh_service import (
    TableauRefreshService,
)
from cndx_corp_batch.domains.repository.treport_repository import (
    ReportStorageRepository,
)
from cndx_corp_batch.jobs.base import BaseJob


class RefreshDatasourceJob(BaseJob):
    def __init__(self, context: BatchContext):
        super().__init__(context)
        self.context = context
        self.config = CnkarteJobConfig.from_env()

    def execute(self):
        logger = self.logger

        logger.info("CNカルテバッチ【datasource refresh】job start")

        try:
            with self.context.tableau.signed_in() as tableau_server:
                # try:
                #     current_user = tableau_server.users.get_by_id(tableau_server.user_id)
                #     logger.info("--------------------")
                #     logger.info(f"tableauサーバログインユーザ：{current_user.name}")
                # except Exception:
                #     logger.exception("Tableau login failed")
                #     raise
                # service = TableauRefreshService(
                #     server=tableau_server,
                #     config=self.config,
                #     logger=logger
                # )

                service = TableauRefreshService(server=tableau_server, logger=logger)
                datasouce_name_list = {self.config.datasouce_name}
                service.refresh_report_datasources(
                    datasouce_name_list, report_type="CNカルテ"
                )
                return True

        except Exception as e:
            logger.exception("CNカルテバッチ【datasource refresh】job エラー終了")
            return False
