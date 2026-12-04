from cndx_corp_batch.domains.repository.elec_snapshot_repository import (
    ElectricityVisFlgSnapshotRepository,
)


class ElectricityVisSnapshotCleanupService:
    def __init__(
        self,
        repo: ElectricityVisFlgSnapshotRepository,
        logger,
    ):
        self.repo = repo
        self.logger = logger

    def cleanup_by_creation_ids(
        self,
        creation_ids: list[str],
    ) -> int:
        if not creation_ids:
            self.logger.info("削除対象が空のため、処理をスキップします。")
            return 0

        deleted_count = self.repo.soft_delete_by_creation_ids(creation_ids)

        return deleted_count
