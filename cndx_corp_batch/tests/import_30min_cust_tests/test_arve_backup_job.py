from datetime import datetime

import pytest

from cndx_corp_batch.common.config import load_config
from cndx_corp_batch.common.context import BatchContext
from cndx_corp_batch.common.db import get_session
from cndx_corp_batch.common.entity.t_arve_customer_info_entity import TArveCustomerInfo
from cndx_corp_batch.common.entity.t_historical_arve_customer_info_entity import (
    THistoricalArveCustomerInfo,
)
from cndx_corp_batch.common.logging import setup_logging
from cndx_corp_batch.domains.import_30min_cust.jobs.arve_backup_job import ArveBackupJob
from cndx_corp_batch.tests.import_30min_cust_tests import testUtils


def getHistTargetYM():
    """過去分レポート作成年月"""
    return datetime.strptime("202607", "%Y%m").date()


@pytest.fixture
def getTarget():
    config = load_config()
    context: BatchContext = BatchContext(config)
    setup_logging(context.batch_id, context.batch_name)
    return ArveBackupJob(context, getHistTargetYM())


@pytest.fixture
def truncateData():
    with get_session() as session:
        session.query(TArveCustomerInfo).delete()
        session.query(THistoricalArveCustomerInfo).delete()
        session.commit()


def test_backup_arve_no_data(getTarget, truncateData):
    """ARVEお客様情報テーブルにデータが0件の場合"""
    arve_count = testUtils.countTable(TArveCustomerInfo)
    histrical_arve_count = testUtils.countTable(THistoricalArveCustomerInfo)

    assert arve_count == 0
    assert histrical_arve_count == 0

    getTarget.execute()
    actual = testUtils.countTable(THistoricalArveCustomerInfo)
    assert 0 == actual


def test_backup_arve_not_histArve(getTarget, truncateData):
    """過去分ARVEお客様情報テーブルが空の状態で、
    ARVEお客様情報テーブルのデータを単純にバックアップする場合"""
    chiten0 = "0000000000000000000000"
    chiten1 = "0000000000000000000001"
    testUtils.insertArveCust(chiten=chiten0)
    testUtils.insertArveCust(chiten=chiten1)

    arve_count = testUtils.countTable(TArveCustomerInfo)
    histrical_arve_count = testUtils.countTable(THistoricalArveCustomerInfo)

    assert arve_count == 2
    assert histrical_arve_count == 0

    getTarget.execute()
    assert 2 == testUtils.countTable(THistoricalArveCustomerInfo)
    assert 0 == testUtils.countTable(TArveCustomerInfo)

    histArveList = testUtils.getHistArve()
    assert chiten0 == histArveList[0].cmn_supplypointspecificnum__c
    assert chiten1 == histArveList[1].cmn_supplypointspecificnum__c


def test_backup_arve_not_histArve(getTarget, truncateData):
    """過去分ARVEお客様情報テーブルに先月分のデータがある状態で、
    ARVEお客様情報テーブルのデータを単純にバックアップする場合"""
    chiten0 = "0000000000000000000000"
    chiten1 = "0000000000000000000001"
    testUtils.insertArveCust(chiten=chiten0)
    testUtils.insertArveCust(chiten=chiten1)
    testUtils.insertHistArveCust(chiten=chiten0, targetym="202606")
    testUtils.insertHistArveCust(chiten=chiten1, targetym="202606")

    arve_count = testUtils.countTable(TArveCustomerInfo)
    histrical_arve_count = testUtils.countTable(THistoricalArveCustomerInfo)

    assert arve_count == 2
    assert histrical_arve_count == 2

    getTarget.execute()
    assert 4 == testUtils.countTable(THistoricalArveCustomerInfo)
    assert 0 == testUtils.countTable(TArveCustomerInfo)

    histArveList = testUtils.getHistArve()
    expecteds = [
        (chiten0, "202606"),
        (chiten1, "202606"),
        (chiten0, "202607"),
        (chiten1, "202607"),
    ]
    for i, histArve in enumerate(histArveList):
        assert expecteds[i] == (
            histArve.cmn_supplypointspecificnum__c,
            histArve.acquisition_year_month,
        )


def test_backup_arve_rollback(getTarget, truncateData):
    """過去分ARVEお客様情報テーブルに今月分のデータがある状態で、
    ARVEお客様情報テーブルのデータをバックアップし、エラーとなってロールバックが発生する場合"""
    chiten0 = "0000000000000000000000"
    chiten1 = "0000000000000000000001"
    testUtils.insertArveCust(chiten=chiten0)
    testUtils.insertArveCust(chiten=chiten1)
    testUtils.insertHistArveCust(chiten=chiten0, targetym="202607")
    testUtils.insertHistArveCust(chiten=chiten1, targetym="202607")

    arve_count = testUtils.countTable(TArveCustomerInfo)
    histrical_arve_count = testUtils.countTable(THistoricalArveCustomerInfo)

    assert arve_count == 2
    assert histrical_arve_count == 2

    try:
        getTarget.execute()
    except Exception as e:
        print(f"エラー検知OK:{e}")
    assert 2 == testUtils.countTable(THistoricalArveCustomerInfo)
    assert 2 == testUtils.countTable(TArveCustomerInfo)

    histArveList = testUtils.getHistArve()
    expecteds = [
        (chiten0, "202607"),
        (chiten1, "202607"),
    ]
    for i, histArve in enumerate(histArveList):
        assert expecteds[i] == (
            histArve.cmn_supplypointspecificnum__c,
            histArve.acquisition_year_month,
        )
