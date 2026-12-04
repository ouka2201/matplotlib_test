from typing import List
from cndx_corp_batch.common.context import BatchContext
from cndx_corp_batch.common.logging import attach_file_logger
from cndx_corp_batch.domains.update_pat.sigin_pat_job import SigninPatJob
from cndx_corp_batch.jobs.base import BaseJob


class UpdatePatJob(BaseJob):
    def __init__(self, context: BatchContext):
        super().__init__(context)
        self.context = context
        self.signin_job = SigninPatJob(context)

    def execute(self):
        self.logger.info("PATの更新バッチ実行開始。")
        
        self.signin_job.run()
        
        self.logger.info("PATの更新バッチ実行完了。")

