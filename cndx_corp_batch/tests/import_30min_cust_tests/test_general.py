"""共通系の機能試験"""
import os

import httpx
import pytest

from cndx_corp_batch.common.api_client import ApiClient, ApiConfig
from cndx_corp_batch.common.config import load_config
from cndx_corp_batch.common.context import BatchContext
from cndx_corp_batch.common.logging import setup_logging
from cndx_corp_batch.common.time import get_current_time
from cndx_corp_batch.domains.import_30min_cust.jobs.get_ep_data_api_parallel_job import (
    GetEpDataApiParallelJob,
)


@pytest.fixture
def getTarget():
    config = load_config()
    context: BatchContext = BatchContext(config)
    setup_logging(context.batch_id, context.batch_name)
    return GetEpDataApiParallelJob(context)

@pytest.fixture
def deleteEnv():
    db_url = os.getenv("DATABASE_URL")
    os.environ.pop("DATABASE_URL", None)
    yield db_url
    os.environ.setdefault("DATABASE_URL", db_url)

def test_get_latest_create_at_no_data(deleteEnv):
    """環境変数なしでの実行時"""
    with pytest.raises(RuntimeError, match="DATABASE_URL is required"):
        load_config() 

def test_api_client_http_error(httpx_mock):
    """RESTAPIクライアントのエラー発生時"""

    httpx_mock.add_exception(httpx.ReadTimeout("timeout"))
    # APIクライアントセットアップ
    config=ApiConfig(
        server_url="https://localhost",
        endpoint="/timeouterror",
        username="user",
        password="pass",
        retry_count=0,
        retry_interval=120,
        verify=False,
        timeout=5,
    )

    with ApiClient(config) as client:
        with pytest.raises(httpx.ReadTimeout):
            res = client.get_all_pages()

def test_api_client_http_paging(httpx_mock):
    """RESTAPIクライアントのページ送り"""

    # APIクライアントセットアップ
    config=ApiConfig(
        server_url="https://localhost",
        endpoint="/paging",
        username="user",
        password="pass",
        retry_count=0,
        retry_interval=120,
        verify=False,
        timeout=5,
    )
    # RESTAPIのスタブ設定
    url = config.server_url + config.endpoint
    print(f"url:{url}")

    httpx_mock.add_response(
        url=url + "?$start_index=0&$count=1",
        json={"name":"paging","elements":[{"name":"1st", "page":1}]} 
    )
    httpx_mock.add_response(
        url=url + "?$start_index=1&$count=1",
        json={"name":"paging","elements":[{"name":"2nd", "page":2}]} 
    )
    httpx_mock.add_response(
        url=url + "?$start_index=2&$count=1",
        json={"name":"paging","elements":[]}
    )
    
    with ApiClient(config) as client:
        res = client.get_all_pages(page_size=1)
    print(f"res:{res}")
    assert "1st" == res[0]["name"]
    assert 1 == res[0]["page"]
    assert "2nd" == res[1]["name"]
    assert 2 == res[1]["page"]

