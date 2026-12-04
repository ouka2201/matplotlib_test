import calendar
import os
import re
from datetime import date, datetime

import pytest
from matplotlib.dates import relativedelta

from cndx_corp_batch.common.config import load_config
from cndx_corp_batch.common.constants import ImportedStatus
from cndx_corp_batch.common.context import BatchContext
from cndx_corp_batch.common.db import get_session
from cndx_corp_batch.common.entity.t_30min_import_mng_entity import T30minImportMng
from cndx_corp_batch.common.entity.t_arve_customer_info_entity import TArveCustomerInfo
from cndx_corp_batch.common.entity.t_ep_contracted_power_entity import (
    TEpContractedPower,
)
from cndx_corp_batch.common.entity.t_ep_electricity_data_30min_entity import (
    TEpElectricityData30min,
)
from cndx_corp_batch.common.entity.t_historical_arve_customer_info_entity import (
    THistoricalArveCustomerInfo,
)
from cndx_corp_batch.common.logging import setup_logging
from cndx_corp_batch.common.time import get_current_time
from cndx_corp_batch.domains.import_30min_cust.jobs.import_30min_cust_job import (
    Import30minCustJob,
)
from cndx_corp_batch.tests.import_30min_cust_tests import testUtils
from cndx_corp_batch.tests.import_30min_cust_tests.entity.m_user_organization_info_entity import (
    MUserOrganizationInfo,
)


@pytest.fixture
def getTarget():
    def _getTarget(batchDate: date):
        config = load_config()
        context: BatchContext = BatchContext(config)
        setup_logging(context.batch_id, context.batch_name)
        return Import30minCustJob(context, batch_date=batchDate)

    return _getTarget


@pytest.fixture
def truncateData():
    with get_session() as session:
        session.query(TArveCustomerInfo).delete()
        session.query(THistoricalArveCustomerInfo).delete()
        session.query(MUserOrganizationInfo).delete()
        session.query(TEpContractedPower).delete()
        session.query(TEpElectricityData30min).delete()
        session.query(T30minImportMng).delete()
        session.commit()


def createArveAPIstubData(supplyList: list[str]) -> tuple[str, str]:
    """ARVEお客さま情報取得APIのスタブデータ"""
    url = (
        os.getenv("TDV_SERVER_URL")
        + os.getenv("ARVE_ENDPOINT")
        + "?$start_index=0&$count=10000"
    )
    json_data = {
        "name": "お客様情報_部分負荷検証用",
        "elements": [
            {
                "Name": "CI-26-10-0483451",
                "CMN_BusinessType__c": "2：高圧",
                "CMN_OldCustomerNum__c": "0010000001728100",
                "CMN_SupplyPointSpecificNum__c": chiten,
                "CMN_DemandLocationAddress__c": "東京都中央区銀座８丁目１３番１号",
                "CMN_LinkedSourceContractItem__c": None,  # DENODOの返しはnullだが、Pythonテスト上はNoneに変える必要がある
                "CMN_ContractEndDate2__c": "2027-03-31",
                "CMN_ContractStatus__c": "契約中",
                "CMN_DemandLocationFullName_Ref__c": "ＣＮＤＸＳＴＥＰ４",
                "CMN_SalesContactAccount__c": "ミドル",
                "CMN_User_PerformanceAccountAbilityRep__c": "ケイウッド-営業マン01",
                "RecordTypeId": "0122r000000CgkcAAC",
                "KyokyuChitenTokuteiBango__c": "0310112000100000017281",
                "Status__c": "契約中",
            }
            for chiten in supplyList
        ],
    }
    return url, json_data


def make_element(customer_no, d, reportymd):
    rec = {
        "T01_KYO_CTN_TOK_NO": customer_no,
        "T01_GET_YMD": f"{reportymd.strftime("%Y%m")}{d:02d}",
        "T01_KSKJ_KSU": "0 ",
        "T01_FSIJ_KSU": "0 ",
    }
    for koma in range(1, 49):
        rec[f"T01_30T_SYR{koma:02d}"] = f"{d:06d}.{koma:02d}"
    return rec


