import pytest

from cndx_corp_batch.common.config import load_config
from cndx_corp_batch.common.context import BatchContext
from cndx_corp_batch.common.db import get_session
from cndx_corp_batch.common.dto.ep_electricity_data_30min_dto import (
    EpElectricityData30minDto,
)
from cndx_corp_batch.common.entity.t_ep_electricity_data_30min_entity import (
    TEpElectricityData30min,
)
from cndx_corp_batch.common.logging import setup_logging
from cndx_corp_batch.domains.import_30min_cust.jobs.import_ep_electricity_data_30min_job import (
    ImportEpElectricityData30min,
)
from cndx_corp_batch.tests.import_30min_cust_tests import testUtils


@pytest.fixture
def getTarget():
    config = load_config()
    context: BatchContext = BatchContext(config)
    setup_logging(context.batch_id, context.batch_name)
    return ImportEpElectricityData30min(context)


@pytest.fixture
def truncateData():
    with get_session() as session:
        session.query(TEpElectricityData30min).delete()
        session.commit()


def make_element(customer_no, d):
    rec = {
        "T01_KYO_CTN_TOK_NO": customer_no,
        "T01_GET_YMD": f"202509{d:02d}",
        "T01_KSKJ_KSU": "0 ",
        "T01_FSIJ_KSU": "0 ",
    }
    for koma in range(1, 49):
        rec[f"T01_30T_SYR{koma:02d}"] = f"{d:06d}.{koma:02d}"
    return rec


def assertJson2DB(dbRes, jsonRes):
    """DB由来のデータとJSON由来のデータを比較する"""
    for i, item in enumerate(jsonRes):
        assert item["t01_kyo_ctn_tok_no"] == dbRes[i].t01_kyo_ctn_tok_no
        assert item["t01_get_ymd"] == dbRes[i].t01_get_ymd
        assert item["t01_kskj_ksu"] == dbRes[i].t01_kskj_ksu
        assert item["t01_fsij_ksu"] == dbRes[i].t01_fsij_ksu
        assert item["t01_30t_syr01"] == dbRes[i].t01_30t_syr01
        assert item["t01_30t_syr02"] == dbRes[i].t01_30t_syr02
        assert item["t01_30t_syr03"] == dbRes[i].t01_30t_syr03
        assert item["t01_30t_syr04"] == dbRes[i].t01_30t_syr04
        assert item["t01_30t_syr05"] == dbRes[i].t01_30t_syr05
        assert item["t01_30t_syr06"] == dbRes[i].t01_30t_syr06
        assert item["t01_30t_syr07"] == dbRes[i].t01_30t_syr07
        assert item["t01_30t_syr08"] == dbRes[i].t01_30t_syr08
        assert item["t01_30t_syr09"] == dbRes[i].t01_30t_syr09
        assert item["t01_30t_syr10"] == dbRes[i].t01_30t_syr10
        assert item["t01_30t_syr11"] == dbRes[i].t01_30t_syr11
        assert item["t01_30t_syr12"] == dbRes[i].t01_30t_syr12
        assert item["t01_30t_syr13"] == dbRes[i].t01_30t_syr13
        assert item["t01_30t_syr14"] == dbRes[i].t01_30t_syr14
        assert item["t01_30t_syr15"] == dbRes[i].t01_30t_syr15
        assert item["t01_30t_syr16"] == dbRes[i].t01_30t_syr16
        assert item["t01_30t_syr17"] == dbRes[i].t01_30t_syr17
        assert item["t01_30t_syr18"] == dbRes[i].t01_30t_syr18
        assert item["t01_30t_syr19"] == dbRes[i].t01_30t_syr19
        assert item["t01_30t_syr20"] == dbRes[i].t01_30t_syr20
        assert item["t01_30t_syr21"] == dbRes[i].t01_30t_syr21
        assert item["t01_30t_syr22"] == dbRes[i].t01_30t_syr22
        assert item["t01_30t_syr23"] == dbRes[i].t01_30t_syr23
        assert item["t01_30t_syr24"] == dbRes[i].t01_30t_syr24
        assert item["t01_30t_syr25"] == dbRes[i].t01_30t_syr25
        assert item["t01_30t_syr26"] == dbRes[i].t01_30t_syr26
        assert item["t01_30t_syr27"] == dbRes[i].t01_30t_syr27
        assert item["t01_30t_syr28"] == dbRes[i].t01_30t_syr28
        assert item["t01_30t_syr29"] == dbRes[i].t01_30t_syr29
        assert item["t01_30t_syr30"] == dbRes[i].t01_30t_syr30
        assert item["t01_30t_syr31"] == dbRes[i].t01_30t_syr31
        assert item["t01_30t_syr32"] == dbRes[i].t01_30t_syr32
        assert item["t01_30t_syr33"] == dbRes[i].t01_30t_syr33
        assert item["t01_30t_syr34"] == dbRes[i].t01_30t_syr34
        assert item["t01_30t_syr35"] == dbRes[i].t01_30t_syr35
        assert item["t01_30t_syr36"] == dbRes[i].t01_30t_syr36
        assert item["t01_30t_syr37"] == dbRes[i].t01_30t_syr37
        assert item["t01_30t_syr38"] == dbRes[i].t01_30t_syr38
        assert item["t01_30t_syr39"] == dbRes[i].t01_30t_syr39
        assert item["t01_30t_syr40"] == dbRes[i].t01_30t_syr40
        assert item["t01_30t_syr41"] == dbRes[i].t01_30t_syr41
        assert item["t01_30t_syr42"] == dbRes[i].t01_30t_syr42
        assert item["t01_30t_syr43"] == dbRes[i].t01_30t_syr43
        assert item["t01_30t_syr44"] == dbRes[i].t01_30t_syr44
        assert item["t01_30t_syr45"] == dbRes[i].t01_30t_syr45
        assert item["t01_30t_syr46"] == dbRes[i].t01_30t_syr46
        assert item["t01_30t_syr47"] == dbRes[i].t01_30t_syr47
        assert item["t01_30t_syr48"] == dbRes[i].t01_30t_syr48


