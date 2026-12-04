from datetime import datetime

import pytest

from cndx_corp_batch.common.config import load_config
from cndx_corp_batch.common.context import BatchContext
from cndx_corp_batch.common.db import get_session
from cndx_corp_batch.common.entity.t_ep_contracted_power_entity import (
    TEpContractedPower,
)
from cndx_corp_batch.common.logging import setup_logging
from cndx_corp_batch.domains.import_30min_cust.jobs.get_ep_power_latest_created_at_job import (
    GetEpPowerLatestCreatedAtJob,
)


@pytest.fixture
def getTarget():
    config = load_config()
    context: BatchContext = BatchContext(config)
    setup_logging(context.batch_id, context.batch_name)
    return GetEpPowerLatestCreatedAtJob(context)


@pytest.fixture
def truncateData():
    with get_session() as session:
        session.query(TEpContractedPower).delete()
        session.commit()


@pytest.fixture
def create_one():
    with get_session() as session:
        entity = TEpContractedPower()
        entity.qsqb_dcis2_spl_pt_spc_no = "0000000000000000000000"
        entity.qsqb_dcis2_hvpw_ctrt = 123
        entity.created_by = "test01"

        current_time = datetime(2026, 10, 1, 6, 18, 48)
        entity.created_at = current_time.strftime("%Y/%m/%d %H:%M:%S")
        session.add(entity)
        session.commit()


@pytest.fixture
def create_any():
    with get_session() as session:
        entity = TEpContractedPower()
        entity.qsqb_dcis2_spl_pt_spc_no = "0000000000000000000000"
        entity.qsqb_dcis2_hvpw_ctrt = 456
        entity.created_by = "test01"

        current_time = datetime(2026, 10, 1, 6, 19, 24)
        entity.created_at = current_time.strftime("%Y/%m/%d %H:%M:%S")
        session.add(entity)

        entity2 = TEpContractedPower()
        entity2.qsqb_dcis2_spl_pt_spc_no = "0000000000000000000001"
        entity2.qsqb_dcis2_hvpw_ctrt = 789
        entity2.created_by = "test01"

        current_time = datetime(2026, 10, 1, 6, 20, 59)
        entity2.created_at = current_time.strftime("%Y/%m/%d %H:%M:%S")
        session.add(entity2)
        session.commit()


def test_get_latest_create_at_no_data(getTarget, truncateData):
    """EPデータ参照基盤契約電力テーブルにデータが0件の場合"""
    expected = None
    actual = getTarget.execute()
    assert expected == actual


def test_get_latest_create_at_one_data(
     getTarget, truncateData, create_one
):
    """EPデータ参照基盤契約電力テーブルにデータが1件の場合"""
    expected = datetime(2026, 10, 1, 6, 18, 48)
    actual = getTarget.execute()
    assert expected == actual


def test_get_latest_create_at_any_data(
    getTarget, truncateData, create_any
):
    """EPデータ参照基盤契約電力テーブルにデータが複数件の場合"""
    expected = datetime(2026, 10, 1, 6, 20, 59)
    actual = getTarget.execute()
    assert expected == actual