def createEPregularAPIstubData(supplyList: list[str], reportymd: date) -> tuple[str, str]:
    """30分電力量取得APIのスタブデータ"""
    start_date, end_date = _create_date_targetmonth(target_date=reportymd)
    start_date_str = start_date.strftime("%Y%m%d")
    end_date_str = end_date.strftime("%Y%m%d")
    """30分値電力量のスタブデータ"""
    url_for_30min = (
        os.getenv("TDV_SERVER_URL")
        + os.getenv("EP_REGULAR_ENDPOINT")
        + "?$start_index=0&$count=10000"
    )
    filter_param = (
        "&$filter="
        "(("
        + " OR ".join([f"\"T01_KYO_CTN_TOK_NO\"='{value}'" for value in supplyList])
        + ")"
        + " AND "
        + "("
        + f"trim(\"T01_GET_YMD\") >= '{start_date_str}' AND trim(\"T01_GET_YMD\") <= '{end_date_str}'"
        + "))"
    )
    url_for_30min = url_for_30min + filter_param
    json_data_for_30min = {
        "name": "D4ZT30T01_cacheON_indexON",
        "elements": [
            make_element(no, d, reportymd)
            for no in supplyList
            for d in range(1, end_date.day + 1)
        ],
    }

    return url_for_30min, json_data_for_30min

def createEPnewcommerAPIstubData(supplyList: list[str], reportymd: date) -> tuple[str, str]:
    """30分電力量取得APIのスタブデータ"""
    start_date, end_date = _create_date_targetmonth(target_date=reportymd)
    start_date_str = start_date.strftime("%Y%m%d")
    end_date_str = end_date.strftime("%Y%m%d")
    """30分値電力量のスタブデータ"""
    url_for_30min = (
        os.getenv("TDV_SERVER_URL")
        + os.getenv("EP_NEWCOMMER_ENDPOINT")
        + "?$start_index=0&$count=10000"
    )
    filter_param = (
        "&$filter="
        "(("
        + " OR ".join([f"\"T01_KYO_CTN_TOK_NO\"='{value}'" for value in supplyList])
        + ")"
        + " AND "
        + "("
        + f"trim(\"T01_GET_YMD\") >= '{start_date_str}' AND trim(\"T01_GET_YMD\") <= '{end_date_str}'"
        + "))"
    )
    url_for_30min = url_for_30min + filter_param
    json_data_for_30min = {
        "name": "D4ZT30T01_cacheON_indexON",
        "elements": [
            make_element(no, d, reportymd)
            for no in supplyList
            for d in range(1, end_date.day + 1)
        ],
    }

    return url_for_30min, json_data_for_30min

def createEPcontractedAPIData(supplyList: list[str]) -> tuple[str, str]:
    """契約電力取得APIのスタブデータ"""
    url_for_contpower = (
        os.getenv("TDV_SERVER_URL")
        + os.getenv("EP_CONTRACTED_POWER_ENDPOINT")
        + "?$start_index=0&$count=10000"
    )
    filter_param = (
        "&$filter="
        "("
        + " OR ".join(
            [f"\"QSQB_DCIS2_SPL_PT_SPC_NO\"='{value}'" for value in supplyList]
        )
        + ")"
    )
    url_for_contpower = url_for_contpower + filter_param
    json_data_for_contpower = {
        "name": "QSKTQKYK01_cacheON_重複除外",
        "elements": [
            {
                "QSQB_CTRT_MN": "24-01-0164017",
                "QSQB_DCIS2_HVPW_CTRT": 400,
                "QSQB_DCIS2_SPL_PT_SPC_NO": chiten,
                "rn": 1,
            }
            for chiten in supplyList
        ],
    }

    return url_for_contpower, json_data_for_contpower


def _create_date_targetmonth(target_date: date) -> tuple[date, date]:
    """レポート作成対象年月の月初から月末を取得する

    Args:
        target_date (date): レポート作成対象年月

    Returns:
        list[tuple[date, date]]: 月初日、月末日
    """
    last_day = calendar.monthrange(target_date.year, target_date.month)[1]

    return (
        date(target_date.year, target_date.month, 1),
        date(target_date.year, target_date.month, last_day),
    )


@pytest.mark.parametrize(
    "batch_date, expected1, expected2",
    [
        (date(2026, 10, 1), date(2026, 7, 1), date(2026, 8, 1)),
        (date(2026, 10, 15), date(2026, 8, 15), date(2026, 9, 15)),
        (date(2026, 10, 16), date(2026, 8, 16), date(2026, 9, 16)),
        (date(2026, 10, 31), date(2026, 8, 31), date(2026, 9, 30)),
        (date(2027, 1, 15), date(2026, 11, 15), date(2026, 12, 15)),
        (date(2027, 1, 16), date(2026, 11, 16), date(2026, 12, 16)),
        (date(2028, 2, 29), date(2027, 12, 29), date(2028, 1, 29)),
    ],
)
def test_batch_exec_date_change(
    getTarget, httpx_mock, batch_date, expected1, expected2
):
    """バッチ実行日を指定（parametarizeにより7種の試験を実施）"""
    execDate = batch_date

    obj = getTarget(execDate)
    assert expected1 == obj.report_ymd
    assert expected2 == obj.historical_ymd


