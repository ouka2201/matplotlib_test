import os

import pytest

from cndx_corp_batch.common.config import load_config
from cndx_corp_batch.common.context import BatchContext
from cndx_corp_batch.common.db import get_session
from cndx_corp_batch.common.dto.arve_customer_info_dto import (
    ArveCustomerInfoResponseDto,
)
from cndx_corp_batch.common.entity.t_arve_customer_info_entity import TArveCustomerInfo
from cndx_corp_batch.common.logging import setup_logging
from cndx_corp_batch.domains.import_30min_cust.jobs.import_arve_customer_job import (
    ImportArveCustomerJob,
)
from cndx_corp_batch.tests.import_30min_cust_tests import testUtils
from cndx_corp_batch.tests.import_30min_cust_tests.entity.m_user_organization_info_entity import (
    MUserOrganizationInfo,
)


@pytest.fixture
def getTarget():
    config = load_config()
    context: BatchContext = BatchContext(config)
    setup_logging(context.batch_id, context.batch_name)
    return ImportArveCustomerJob(context)


@pytest.fixture
def truncateData():
    with get_session() as session:
        session.query(TArveCustomerInfo).delete()
        session.query(MUserOrganizationInfo).delete()
        session.commit()

def assertJson2DB(dbRes, jsonRes):
    """DB由来のデータとJSON由来のデータを比較する"""
    for i, item in enumerate(jsonRes):
        assert item['cmn_supplypointspecificnum__c'] == dbRes[i].cmn_supplypointspecificnum__c
        assert item['cmn_businesstype__c'] == dbRes[i].cmn_businesstype__c
        assert item['cmn_oldcustomernum__c'] == dbRes[i].cmn_oldcustomernum__c
        assert item['cmn_demandlocationaddress__c'] == dbRes[i].cmn_demandlocationaddress__c
        assert item['cmn_linkedsourcecontractitem__c'] == dbRes[i].cmn_linkedsourcecontractitem__c
        assert item['cmn_contractenddate2__c'] == dbRes[i].cmn_contractenddate2__c
        assert item['cmn_contractstatus__c'] == dbRes[i].cmn_contractstatus__c
        assert item['cmn_demandlocationfullname_ref__c'] == dbRes[i].cmn_demandlocationfullname_ref__c
        assert item['cmn_salescontactaccount__c'] == dbRes[i].cmn_salescontactaccount__c
        assert item['cmn_user_performanceaccountabilityrep__c'] == dbRes[i].cmn_user_performanceaccountabilityrep__c
        # 以下2項目は組織ID紐づけによりJsonデータと変わるため別項で確認
        # assert item['org_id'] == dbRes[i].org_id
        # assert item['user_org_name'] == dbRes[i].user_org_name
        assert item['recordtypeid'] == dbRes[i].recordtypeid
        assert item['status__c'] == dbRes[i].status__c
        assert item['created_by'] == dbRes[i].created_by
        assert item['updated_by'] == dbRes[i].updated_by

def test_fetch_arve_info_no_data(
    getTarget, truncateData,httpx_mock
):
    """RESTAPIのレスポンスが0件だった場合"""

    # RESTAPIのスタブ設定
    url = os.getenv("TDV_SERVER_URL") + os.getenv("ARVE_ENDPOINT") + "?$start_index=0&$count=10000"
    httpx_mock.add_response(
        url=url,
        json={"name":"D4ZT30T01_cacheON_indexON","elements":[]}
    )

    getTarget.execute()
    expected = 0
    actual = testUtils.countTable(TArveCustomerInfo)
    assert expected == actual

def test_fetch_arve_info_one_data_and_import(
    getTarget, truncateData,httpx_mock
):
    """RESTAPIのレスポンスが1件だった場合"""
    # RESTAPIのスタブ設定
    url = os.getenv("TDV_SERVER_URL") + os.getenv("ARVE_ENDPOINT") + "?$start_index=0&$count=10000"

    json_data = {"name":"お客様情報_部分負荷検証用",
                 "elements":[{"Name":"CI-26-10-0483451",
                              "CMN_BusinessType__c":"2：高圧",
                              "CMN_OldCustomerNum__c":"0010000001728100",
                              "CMN_SupplyPointSpecificNum__c":"0310112000100000017281",
                              "CMN_DemandLocationAddress__c":"東京都中央区銀座８丁目１３番１号",
                              "CMN_LinkedSourceContractItem__c":None, #DENODOの返しはnullだが、Pythonテスト上はNoneに変える必要がある
                              "CMN_ContractEndDate2__c":"2027-03-31",
                              "CMN_ContractStatus__c":"契約中",
                              "CMN_DemandLocationFullName_Ref__c":"ＣＮＤＸＳＴＥＰ４",
                              "CMN_SalesContactAccount__c":"ミドル",
                              "CMN_User_PerformanceAccountAbilityRep__c":"ケイウッド-営業マン01",
                              "RecordTypeId":"0122r000000CgkcAAC",
                              "KyokyuChitenTokuteiBango__c":"0310112000100000017281",
                              "Status__c":"契約中"}]}
    httpx_mock.add_response(
        url=url,
        json=json_data
    )
    # 組織IDの紐づけ用にデータを登録
    orgId = "1234567890"
    orgName = "ケイウッド"
    testUtils.insertUserOrgInfo(orgId=orgId, orgName=orgName)

    getTarget.execute()
    expected = 1
    actual = testUtils.countTable(TArveCustomerInfo)
    assert expected == actual
    arveInfos = testUtils.getArve()
    # Json_data をDTOに格納
    arve_custs = [ArveCustomerInfoResponseDto(**item) for item in json_data["elements"]]
    # # Entityに変換
    arve_customer_infos = [item.to_dict() for item in arve_custs]
    assertJson2DB(arveInfos, arve_customer_infos)
    # 組織ID紐づけ結果の確認
    assert orgId == arveInfos[0].org_id
    assert orgName == arveInfos[0].user_org_name

