from cndx_corp_batch.common.context import BatchContext
from cndx_corp_batch.domains.common_services.tableau_refresh_service import (
    TableauRefreshService,
)
from cndx_corp_batch.domains.electricity_vis.config import ElectricVisJobConfig
from cndx_corp_batch.jobs.base import BaseJob


class RefreshDatasourceJob(BaseJob):
    def __init__(self, context: BatchContext):
        super().__init__(context)
        self.context = context
        self.config = ElectricVisJobConfig.from_env()

    def execute(self):
        logger = self.logger

        logger.info("電力見える化レポートバッチ【datasource refresh】job start")

        try:
            with self.context.tableau.signed_in() as tableau_server:
                service = TableauRefreshService(server=tableau_server, logger=logger)
                datasouce_name_list = {
                    self.config.datasouce_name_electric_row,
                    self.config.datasouce_name_electric_col,
                }
                service.refresh_report_datasources(
                    datasouce_name_list, report_type="電力見える化"
                )
                return True

        except Exception as e:
            logger.exception(
                "電力見える化レポートバッチ【datasource refresh】エラー終了"
            )
            return False