def test_normal(getTarget, truncateData, httpx_mock):
    """通常想定のバッチ実行確認"""
    execDate = date(2026, 10, 15)
    latestCreatedAt = datetime(2026, 9, 15, 0, 30, 0)
    target = getTarget(execDate)
    regular_chiten = "0000000000000000000000"
    new_chiten = "0310112000100000017281"

    # ARVEお客様情報
    testUtils.insertArveCust(chiten=regular_chiten, created_at=latestCreatedAt)
    # 過去分ARVEお客様情報
    testUtils.insertHistArveCust(chiten=regular_chiten, targetym="202608")
    # 契約電力情報
    testUtils.insertConstractedPower(
        chiten=regular_chiten, hvpw=123, created_at=latestCreatedAt
    )

    # ARVE　API
    url, json_data = createArveAPIstubData([regular_chiten, new_chiten])
    httpx_mock.add_response(url=url, json=json_data)

    # EP30分値　API
    # 通常顧客
    url, json_data = createEPregularAPIstubData([regular_chiten], target.report_ymd)
    httpx_mock.add_response(url=url, json=json_data)
    # 新規顧客
    for i in range(12):
        target_date = target.report_ymd - relativedelta(months=i)
        url, json_data = createEPnewcommerAPIstubData([new_chiten], target_date)
        httpx_mock.add_response(url=url, json=json_data)

    # EP契約電力　API
    # 通常顧客
    url, json_data = createEPcontractedAPIData([regular_chiten])
    httpx_mock.add_response(url=url, json=json_data)

    # 新規顧客
    url, json_data = createEPcontractedAPIData([new_chiten])
    httpx_mock.add_response(url=url, json=json_data)

    # 組織IDの紐づけ用にデータを登録
    orgId = "1234567890"
    orgName = "ケイウッド"
    testUtils.insertUserOrgInfo(orgId=orgId, orgName=orgName)

    target.execute()

    assert 31 + 365 == testUtils.countTable(TEpElectricityData30min)
    assert 2 == testUtils.countTable(TEpContractedPower)
    assert 2 == testUtils.countTable(TArveCustomerInfo)


def test_histArve_and_arve_no_data(getTarget, truncateData, httpx_mock):
    """ARVE,過去分ARVEのデータがない想定のバッチ実行確認"""
    # すべて新規顧客扱い
    execDate = date(2026, 10, 15)
    target = getTarget(execDate)
    new_chiten_list = ["0000000000000000000000", "0310112000100000017281"]

    # ARVE　API
    url, json_data = createArveAPIstubData(new_chiten_list)
    httpx_mock.add_response(url=url, json=json_data)

    # EP30分値　API
    # 新規顧客
    for i in range(12):
        target_date = target.report_ymd - relativedelta(months=i)
        url, json_data = createEPnewcommerAPIstubData(new_chiten_list, target_date)
        httpx_mock.add_response(url=url, json=json_data)

    # EP契約電力　API
    # 新規顧客
    url, json_data = createEPcontractedAPIData(new_chiten_list)
    httpx_mock.add_response(url=url, json=json_data)

    # 組織IDの紐づけ用にデータを登録
    orgId = "1234567890"
    orgName = "ケイウッド"
    testUtils.insertUserOrgInfo(orgId=orgId, orgName=orgName)

    target.execute()

    assert 365 + 365 == testUtils.countTable(TEpElectricityData30min)
    assert 2 == testUtils.countTable(TEpContractedPower)
    assert 2 == testUtils.countTable(TArveCustomerInfo)