def test_fetch_arve_info_two_data_and_import(
    getTarget, truncateData,httpx_mock
):
    """RESTAPIのレスポンスが2件だった場合"""
    # RESTAPIのスタブ設定
    url = os.getenv("TDV_SERVER_URL") + os.getenv("ARVE_ENDPOINT") + "?$start_index=0&$count=10000"

    json_data = {"name":"お客様情報_部分負荷検証用",
                 "elements":[{"Name":"CI-26-10-0462482",
                              "CMN_BusinessType__c":"2：高圧",
                              "CMN_OldCustomerNum__c":"0010000000287900",
                              "CMN_SupplyPointSpecificNum__c":"0310112000100000002879",
                              "CMN_DemandLocationAddress__c":"東京都中央区銀座８丁目１３番１号",
                              "CMN_LinkedSourceContractItem__c":None, #DENODOの返しはnullだが、Pythonテスト上はNoneに変える必要がある
                              "CMN_ContractEndDate2__c":"2027-03-31",
                              "CMN_ContractStatus__c":"契約中",
                              "CMN_DemandLocationFullName_Ref__c":"ＣＮＤＸＳＴＥＰ４",
                              "CMN_SalesContactAccount__c":"ミドル",
                              "CMN_User_PerformanceAccountAbilityRep__c":"ケイウッド-営業マン01",
                              "RecordTypeId":"0122r000000CgkcAAC",
                              "KyokyuChitenTokuteiBango__c":"0310112000100000002879",
                              "Status__c":"契約中"},
                             {"Name":"CI-26-10-0483451",
                              "CMN_BusinessType__c":"2：高圧",
                              "CMN_OldCustomerNum__c":"0010000001728100",
                              "CMN_SupplyPointSpecificNum__c":"0310112000100000017281",
                              "CMN_DemandLocationAddress__c":"東京都中央区銀座８丁目１３番１号",
                              "CMN_LinkedSourceContractItem__c":None, #DENODOの返しはnullだが、Pythonテスト上はNoneに変える必要がある
                              "CMN_ContractEndDate2__c":"2027-03-31",
                              "CMN_ContractStatus__c":"契約中",
                              "CMN_DemandLocationFullName_Ref__c":"ＣＮＤＸＳＴＥＰ４",
                              "CMN_SalesContactAccount__c":"ミドル",
                              "CMN_User_PerformanceAccountAbilityRep__c":"ケイウッド-営業マン01",
                              "RecordTypeId":"0122r000000CgkcAAC",
                              "KyokyuChitenTokuteiBango__c":"0310112000100000017281",
                              "Status__c":"契約中"}]}
    httpx_mock.add_response(
        url=url,
        json=json_data
    )

    getTarget.execute()
    expected = 2
    actual = testUtils.countTable(TArveCustomerInfo)
    assert expected == actual
    arveInfos = testUtils.getArve()
    # Json_data をDTOに格納
    arve_custs = [ArveCustomerInfoResponseDto(**item) for item in json_data["elements"]]
    # # Entityに変換
    arve_customer_infos = [item.to_dict() for item in arve_custs]
    assertJson2DB(arveInfos, arve_customer_infos)

def test_fetch_arve_info_one_data_and_import_error(
    getTarget, truncateData,httpx_mock
):
    """RESTAPIのレスポンスが1件だったが、DB登録時にエラーとなる場合"""
    #キー重複を起こしエラーとする。
    testUtils.insertArveCust(chiten="0310112000100000017281")

    # RESTAPIのスタブ設定
    url = os.getenv("TDV_SERVER_URL") + os.getenv("ARVE_ENDPOINT") + "?$start_index=0&$count=10000"

    json_data = {"name":"お客様情報_部分負荷検証用",
                 "elements":[{"Name":"CI-26-10-0483451",
                              "CMN_BusinessType__c":"2：高圧",
                              "CMN_OldCustomerNum__c":"0010000001728100",
                              "CMN_SupplyPointSpecificNum__c":"0310112000100000017281",
                              "CMN_DemandLocationAddress__c":"東京都中央区銀座８丁目１３番１号",
                              "CMN_LinkedSourceContractItem__c":None, #DENODOの返しはnullだが、Pythonテスト上はNoneに変える必要がある
                              "CMN_ContractEndDate2__c":"2027-03-31",
                              "CMN_ContractStatus__c":"契約中",
                              "CMN_DemandLocationFullName_Ref__c":"ＣＮＤＸＳＴＥＰ４",
                              "CMN_SalesContactAccount__c":"ミドル",
                              "CMN_User_PerformanceAccountAbilityRep__c":"ケイウッド-営業マン01",
                              "RecordTypeId":"0122r000000CgkcAAC",
                              "KyokyuChitenTokuteiBango__c":"0310112000100000017281",
                              "Status__c":"契約中"}]}
    httpx_mock.add_response(
        url=url,
        json=json_data
    )

    getTarget.execute()
    expected = 1
    actual = testUtils.countTable(TArveCustomerInfo)
    assert expected == actual
    arveInfos = testUtils.getArve()
    assert "0310112000100000017281" == arveInfos[0].cmn_supplypointspecificnum__c
    #ダミーデータではNullとしている項目を確認し、ロールバックの実施を検証する
    assert None == arveInfos[0].cmn_demandlocationaddress__c
