from datetime import datetime

import pytest
from sqlalchemy import text

from cndx_corp_batch.common.config import load_config
from cndx_corp_batch.common.context import BatchContext
from cndx_corp_batch.common.db import get_session
from cndx_corp_batch.common.entity.t_ep_contracted_power_entity import (
    TEpContractedPower,
)
from cndx_corp_batch.common.logging import setup_logging
from cndx_corp_batch.domains.import_30min_cust.jobs.delete_ep_power_job import (
    DeleteEpPowerJob,
)
from cndx_corp_batch.tests.import_30min_cust_tests import testUtils


@pytest.fixture
def getTarget():
    config = load_config()
    context: BatchContext = BatchContext(config)
    setup_logging(context.batch_id, context.batch_name)
    return DeleteEpPowerJob(context)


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
        entity.qsqb_dcis2_hvpw_ctrt = 20
        entity.created_by = "test01"
        current_time = datetime(2026, 10, 1, 6, 18, 48)
        entity.created_at = current_time.strftime("%Y/%m/%d %H:%M:%S")
        session.add(entity)
        session.commit()


def test_delete_ep_constract_power_no_data(getTarget, truncateData):
    """EPデータ参照基盤契約電力テーブルにデータが0件の場合"""
    before_count = testUtils.countTable(TEpContractedPower)

    assert before_count == 0
    expected = 0
    getTarget.execute()
    actual = testUtils.countTable(TEpContractedPower)
    assert expected == actual


def test_delete_ep_constract_power_one_data(
    getTarget, truncateData, create_one
):
    """EPデータ参照基盤契約電力テーブルにデータが1件の場合"""
    before_count = testUtils.countTable(TEpContractedPower)

    assert before_count == 1
    expected = 0
    getTarget.execute()
    actual = testUtils.countTable(TEpContractedPower)
    assert expected == actual