def test_fetch_ep_30min_no_data(getTarget, truncateData):
    """登録対象リストが0件の場合"""
    res = []
    with get_session() as session:
        getTarget.execute(session, res)
    expected = 0
    actual = testUtils.countTable(TEpElectricityData30min)
    assert expected == actual


def test_fetch_ep_30min_one_data_and_import(getTarget, truncateData):
    """登録対象地点リストが1件の場合"""
    json_data = {
        "name": "D4ZT30T01_cacheON_indexON",
        "elements": [
            make_element(no, d)
            for no in ["0310917654321001001001"]
            for d in range(1, 31)
        ],
    }

    with get_session() as session:
        getTarget.execute(session, json_data["elements"])

    expected = 30
    actual = testUtils.countTable(TEpElectricityData30min)
    assert expected == actual
    ep30minDB = testUtils.getEp30min()
    # Json_data をDTOに格納
    ep_30mins = [EpElectricityData30minDto(**item) for item in json_data["elements"]]
    # # Entityに変換
    ep_electricityData_30mins = [item.to_dict() for item in ep_30mins]
    assertJson2DB(ep30minDB, ep_electricityData_30mins)


def test_fetch_ep_30min_two_data_and_import(getTarget, truncateData):
    """登録対象地点リストが2件の場合"""
    json_data = {
        "name": "D4ZT30T01_cacheON_indexON",
        "elements": [
            make_element(no, d)
            for no in ["0310917654321001001001", "0310917654321001001002"]
            for d in range(1, 31)
        ],
    }
    with get_session() as session:
        getTarget.execute(session, json_data["elements"])

    expected = 60
    actual = testUtils.countTable(TEpElectricityData30min)
    assert expected == actual
    ep30minsDB = testUtils.getEp30min()
    # Json_data をDTOに格納
    ep_30mins = [EpElectricityData30minDto(**item) for item in json_data["elements"]]
    # # Entityに変換
    ep_electricityData_30mins = [item.to_dict() for item in ep_30mins]
    assertJson2DB(ep30minsDB, ep_electricityData_30mins)


def test_fetch_ep_30min_one_data_and_import_error(getTarget, truncateData):
    """RESTAPIのレスポンスが1件だったが、DB登録時にエラーとなる場合"""
    # キー重複を起こしエラーとする。
    testUtils.insert30min(chiten="0310917654321001001001", getymd="20250910")

    json_data = {
        "name": "D4ZT30T01_cacheON_indexON",
        "elements": [
            make_element(no, d)
            for d in range(1, 31)
            for no in ("0310917654321001001001")
        ],
    }
    with get_session() as session:
        getTarget.execute(session, json_data["elements"])

    expected = 1
    actual = testUtils.countTable(TEpElectricityData30min)
    assert expected == actual

    ep30minsDB = testUtils.getEp30min()
    assert "0310917654321001001001" == ep30minsDB[0].t01_kyo_ctn_tok_no
    # ダミーデータでは0としている項目を確認し、ロールバックの実施を検証する
    assert "20" == ep30minsDB[0].t01_30t_syr20
