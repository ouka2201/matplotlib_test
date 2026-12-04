from cndx_corp_batch.domains.repository.cn_ranking_snapshot_repository import (
    TCnRankingSnapshotRepository,
)
from cndx_corp_batch.domains.repository.cn_snapshot_repository import (
    TCnReportSnapshotRepository,
)


class CnKarteSnapshotCleanupService:
    def __init__(
        self,
        report_repo: TCnReportSnapshotRepository,
        ranking_repo: TCnRankingSnapshotRepository,
        logger,
    ):
        self.report_repo = report_repo
        self.ranking_repo = ranking_repo
        self.logger = logger

    def cleanup_by_creation_ids(
        self,
        creation_ids: list[str],
    ) -> int:
        if not creation_ids:
            self.logger.info("削除対象が空のため、処理をスキップします。")
            return 0

        deleted_report_count = self.report_repo.soft_delete_by_creation_ids(
            creation_ids
        )
        deleted_rank_count = self.ranking_repo.soft_delete_by_creation_ids(creation_ids)

        return deleted_report_count, deleted_rank_count
