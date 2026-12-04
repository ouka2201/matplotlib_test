from datetime import datetime

import pytest

from cndx_corp_batch.common.config import load_config
from cndx_corp_batch.common.context import BatchContext
from cndx_corp_batch.common.db import get_session
from cndx_corp_batch.common.entity.t_historical_arve_customer_info_entity import (
    THistoricalArveCustomerInfo,
)
from cndx_corp_batch.common.logging import setup_logging
from cndx_corp_batch.domains.import_30min_cust.jobs.get_historical_arve_latest_created_at_job import (
    GetHistoricalArveLatestCreatedAtJob,
)


@pytest.fixture
def getTarget():
    config = load_config()
    context: BatchContext = BatchContext(config)
    setup_logging(context.batch_id, context.batch_name)
    return GetHistoricalArveLatestCreatedAtJob(context)


@pytest.fixture
def truncateData():
    with get_session() as session:
        session.query(THistoricalArveCustomerInfo).delete()
        session.commit()


@pytest.fixture
def create_one():
    with get_session() as session:
        entity = THistoricalArveCustomerInfo()
        entity.cmn_supplypointspecificnum__c = "0000000000000000000000"
        entity.acquisition_year_month = "202608"
        entity.created_by = "test01"

        current_time = datetime(2026, 10, 1, 6, 18, 48)
        entity.created_at = current_time.strftime("%Y/%m/%d %H:%M:%S")
        session.add(entity)
        session.commit()


@pytest.fixture
def create_any():
    with get_session() as session:
        entity = THistoricalArveCustomerInfo()
        entity.cmn_supplypointspecificnum__c = "0000000000000000000000"
        entity.acquisition_year_month = "202608"
        entity.created_by = "test01"

        current_time = datetime(2026, 10, 1, 6, 18, 48)
        entity.created_at = current_time.strftime("%Y/%m/%d %H:%M:%S")
        session.add(entity)

        entity2 = THistoricalArveCustomerInfo()
        entity2.cmn_supplypointspecificnum__c = "0000000000000000000001"
        entity2.acquisition_year_month = "202609"
        entity2.created_by = "test01"

        current_time = datetime(2026, 10, 1, 6, 20, 48)
        entity2.created_at = current_time.strftime("%Y/%m/%d %H:%M:%S")
        session.add(entity2)
        session.commit()


def test_get_latest_create_at_no_data(getTarget, truncateData):
    """過去分ARVEお客さま情報テーブルにデータが0件の場合"""
    expected = None
    actual = getTarget.execute()
    assert expected == actual


def test_get_latest_create_at_one_data(
     getTarget, truncateData, create_one
):
    """過去分ARVEお客さま情報にデータが1件の場合"""
    expected = "202608"
    actual = getTarget.execute()
    assert expected == actual


def test_get_latest_create_at_any_data(
    getTarget, truncateData, create_any
):
    """過去分ARVEお客さま情報にデータが複数件の場合"""
    expected = "202609"
    actual = getTarget.execute()
    assert expected == actual