def test_histArve_no_data(getTarget, truncateData, httpx_mock):
    """過去分ARVEのデータがない想定のバッチ実行確認"""
    # すべて新規顧客扱い
    execDate = date(2026, 10, 15)
    arveLatestCreatedAt = datetime(2026, 9, 15, 0, 30, 0)
    new_chiten_list = ["0000000000000000000000", "0310112000100000017281"]

    # ARVEお客様情報
    # 関係のないデータを登録しておく
    testUtils.insertArveCust(
        chiten="0000000000000000000001", created_at=arveLatestCreatedAt
    )
    target = getTarget(execDate)

    # ARVE　API
    url, json_data = createArveAPIstubData(new_chiten_list)
    httpx_mock.add_response(url=url, json=json_data)

    # EP30分値　API
    # 新規顧客
    for i in range(12):
        target_date = target.report_ymd - relativedelta(months=i)
        url, json_data = createEPnewcommerAPIstubData(new_chiten_list, target_date)
        httpx_mock.add_response(url=url, json=json_data)

    # EP契約電力　API
    # 新規顧客
    url, json_data = createEPcontractedAPIData(new_chiten_list)
    httpx_mock.add_response(url=url, json=json_data)

    # 組織IDの紐づけ用にデータを登録
    orgId = "1234567890"
    orgName = "ケイウッド"
    testUtils.insertUserOrgInfo(orgId=orgId, orgName=orgName)

    target.execute()

    assert 365 + 365 == testUtils.countTable(TEpElectricityData30min)
    assert 2 == testUtils.countTable(TEpContractedPower)
    assert 2 == testUtils.countTable(TArveCustomerInfo)


def test_reexec_pattern(getTarget, truncateData, httpx_mock):
    """すでにARVE情報取込済み想定のバッチ実行確認"""
    execDate = date(2026, 10, 15)
    latestCreatedAt = datetime(2026, 10, 15, 0, 30, 0)
    target = getTarget(execDate)
    regular_chiten = "0000000000000000000000"
    new_chiten = "0310112000100000017281"

    # ARVEお客様情報
    testUtils.insertArveCust(chiten=regular_chiten, created_at=latestCreatedAt)
    testUtils.insertArveCust(chiten=new_chiten, created_at=latestCreatedAt)
    # 過去分ARVEお客様情報
    testUtils.insertHistArveCust(chiten=regular_chiten, targetym="202609")
    # 契約電力情報
    testUtils.insertConstractedPower(
        chiten=regular_chiten, hvpw=123, created_at=latestCreatedAt
    )
    # 30分値電力量情報
    testUtils.insert30min(chiten=regular_chiten, getymd="20260801")

    # 30分値取込管理情報
    testUtils.insert30minmng(
        chiten=regular_chiten, targetym="202608", status=str(ImportedStatus.DONE.value)
    )

    # EP30分値　API
    # 新規顧客
    for i in range(12):
        target_date = target.report_ymd - relativedelta(months=i)
        url, json_data = createEPnewcommerAPIstubData([new_chiten], target_date)
        httpx_mock.add_response(url=url, json=json_data)

    # EP契約電力　API
    # 新規顧客
    url, json_data = createEPcontractedAPIData([new_chiten])
    httpx_mock.add_response(url=url, json=json_data)

    # 組織IDの紐づけ用にデータを登録
    orgId = "1234567890"
    orgName = "ケイウッド"
    testUtils.insertUserOrgInfo(orgId=orgId, orgName=orgName)

    target.execute()

    assert 1 + 365 == testUtils.countTable(TEpElectricityData30min)
    assert 2 == testUtils.countTable(TEpContractedPower)
    assert 2 == testUtils.countTable(TArveCustomerInfo)


def test_API_not_executable(getTarget, truncateData, httpx_mock, mocker):
    """RESTAPI利用時間外想定のバッチ実行確認"""
    execDate = date(2026, 10, 15)
    latestCreatedAt = datetime(2026, 9, 15, 0, 30, 0)
    target = getTarget(execDate)
    regular_chiten = "0000000000000000000000"
    new_chiten = "0310112000100000017281"

    # ARVEお客様情報
    testUtils.insertArveCust(chiten=regular_chiten, created_at=latestCreatedAt)
    # 過去分ARVEお客様情報
    testUtils.insertHistArveCust(chiten=regular_chiten, targetym="202608")
    # 契約電力情報
    testUtils.insertConstractedPower(
        chiten=regular_chiten, hvpw=123, created_at=latestCreatedAt
    )

    # 組織IDの紐づけ用にデータを登録
    orgId = "1234567890"
    orgName = "ケイウッド"
    testUtils.insertUserOrgInfo(orgId=orgId, orgName=orgName)

    # 実行時間外をモックで強制する
    mock_get = mocker.patch(
        "cndx_corp_batch.domains.import_30min_cust.jobs.import_30min_cust_job.is_batch_executable"
    )
    mock_get.return_value = False

    target.execute()

    assert 0 == testUtils.countTable(TEpElectricityData30min)
    assert 1 == testUtils.countTable(TEpContractedPower)
    assert 0 == testUtils.countTable(TArveCustomerInfo)
