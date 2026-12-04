from typing import List

from cndx_corp_batch.common.context import BatchContext
from cndx_corp_batch.common.logging import attach_file_logger
from cndx_corp_batch.domains.electricity_vis.jobs.create_report_pages_job import (
    CreateReportPagesJob,
)
from cndx_corp_batch.domains.electricity_vis.jobs.delete_snapshot_job import (
    DeleteSnapshotJob,
)
from cndx_corp_batch.domains.electricity_vis.jobs.get_report_target_job import (
    GetReportTargetJob,
)
from cndx_corp_batch.domains.electricity_vis.jobs.refresh_tableau_datasource_job import (
    RefreshDatasourceJob,
)
from cndx_corp_batch.domains.electricity_vis.jobs.update_error_report_job import (
    MarkWorkingElecVisReportsErrorJob,
)
from cndx_corp_batch.domains.electricity_vis.jobs.update_report_storage_job import (
    UpdateReportStorageJob,
)
from cndx_corp_batch.domains.electricity_vis.jobs.upload_report_file_job import (
    UploadReportFileJob,
)
from cndx_corp_batch.domains.electricity_vis.services.report_page_create_service import (
    ReportFileResult,
)
from cndx_corp_batch.jobs.base import BaseJob


class ElectricVisOrchestratorJob(BaseJob):
    def __init__(self, context: BatchContext):
        super().__init__(context)
        self.context = context

        self.get_job = GetReportTargetJob(context)
        self.refresh_job = RefreshDatasourceJob(context)
        self.create_job = CreateReportPagesJob(context)
        self.upload_job = UploadReportFileJob(context)
        self.update_job = UpdateReportStorageJob(context)
        self.delete_job = DeleteSnapshotJob(context)
        self.update_error_job = MarkWorkingElecVisReportsErrorJob(context)

    def execute(self):
        self.logger.info("電力見える化レポートバッチ実行開始。")

        try:
            # 処理対象取得ジョブ
            report_targets = self.get_job.run()
            if not report_targets or len(report_targets) == 0:
                self.logger.warning("処理対象取得できないため、終了します。")
                self.logger.info("電力見える化レポートバッチ実行完了。")
                return

            self.logger.info(
                f"電力見える化レポートバッチ処理件数：{len(report_targets)}件。"
            )
            attach_file_logger(self.context.batch_id, self.context.batch_name)

            # ① Tableau datasource refresh
            refresh_ret: bool = self.refresh_job.run()

            if refresh_ret:
                with self.context.tableau.signed_in() as server:
                    for report_result in self.create_job.run(server, report_targets):
                        # PDF生成済み 1件

                        target_reports = [report_result]
                        # アップロード
                        upload_results = self.upload_job.run(target_reports)

                        # DB更新（1件）
                        creation_ids = self.update_job.run(
                            target_reports=target_reports,
                            upload_results=upload_results,
                        )
            else:
                creation_ids = self.update_error_job.run()
        except Exception as e:
            self.logger.exception(e)
        finally:
            # ⑤ Snapshot 削除（成功失敗関係なく）
            self.delete_job.run(creation_ids)

        self.logger.info("電力見える化レポートバッチ実行完了。")
