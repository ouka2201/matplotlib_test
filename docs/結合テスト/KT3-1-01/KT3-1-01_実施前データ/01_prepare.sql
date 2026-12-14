\set ON_ERROR_STOP on
\encoding UTF8
BEGIN;
SET LOCAL search_path = db_corp, pg_catalog;
-- バッチが全件入替する表と、取込・連携判定に影響する行を確認する。
DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM t_arve_customer_info)
     OR EXISTS (SELECT 1 FROM t_historical_arve_customer_info WHERE acquisition_year_month >= '202609')
     OR EXISTS (SELECT 1 FROM t_ep_contracted_power)
     OR EXISTS (SELECT 1 FROM t_30min_import_mng WHERE target_year_month = '202608') THEN
    RAISE EXCEPTION '初期状態が異なります。専用KT環境のスナップショットを確認してください。';
  END IF;
  IF NOT EXISTS (SELECT 1 FROM m_user_organization_info WHERE org_id = 'TEP') THEN
    RAISE EXCEPTION '組織 TEP が未登録です';
  END IF;
  IF EXISTS (SELECT 1 FROM m_building WHERE supply_point_number IN ('0310112000199999900001','0310112000199999900002') AND NOT delete_flg)
    OR EXISTS (SELECT 1 FROM t_ep_electricity_data_30min WHERE t01_kyo_ctn_tok_no IN ('0310112000199999900001','0310112000199999900002') AND t01_get_ymd BETWEEN '20250901' AND '20260831')
    OR EXISTS (SELECT 1 FROM t_electricity_data_30min WHERE supply_point_number IN ('0310112000199999900001','0310112000199999900002') AND acquisition_date BETWEEN '20260801' AND '20260831') THEN
    RAISE EXCEPTION '正常系2地点に既存の有効拠点または対象期間の電力量があります';
  END IF;
  PERFORM cmn_kigyoid_fk__c FROM t_arve_customer_info LIMIT 0;
END $$;

\copy db_corp.m_corporate_basic(corporate_number, company_name, delete_flg, created_by, created_at) FROM 'DB/m_corporate_basic.csv' WITH (FORMAT csv, HEADER true)
\copy db_corp.m_building(corporate_number, agreement_category, org_id, building_id, location_identifier_name, ep_customer_number, supply_point_number, delete_flg, created_by, created_at) FROM 'DB/m_building.csv' WITH (FORMAT csv, HEADER true)
\copy db_corp.t_arve_customer_info(cmn_supplypointspecificnum__c, cmn_businesstype__c, cmn_oldcustomernum__c, cmn_demandlocationaddress__c, cmn_linkedsourcecontractitem__c, cmn_contractenddate2__c, cmn_contractstatus__c, cmn_demandlocationfullname_ref__c, cmn_salescontactaccount__c, cmn_user_performanceaccountabilityrep__c, recordtypeid, status__c, org_id, user_org_name, created_by, created_at) FROM 'DB/t_arve_customer_info.csv' WITH (FORMAT csv, HEADER true)

DO $$
BEGIN
  IF (SELECT count(*) FROM t_arve_customer_info) <> 1
    OR NOT EXISTS (SELECT 1 FROM t_arve_customer_info WHERE cmn_supplypointspecificnum__c='0310112000199999900002')
    OR (SELECT count(*) FROM m_corporate_basic WHERE created_by='KT3-1-01') <> 1
    OR (SELECT count(*) FROM m_building WHERE created_by='KT3-1-01') <> 1
    OR NOT EXISTS (SELECT 1 FROM m_building b JOIN m_corporate_basic c USING (corporate_number)
                   WHERE b.supply_point_number='0310112000199999900001' AND NOT b.delete_flg
                     AND b.created_by='KT3-1-01' AND c.created_by='KT3-1-01') THEN
    RAISE EXCEPTION '投入件数または地点番号が不正です。旧版CSVの使用有無を確認してください';
  END IF;
END $$;
COMMIT;
