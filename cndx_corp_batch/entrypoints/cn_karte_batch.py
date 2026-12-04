import sys

from cndx_corp_batch.common.config import load_config
from cndx_corp_batch.common.context import BatchContext
from cndx_corp_batch.common.logging import setup_logging
from cndx_corp_batch.domains.cn_karte.jobs.cn_karte_Job import CnKarteOrchestratorJob


def main() -> int:
    config = load_config()
    context: BatchContext = BatchContext(config)
    setup_logging(context.batch_id, context.batch_name)

    try:
        CnKarteOrchestratorJob(context).run()
        return 0
    except Exception:
        context.logger.error("CNカルテ作成失敗しました。")
        return 1
    # finally:
    #     context.close()


if __name__ == "__main__":
    sys.exit(main())
