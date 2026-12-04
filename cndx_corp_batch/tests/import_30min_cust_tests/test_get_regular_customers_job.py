from datetime import datetime

import pytest

from cndx_corp_batch.common.config import load_config
from cndx_corp_batch.common.constants import ImportedStatus
from cndx_corp_batch.common.context import BatchContext
from cndx_corp_batch.common.db import get_session
from cndx_corp_batch.common.entity.t_30min_import_mng_entity import (
    T30minImportMng,
)
from cndx_corp_batch.common.entity.t_arve_customer_info_entity import (
    TArveCustomerInfo,
)
from cndx_corp_batch.common.entity.t_historical_arve_customer_info_entity import (
    THistoricalArveCustomerInfo,
)
from cndx_corp_batch.common.logging import setup_logging
from cndx_corp_batch.common.time import get_current_time
from cndx_corp_batch.domains.import_30min_cust.jobs.get_regular_customers_job import (
    GetRegularCustomersJob,
)
from cndx_corp_batch.tests.import_30min_cust_tests import testUtils


def getHistTargetYM():
    """過去分レポート作成年月"""
    return datetime.strptime("202607", "%Y%m").date()


def getTargetYM():
    """レポート作成対象年月"""
    return datetime.strptime("202608", "%Y%m").date()


@pytest.fixture
def getTarget():
    config = load_config()
    context: BatchContext = BatchContext(config)
    setup_logging(context.batch_id, context.batch_name)
    arve_historical_year_month_date = datetime.strptime("202608", "%Y%m").date()
    target_year_month_date = datetime.strptime("202608", "%Y%m").date()
    return GetRegularCustomersJob(context, getHistTargetYM(), getTargetYM())


@pytest.fixture
def truncateData():
    with get_session() as session:
        session.query(TArveCustomerInfo).delete()
        session.query(THistoricalArveCustomerInfo).delete()
        session.query(T30minImportMng).delete()
        session.commit()


def test_get_regular_customers_no_data(getTarget, truncateData):
    """ARVEお客様情報テーブル,過去分ARVEお客様情報テーブル、30分値取込管理テーブルすべてのデータが存在しない場合"""
    arveInfoCount = testUtils.countTable(TArveCustomerInfo)
    historicalArveInfoCount = testUtils.countTable(THistoricalArveCustomerInfo)
    t30minImportMngCount = testUtils.countTable(T30minImportMng)
    assert arveInfoCount == 0
    assert historicalArveInfoCount == 0
    assert t30minImportMngCount == 0
    supplyPointList = getTarget.execute()
    assert len(supplyPointList) == 0


def test_get_regular_customers_only_arve_data(
    getTarget,
    truncateData,
):
    """ARVEお客様情報テーブルに1件だけデータが入っている場合"""
    chiten = "0000000000000000000000"
    testUtils.insertArveCust(chiten=chiten)

    arveInfoCount = testUtils.countTable(TArveCustomerInfo)
    historicalArveInfoCount = testUtils.countTable(THistoricalArveCustomerInfo)
    t30minImportMngCount = testUtils.countTable(T30minImportMng)
    assert arveInfoCount == 1
    assert historicalArveInfoCount == 0
    assert t30minImportMngCount == 0
    supplyPointList = getTarget.execute()
    assert len(supplyPointList) == 0


def test_get_regular_customers_not_30minmng_set_one_data(
    getTarget,
    truncateData,
):
    """ARVEお客様情報テーブル,過去分ARVEお客様情報テーブルに各1件だけデータが入っている場合"""
    chiten = "0000000000000000000000"
    targetYm = "202607"
    testUtils.insertArveCust(chiten=chiten)
    testUtils.insertHistArveCust(chiten=chiten, targetym=targetYm)
    arveInfoCount = testUtils.countTable(TArveCustomerInfo)
    historicalArveInfoCount = testUtils.countTable(THistoricalArveCustomerInfo)
    t30minImportMngCount = testUtils.countTable(T30minImportMng)
    assert arveInfoCount == 1
    assert historicalArveInfoCount == 1
    assert t30minImportMngCount == 0
    supplyPointList = getTarget.execute()
    assert len(supplyPointList) == 1
    assert chiten == supplyPointList[0]


def test_get_regular_customers_not_hisArve_set_one_data(
    getTarget,
    truncateData,
):
    """ARVEお客様情報テーブル,30分値取込管理テーブルに各1件だけデータが入っている場合"""
    chiten = "0000000000000000000000"
    testUtils.insertArveCust(chiten=chiten)
    targetYm = "202607"
    testUtils.insert30minmng(
        chiten=chiten,
        targetym=targetYm,
        status=str(ImportedStatus.DONE.value),
    )
    arveInfoCount = testUtils.countTable(TArveCustomerInfo)
    historicalArveInfoCount = testUtils.countTable(THistoricalArveCustomerInfo)
    t30minImportMngCount = testUtils.countTable(T30minImportMng)
    assert arveInfoCount == 1
    assert historicalArveInfoCount == 0
    assert t30minImportMngCount == 1
    supplyPointList = getTarget.execute()
    assert len(supplyPointList) == 0


