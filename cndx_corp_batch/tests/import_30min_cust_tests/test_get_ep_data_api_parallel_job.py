import os
from datetime import date

import httpx
from matplotlib.dates import relativedelta
import pytest

from cndx_corp_batch.common.config import load_config
from cndx_corp_batch.common.context import BatchContext
from cndx_corp_batch.common.logging import setup_logging
from cndx_corp_batch.domains.import_30min_cust.jobs.get_ep_data_api_parallel_job import (
    GetEpDataApiParallelJob,
)


@pytest.fixture
def getTarget():
    config = load_config()
    context: BatchContext = BatchContext(config)
    setup_logging(context.batch_id, context.batch_name)
    return GetEpDataApiParallelJob(context)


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


def test_get_parallel_one_data(getTarget, httpx_mock):
    """地点リストが1行の場合"""
    chiten = "0310917654321001001001"
    supplyList = [chiten]
    targetDate = date(2026, 8, 1)
    start_date = date(2026, 8, 1)
    end_date = date(2026, 8, 31)
    start_date_str = start_date.strftime("%Y%m%d")
    end_date_str = end_date.strftime("%Y%m%d")
    # RESTAPIのスタブ設定
    # 30分値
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
            make_element(no, d, targetDate)
            for no in supplyList
            for d in range(1, end_date.day + 1)
        ],
    }

    httpx_mock.add_response(url=url_for_30min, json=json_data_for_30min)

    # 契約電力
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
        ],
    }

    httpx_mock.add_response(url=url_for_contpower, json=json_data_for_contpower)
    result_fetch_ep_electricity_data30min, result_fetch_ep_contracted_power = (
        getTarget.execute(chunks=supplyList, target_date=targetDate)
    )

    assert json_data_for_30min["elements"] == result_fetch_ep_electricity_data30min
    assert json_data_for_contpower["elements"] == result_fetch_ep_contracted_power


def test_get_parallel_30min_error(getTarget, httpx_mock):
    """30分値取得時にエラーが発生した場合"""
    chiten = "0310917654321001001001"
    supplyList = [chiten]
    targetDate = date(2026, 8, 1)
    start_date = date(2026, 8, 1)
    end_date = date(2026, 8, 31)
    start_date_str = start_date.strftime("%Y%m%d")
    end_date_str = end_date.strftime("%Y%m%d")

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

    httpx_mock.add_exception(httpx.ReadTimeout("timeout"), url=url_for_30min)

    with pytest.raises(httpx.ReadTimeout):
        getTarget.execute(chunks=supplyList, target_date=targetDate)

def test_get_parallel_30min_newcommer_error(getTarget, httpx_mock):
    """30分値取得時にエラーが発生した場合"""
    chiten = "0310917654321001001001"
    supplyList = [chiten]
    targetDate = date(2026, 8, 1)
    start_date = date(2026, 8, 1)
    end_date = date(2026, 8, 31)
    start_date_str = start_date.strftime("%Y%m%d")
    end_date_str = end_date.strftime("%Y%m%d")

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

    httpx_mock.add_exception(httpx.ReadTimeout("timeout"), url=url_for_30min)

    with pytest.raises(httpx.ReadTimeout):
        getTarget.execute_newcommer(chunks=supplyList, target_date=targetDate)


def test_get_ep_contracted_power_error(getTarget, httpx_mock):
    """契約電力取得時にエラーが発生"""
    chiten = "0310917654321001001001"
    supplyList = [chiten]
    targetDate = date(2026, 8, 1)
    start_date = date(2026, 8, 1)
    end_date = date(2026, 8, 31)
    start_date_str = start_date.strftime("%Y%m%d")
    end_date_str = end_date.strftime("%Y%m%d")
    # RESTAPIのスタブ設定
    # 30分値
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
            make_element(no, d, targetDate)
            for no in supplyList
            for d in range(1, end_date.day + 1)
        ],
    }

    httpx_mock.add_response(url=url_for_30min, json=json_data_for_30min)

    # 契約電力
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
    httpx_mock.add_exception(httpx.ReadTimeout("timeout"), url=url_for_contpower)

    with pytest.raises(httpx.ReadTimeout):
        getTarget.execute(chunks=supplyList, target_date=targetDate)

def test_get_ep_contracted_power_newcommer_error(getTarget, httpx_mock):
    """契約電力取得時にエラーが発生"""
    chiten = "0310917654321001001001"
    supplyList = [chiten]
    targetDate = date(2026, 8, 1)
    # start_date = date(2026, 8, 1)
    # end_date = date(2026, 8, 31)
    # start_date_str = start_date.strftime("%Y%m%d")
    # end_date_str = end_date.strftime("%Y%m%d")
    # RESTAPIのスタブ設定
    # 30分値

    for i in range(12):
        export_date = targetDate - relativedelta(months=i)
        start_date, end_date = getTarget._create_date_targetmonth(target_date=export_date)
        start_date_str = start_date.strftime("%Y%m%d")
        end_date_str = end_date.strftime("%Y%m%d")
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
                make_element(no, d, export_date)
                for no in supplyList
                for d in range(1, end_date.day + 1)
            ],
        }

        httpx_mock.add_response(url=url_for_30min, json=json_data_for_30min)

    # 契約電力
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
    httpx_mock.add_exception(httpx.ReadTimeout("timeout"), url=url_for_contpower)

    with pytest.raises(httpx.ReadTimeout):
        getTarget.execute_newcommer(chunks=supplyList, target_date=targetDate)
