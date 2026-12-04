import os

import pytest

from cndx_corp_batch.common.config import load_config
from cndx_corp_batch.common.context import BatchContext
from cndx_corp_batch.common.db import get_session
from cndx_corp_batch.common.dto.ep_contracted_power_dto import EpContractedPowerDto
from cndx_corp_batch.common.entity.t_ep_contracted_power_entity import (
    TEpContractedPower,
)
from cndx_corp_batch.common.logging import setup_logging
from cndx_corp_batch.domains.import_30min_cust.jobs.import_ep_contracted_power_job import (
    ImportEpContractedPowerJob,
)
from cndx_corp_batch.tests.import_30min_cust_tests import testUtils


@pytest.fixture
def getTarget():
    config = load_config()
    context: BatchContext = BatchContext(config)
    setup_logging(context.batch_id, context.batch_name)
    return ImportEpContractedPowerJob(context)


@pytest.fixture
def truncateData():
    with get_session() as session:
        session.query(TEpContractedPower).delete()
        session.commit()

def assertJson2DB(dbRes, jsonRes):
    """DB由来のデータとJSON由来のデータを比較する"""
    for i, item in enumerate(jsonRes):
        assert int(item['qsqb_dcis2_hvpw_ctrt']) == dbRes[i].qsqb_dcis2_hvpw_ctrt
        assert item['qsqb_dcis2_spl_pt_spc_no'] == dbRes[i].qsqb_dcis2_spl_pt_spc_no
        assert item['created_by'] == dbRes[i].created_by
        assert item['updated_by'] == dbRes[i].updated_by

def test_fetch_ep_constracted_power_no_data(
    getTarget, truncateData
):
    """登録対象リストが0件の場合"""
    res = []
    with get_session() as session:
        getTarget.execute(session, res)
    expected = 0
    actual = testUtils.countTable(TEpContractedPower)
    assert expected == actual

def test_fetch_ep_constracted_power_one_data_and_import(
    getTarget, truncateData
):
    """登録対象リストが1件の場合"""
    json_data = {"name":"QSKTQKYK01_cacheON_重複除外","elements":[{"QSQB_CTRT_MN":"24-01-0164017","QSQB_DCIS2_HVPW_CTRT":400,"QSQB_DCIS2_SPL_PT_SPC_NO":"0100111000020240300001","rn":1}]}

    with get_session() as session:
        getTarget.execute(session, json_data["elements"])

    expected = 1
    actual = testUtils.countTable(TEpContractedPower)
    assert expected == actual
    epConstractedPowers = testUtils.getEpConstractedPower()
    # Json_data をDTOに格納
    ep_powers = [EpContractedPowerDto(**item) for item in json_data["elements"]]
    # # Entityに変換
    ep_constracted_powers = [item.to_dict() for item in ep_powers]
    assertJson2DB(epConstractedPowers, ep_constracted_powers)

def test_fetch_ep_constracted_power_two_data_and_import(
    getTarget, truncateData
):
    """登録対象リストが1件の場合"""
    json_data = {"name":"QSKTQKYK01_cacheON_重複除外",
                 "elements":[{"QSQB_CTRT_MN":"24-01-0164017","QSQB_DCIS2_HVPW_CTRT":400,"QSQB_DCIS2_SPL_PT_SPC_NO":"0100111000020240300001","rn":1},
                             {"QSQB_CTRT_MN":"26-09-1839805","QSQB_DCIS2_HVPW_CTRT":350,"QSQB_DCIS2_SPL_PT_SPC_NO":"0110110000020260924001","rn":1},
                            ]}

    with get_session() as session:
        getTarget.execute(session, json_data["elements"])

    expected = 2
    actual = testUtils.countTable(TEpContractedPower)
    assert expected == actual
    epConstractedPowers = testUtils.getEpConstractedPower()
    # Json_data をDTOに格納
    ep_powers = [EpContractedPowerDto(**item) for item in json_data["elements"]]
    # # Entityに変換
    ep_constracted_powers = [item.to_dict() for item in ep_powers]
    assertJson2DB(epConstractedPowers, ep_constracted_powers)

def test_fetch_ep_constracted_power_one_data_and_import_error(
    getTarget, truncateData
):
    """RESTAPIのレスポンスが1件だったが、DB登録時にエラーとなる場合"""
    #キー重複を起こしエラーとする。
    testUtils.insertConstractedPower(chiten="0100111000020240300001", hvpw=0)

    json_data = {"name":"QSKTQKYK01_cacheON_重複除外","elements":[{"QSQB_CTRT_MN":"24-01-0164017","QSQB_DCIS2_HVPW_CTRT":400,"QSQB_DCIS2_SPL_PT_SPC_NO":"0100111000020240300001","rn":1}]}
    with get_session() as session:
        getTarget.execute(session, json_data["elements"])

    expected = 1
    actual = testUtils.countTable(TEpContractedPower)
    assert expected == actual
    epConstractedPowers = testUtils.getEpConstractedPower()
    assert "0100111000020240300001" == epConstractedPowers[0].qsqb_dcis2_spl_pt_spc_no
    #ダミーデータでは0としている項目を確認し、ロールバックの実施を検証する
    assert 0 == epConstractedPowers[0].qsqb_dcis2_hvpw_ctrt
