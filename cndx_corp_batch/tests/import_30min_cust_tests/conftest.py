import os

import pytest

from cndx_corp_batch.common.config import load_config
from cndx_corp_batch.common.logging import setup_logging


@pytest.fixture(scope="session", autouse=True)
def setup_module():
    """
    Local debug 用の環境変数設定
    ※ 本番では絶対に import しない
    """
    print("setup_module が呼ばれました")  # 1回だけ出力
    os.environ.setdefault(
        "DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/postgres"
    )
    os.environ.setdefault("TABLEAU_USERNAME", "dummyuser")
    os.environ.setdefault("TABLEAU_PASSWORD", "dummypass")
    os.environ.setdefault("TDV_SERVER_URL", "https://localhost/server")
    os.environ.setdefault("TDV_USERNAME", "dummyuser")
    os.environ.setdefault("TDV_PASSWORD", "dummypass")
    os.environ.setdefault("ARVE_ENDPOINT", "/ARVE")
    os.environ.setdefault("ARVE_RETRY_COUNT", "0")
    os.environ.setdefault("ARVE_RETRY_INTERVAL", "120")
    os.environ.setdefault("ARVE_VERIFY", "False")
    os.environ.setdefault("ARVE_TIMEOUT", "120")
    os.environ.setdefault("EP_REGULAR_ENDPOINT", "/EPREGULAR")
    os.environ.setdefault("EP_NEWCOMMER_ENDPOINT", "/EPNEWCOMMER")
    os.environ.setdefault("EP_CONTRACTED_POWER_ENDPOINT", "/EPCONTRACTED")
    os.environ.setdefault("EP_RETRY_COUNT", "0")
    os.environ.setdefault("EP_RETRY_INTERVAL", "120")
    os.environ.setdefault("EP_VERIFY", "False")
    os.environ.setdefault("EP_TIMEOUT", "120")
