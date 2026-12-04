# app/context.py
import uuid
from contextlib import contextmanager

from cndx_corp_batch.common.config import BatchConfig
from cndx_corp_batch.common.db import get_session, init_db
from cndx_corp_batch.common.logger import BatchLogger
from cndx_corp_batch.common.tableau import TableauClient
from cndx_corp_batch.domains.common_services.file_upload_service import (
    FileUploadService,
)


class BatchContext:
    def __init__(self, config: BatchConfig):

        self.batch_id = str(uuid.uuid4())
        self.batch_name = config.batch_name
        # self.correlation_id = self.batch_id  # 画面指示との紐づけ必要じゃないので不要かも
        self.config = config

        self.logger = BatchLogger(
            batch_id=self.batch_id,
            batch_name=self.batch_name,
        )

        if config.batch_name in ('cn-karte-batch', 'electric-vis-batch'):
            self.tableau = TableauClient(config.batch_name, config.tableau)
        self.file_upload = FileUploadService()

        init_db(config.db_url)
        # self.db_session = get_session()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        if exc:
            self.logger.exception("Batch failed", exc_info=exc)
        # self.close()

    def close(self):
        if self.db_session:
            self.db_session.close()

    # @contextmanager
    # def transaction(self):
    #     try:
    #         yield self.db_session
    #         self.db_session.commit()
    #     except Exception:
    #         self.db_session.rollback()
    #         raise

    def transaction(self):
        return self.db_session.begin()
