from typing import List

from cndx_corp_batch.common.context import BatchContext
from cndx_corp_batch.common.logging import attach_file_logger
from cndx_corp_batch.domains.cn_karte.jobs.create_report_pages_job import (
    CreateReportPagesJob,
)
from cndx_corp_batch.domains.cn_karte.jobs.delete_old_file import DeleteOldFileJob
from cndx_corp_batch.domains.cn_karte.jobs.delete_snapshot_job import DeleteSnapshotJob
from cndx_corp_batch.domains.cn_karte.jobs.get_report_target_job import (
    GetReportTargetJob,
)
from cndx_corp_batch.domains.cn_karte.jobs.refresh_tableau_datasource_job import (
    RefreshDatasourceJob,
)
from cndx_corp_batch.domains.cn_karte.jobs.update_error_report_job import (
    MarkWorkingCnKarteReportsErrorJob,
)
from cndx_corp_batch.domains.cn_karte.jobs.update_report_storage_job import (
    UpdateReportStorageJob,
)
from cndx_corp_batch.domains.cn_karte.jobs.upload_report_file_job import (
    UploadReportFileJob,
)
from cndx_corp_batch.domains.cn_karte.services.report_page_create_service import (
    ReportFileResult,
)
from cndx_corp_batch.jobs.base import BaseJob


class CnKarteOrchestratorJob(BaseJob):
    def __init__(self, context: BatchContext):
        super().__init__(context)
        self.context = context

        self.get_job = GetReportTargetJob(context)
        self.refresh_job = RefreshDatasourceJob(context)
        self.create_job = CreateReportPagesJob(context)
        self.upload_job = UploadReportFileJob(context)
        self.update_job = UpdateReportStorageJob(context)
        self.delete_job = DeleteSnapshotJob(context)
        self.update_error_job = MarkWorkingCnKarteReportsErrorJob(context)
        self.delete_file_job = DeleteOldFileJob(context)

    def execute(self):
        self.logger.info("CNカルテバッチ実行開始。")

        # 処理対象取得ジョブ
        report_targets = self.get_job.run()
        if not report_targets or len(report_targets) == 0:
            self.logger.warning("処理対象取得できないため、終了します。")
            self.logger.info("CNカルテバッチ実行完了。")
            return

        self.logger.info(f"CNカルテバッチ処理件数：{len(report_targets)}件。")
        attach_file_logger(self.context.batch_id, self.context.batch_name)

        # Tableau datasource refresh
        refresh_ret: bool = self.refresh_job.run()
        if refresh_ret:
            with self.context.tableau.signed_in() as server:
                for report_result in self.create_job.run(server, report_targets):
                    # ② PDF生成済み 1件

                    target_reports = [report_result]
                    # ③ アップロード
                    upload_results = self.upload_job.run(target_reports)

                    # ④ DB更新（1件）
                    creation_ids = self.update_job.run(
                        target_reports=target_reports,
                        upload_results=upload_results,
                    )
        else:
            creation_ids = self.update_error_job.run()

        # Snapshot 削除（成功失敗関係なく）
        self.delete_job.run(creation_ids)

        # ableau datasource refresh
        # refresh_ret:bool = self.refresh_job.run()

        # if refresh_ret:
        #     # PDF 作成（PDF stream / png を生成）
        #     target_reports: List[ReportFileResult] = self.create_job.run()

        #     # PDF アップロード
        #     upload_results = self.upload_job.run(target_reports)

        #     # ④ DB 更新（成功・失敗を反映）
        #     delete_creation_ids = self.update_job.run(
        #         target_reports=target_reports,
        #         upload_results=upload_results,
        #     )
        # else:
        #     delete_creation_ids = self.update_error_job.run()

        # ファイル削除ジョブ
        # self.delete_file_job.run()

        self.logger.info("CNカルテバッチ実行完了。")
