from datetime import datetime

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
from cndx_corp_batch.common.time import get_current_time
from cndx_corp_batch.tests.import_30min_cust_tests.entity.m_user_organization_info_entity import (
    MUserOrganizationInfo,
)


def countTable(entityClazz) -> int:
    """指定したEntityが表すテーブルの件数を取得する"""
    with get_session() as session:
        return session.query(entityClazz).count()


def insertArveCust(chiten: str, created_at: datetime = get_current_time()):
    """ARVEお客様情報テーブルに指定の地点番号でデータを作成する"""
    with get_session() as session:
        # ARVEお客様情報テーブル
        entity = TArveCustomerInfo()
        entity.cmn_supplypointspecificnum__c = chiten
        entity.created_by = "test01"
        entity.created_at = created_at
        session.add(entity)
        session.commit()


def insertHistArveCust(chiten: str, targetym: str):
    """過去分ARVEお客様情報テーブルに指定の地点、指定の対象年月でデータを作成する"""
    with get_session() as session:

        # 過去分ARVEお客様情報テーブル
        entity = THistoricalArveCustomerInfo()
        entity.cmn_supplypointspecificnum__c = chiten
        entity.acquisition_year_month = targetym
        entity.created_by = "test01"
        entity.created_at = get_current_time()
        session.add(entity)

        session.commit()


def insertConstractedPower(
    chiten: str, hvpw: int, created_at: datetime = get_current_time()
):
    """EP参照基盤契約電力テーブルに指定の地点、契約電力でデータを作成する"""
    with get_session() as session:

        # EP参照基盤契約電力テーブル
        entity = TEpContractedPower()
        entity.qsqb_dcis2_spl_pt_spc_no = chiten
        entity.qsqb_dcis2_hvpw_ctrt = hvpw
        entity.created_by = "test01"
        entity.created_at = created_at
        session.add(entity)
        session.commit()


def insert30min(chiten: str, getymd: str):
    """30分値電力量テーブルに指定の地点、取得年月日でデータを作成する
    電力量はコマ数と同値を設定"""
    with get_session() as session:

        # 30分値電力量テーブル
        entity = TEpElectricityData30min()
        entity.t01_kyo_ctn_tok_no = chiten
        entity.t01_get_ymd = getymd
        entity.t01_kskj_ksu = "0"
        entity.t01_fsij_ksu = "0"
        entity.t01_30t_syr01 = "1"
        entity.t01_30t_syr02 = "2"
        entity.t01_30t_syr03 = "3"
        entity.t01_30t_syr04 = "4"
        entity.t01_30t_syr05 = "5"
        entity.t01_30t_syr06 = "6"
        entity.t01_30t_syr07 = "7"
        entity.t01_30t_syr08 = "8"
        entity.t01_30t_syr09 = "9"
        entity.t01_30t_syr10 = "10"
        entity.t01_30t_syr11 = "11"
        entity.t01_30t_syr12 = "12"
        entity.t01_30t_syr13 = "13"
        entity.t01_30t_syr14 = "14"
        entity.t01_30t_syr15 = "15"
        entity.t01_30t_syr16 = "16"
        entity.t01_30t_syr17 = "17"
        entity.t01_30t_syr18 = "18"
        entity.t01_30t_syr19 = "19"
        entity.t01_30t_syr20 = "20"
        entity.t01_30t_syr21 = "21"
        entity.t01_30t_syr22 = "22"
        entity.t01_30t_syr23 = "23"
        entity.t01_30t_syr24 = "24"
        entity.t01_30t_syr25 = "25"
        entity.t01_30t_syr26 = "26"
        entity.t01_30t_syr27 = "27"
        entity.t01_30t_syr28 = "28"
        entity.t01_30t_syr29 = "29"
        entity.t01_30t_syr30 = "30"
        entity.t01_30t_syr31 = "31"
        entity.t01_30t_syr32 = "32"
        entity.t01_30t_syr33 = "33"
        entity.t01_30t_syr34 = "34"
        entity.t01_30t_syr35 = "35"
        entity.t01_30t_syr36 = "36"
        entity.t01_30t_syr37 = "37"
        entity.t01_30t_syr38 = "38"
        entity.t01_30t_syr39 = "39"
        entity.t01_30t_syr40 = "40"
        entity.t01_30t_syr41 = "41"
        entity.t01_30t_syr42 = "42"
        entity.t01_30t_syr43 = "43"
        entity.t01_30t_syr44 = "44"
        entity.t01_30t_syr45 = "45"
        entity.t01_30t_syr46 = "46"
        entity.t01_30t_syr47 = "47"
        entity.t01_30t_syr48 = "48"
        entity.created_by = "test01"
        entity.created_at = get_current_time()
        session.add(entity)
        session.commit()


def insert30minmng(chiten: str, targetym: str, status: str):
    """30分値取込管理テーブルに指定の地点、対象年月、ステータスでデータを作成する"""
    with get_session() as session:

        # 30分値取込管理テーブル
        entity = T30minImportMng()
        entity.supply_point_number = chiten
        entity.target_year_month = targetym
        entity.create_status = status
        entity.created_by = "test01"
        entity.created_at = get_current_time()
        session.add(entity)
        session.commit()


def insertUserOrgInfo(orgId: str, orgName: str, deleteFlg: bool = False):
    """利用者組織情報テーブルに指定の組織ID,組織名でデータを作成する"""
    with get_session() as session:

        # 利用者組織情報テーブル
        entity = MUserOrganizationInfo()
        entity.org_id = orgId
        entity.org_name = orgName
        entity.delete_flg = deleteFlg
        entity.created_by = "test01"
        entity.created_at = get_current_time()
        session.add(entity)
        session.commit()


def getHistArve():
    """過去分ARVEお客様情報のデータを全件取得する。ソート順は取得年月、供給地点特定番号"""
    with get_session() as session:
        return (
            session.query(THistoricalArveCustomerInfo)
            .order_by(
                THistoricalArveCustomerInfo.acquisition_year_month,
                THistoricalArveCustomerInfo.cmn_supplypointspecificnum__c,
            )
            .all()
        )


def getArve():
    """ARVEお客様情報のデータを全件取得する。ソート順は供給地点特定番号"""
    with get_session() as session:
        return (
            session.query(TArveCustomerInfo)
            .order_by(
                TArveCustomerInfo.cmn_supplypointspecificnum__c,
            )
            .all()
        )


def getEpConstractedPower():
    """EP契約電力のデータを全件取得する。ソート順は供給地点特定番号"""
    with get_session() as session:
        return (
            session.query(TEpContractedPower)
            .order_by(
                TEpContractedPower.qsqb_dcis2_spl_pt_spc_no,
            )
            .all()
        )


def getEp30min():
    """30分値のデータを全件取得する。ソート順は供給地点特定番号と取得年月日"""
    with get_session() as session:
        return (
            session.query(TEpElectricityData30min)
            .order_by(
                TEpElectricityData30min.t01_kyo_ctn_tok_no,
                TEpElectricityData30min.t01_get_ymd,
            )
            .all()
        )