def test_get_regular_customers_not_hisArve_error_status_set_one_data(
    getTarget,
    truncateData,
):
    """ARVEお客様情報テーブル,30分値取込管理テーブルに各1件だけデータが入っており、
    地点は存在しているが、ステータスがエラーとなっている場合"""
    chiten = "0000000000000000000000"
    targetYm = "202608"

    testUtils.insertArveCust(chiten=chiten)
    testUtils.insert30minmng(
        chiten=chiten,
        targetym=targetYm,
        status=str(ImportedStatus.ERROR.value),
    )
    arveInfoCount = testUtils.countTable(TArveCustomerInfo)
    historicalArveInfoCount = testUtils.countTable(THistoricalArveCustomerInfo)
    t30minImportMngCount = testUtils.countTable(T30minImportMng)
    assert arveInfoCount == 1
    assert historicalArveInfoCount == 0
    assert t30minImportMngCount == 1
    supplyPointList = getTarget.execute()
    assert len(supplyPointList) == 0


def test_get_regular_customers_all_set_one_data(
    getTarget,
    truncateData,
):
    """ARVEお客様情報テーブル,過去分ARVEお客様情報テーブル、30分値取込管理テーブルに各1件だけデータが入っている場合"""
    chiten = "0000000000000000000000"
    targetYm = "202607"
    targetYm2 = "202607"
    testUtils.insertArveCust(chiten=chiten)
    testUtils.insertHistArveCust(chiten=chiten, targetym=targetYm)
    testUtils.insert30minmng(
        chiten=chiten,
        targetym=targetYm2,
        status=str(ImportedStatus.DONE.value),
    )
    arveInfoCount = testUtils.countTable(TArveCustomerInfo)
    historicalArveInfoCount = testUtils.countTable(THistoricalArveCustomerInfo)
    t30minImportMngCount = testUtils.countTable(T30minImportMng)
    assert arveInfoCount == 1
    assert historicalArveInfoCount == 1
    assert t30minImportMngCount == 1
    supplyPointList = getTarget.execute()
    assert len(supplyPointList) == 1
    assert chiten == supplyPointList[0]


def test_get_regular_customers_all_error_status_set_one_data(
    getTarget,
    truncateData,
):
    """ARVEお客様情報テーブル,過去分ARVEお客様情報テーブル、30分値取込管理テーブルに各1件だけデータが入っており、
    地点は存在しているが、ステータスがエラーとなっている場合"""
    chiten = "0000000000000000000000"
    targetYm = "202607"
    targetYm2 = "202608"
    testUtils.insertArveCust(chiten=chiten)
    testUtils.insertHistArveCust(chiten=chiten, targetym=targetYm)
    testUtils.insert30minmng(
        chiten=chiten,
        targetym=targetYm2,
        status=str(ImportedStatus.ERROR.value),
    )
    arveInfoCount = testUtils.countTable(TArveCustomerInfo)
    historicalArveInfoCount = testUtils.countTable(THistoricalArveCustomerInfo)
    t30minImportMngCount = testUtils.countTable(T30minImportMng)
    assert arveInfoCount == 1
    assert historicalArveInfoCount == 1
    assert t30minImportMngCount == 1
    supplyPointList = getTarget.execute()
    assert len(supplyPointList) == 1
    assert chiten == supplyPointList[0]


def test_get_regular_customers_only_hisArve_one_data(
    getTarget,
    truncateData,
):
    """過去分ARVEお客様情報テーブルだけデータが入っている場合"""
    chiten = "0000000000000000000000"
    targetYm = "202607"
    testUtils.insertHistArveCust(chiten=chiten, targetym=targetYm)
    arveInfoCount = testUtils.countTable(TArveCustomerInfo)
    historicalArveInfoCount = testUtils.countTable(THistoricalArveCustomerInfo)
    t30minImportMngCount = testUtils.countTable(T30minImportMng)
    assert arveInfoCount == 0
    assert historicalArveInfoCount == 1
    assert t30minImportMngCount == 0
    supplyPointList = getTarget.execute()
    assert len(supplyPointList) == 0


def test_get_regular_customers_only_30minmng_one_data(
    getTarget,
    truncateData,
):
    """30分値取得管理テーブルだけデータが入っている場合"""
    chiten = "0000000000000000000000"
    targetYm = "202607"
    testUtils.insert30minmng(
        chiten=chiten,
        targetym=targetYm,
        status=str(ImportedStatus.DONE.value),
    )
    arveInfoCount = testUtils.countTable(TArveCustomerInfo)
    historicalArveInfoCount = testUtils.countTable(THistoricalArveCustomerInfo)
    t30minImportMngCount = testUtils.countTable(T30minImportMng)
    assert arveInfoCount == 0
    assert historicalArveInfoCount == 0
    assert t30minImportMngCount == 1
    supplyPointList = getTarget.execute()
    assert len(supplyPointList) == 0


def test_get_regular_customers_hisArve_30minmng_one_data(
    getTarget, truncateData
):
    """過去分ARVEお客様情報テーブル、30分値取得管理テーブルにだけデータが入っている場合"""
    chiten = "0000000000000000000000"
    targetYm = "202607"
    testUtils.insertHistArveCust(chiten=chiten, targetym=targetYm)
    testUtils.insert30minmng(
        chiten=chiten,
        targetym=targetYm,
        status=str(ImportedStatus.DONE.value),
    )
    arveInfoCount = testUtils.countTable(TArveCustomerInfo)
    historicalArveInfoCount = testUtils.countTable(THistoricalArveCustomerInfo)
    t30minImportMngCount = testUtils.countTable(T30minImportMng)
    assert arveInfoCount == 0
    assert historicalArveInfoCount == 1
    assert t30minImportMngCount == 1
    supplyPointList = getTarget.execute()
    assert len(supplyPointList) == 0
