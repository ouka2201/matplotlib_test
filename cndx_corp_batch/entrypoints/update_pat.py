from cndx_corp_batch.common.context import BatchContext
import sys

from cndx_corp_batch.common.logging import attach_file_logger, setup_logging
from cndx_corp_batch.domains.update_pat.update_pat_Job import UpdatePatJob
from cndx_corp_batch.common.config import load_config
from cndx_corp_batch.common.context import BatchContext


def main() -> int:
    config = load_config()
    context: BatchContext = BatchContext(config)
    setup_logging(context.batch_id, context.batch_name)

    try:
        attach_file_logger(context.batch_id, context.batch_name)
        UpdatePatJob(context).run()
        return 0
    except Exception:
        context.logger.error("patの期限更新が失敗しました。")
        return 1


if __name__ == "__main__":
    sys.exit(main())

