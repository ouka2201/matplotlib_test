-- 専用KT DBのみ。全文を単一のDO文として実行。6表退避と初期化は同一トランザクション。
DO $kt3101$
DECLARE
  mismatch text;
BEGIN
  IF to_regnamespace('kt3101_bak_20261015') IS NOT NULL THEN
    RAISE EXCEPTION '退避先が存在するため中止。重ねて実行しないでください';
  END IF;
  LOCK TABLE db_corp.t_arve_customer_info,
             db_corp.t_historical_arve_customer_info,
             db_corp.t_30min_import_mng,
             db_corp.t_ep_contracted_power,
             db_corp.t_ep_electricity_data_30min,
             db_corp.t_electricity_data_30min IN ACCESS EXCLUSIVE MODE NOWAIT;
  LOCK TABLE db_corp.m_building, db_corp.m_corporate_basic IN SHARE MODE NOWAIT;
  SELECT string_agg(item, ', ' ORDER BY n) INTO mismatch
  FROM (VALUES
    (1, 't_arve_customer_info', 49997, (SELECT count(*) FROM db_corp.t_arve_customer_info)),
    (2, 't_historical_arve_customer_info', 91759, (SELECT count(*) FROM db_corp.t_historical_arve_customer_info)),
    (3, 't_30min_import_mng', 49997, (SELECT count(*) FROM db_corp.t_30min_import_mng)),
    (4, 't_ep_contracted_power', 49991, (SELECT count(*) FROM db_corp.t_ep_contracted_power)),
    (5, 't_ep_electricity_data_30min', 1550420, (SELECT count(*) FROM db_corp.t_ep_electricity_data_30min)),
    (6, 't_electricity_data_30min', 40486, (SELECT count(*) FROM db_corp.t_electricity_data_30min)),
    (7, '8月履歴', 49995, (SELECT count(*) FROM db_corp.t_historical_arve_customer_info WHERE acquisition_year_month='202608')),
    (8, '9月履歴', 41764, (SELECT count(*) FROM db_corp.t_historical_arve_customer_info WHERE acquisition_year_month='202609')),
    (9, '正常系の現行ARVE', 2, (SELECT count(*) FROM db_corp.t_arve_customer_info WHERE cmn_supplypointspecificnum__c IN ('0310112000199999900001','0310112000199999900002'))),
    (10, '8月履歴と現行ARVE（正常系2地点以外）の一致', 49995, (SELECT count(*) FROM db_corp.t_historical_arve_customer_info h JOIN db_corp.t_arve_customer_info a USING (cmn_supplypointspecificnum__c)
       WHERE h.acquisition_year_month='202608' AND a.cmn_supplypointspecificnum__c NOT IN ('0310112000199999900001','0310112000199999900002'))),
    (11, '8月管理・取込完了', 49997, (SELECT count(*) FROM db_corp.t_30min_import_mng m JOIN db_corp.t_arve_customer_info a ON a.cmn_supplypointspecificnum__c=m.supply_point_number
       WHERE target_year_month='202608' AND create_status='3')),
    (12, '8月管理・連携済み', 2, (SELECT count(*) FROM db_corp.t_30min_import_mng WHERE linked_date IS NOT NULL)),
    (13, '正常系の有効拠点と法人', 2, (SELECT count(DISTINCT b.supply_point_number) FROM db_corp.m_building b
       JOIN db_corp.m_corporate_basic c ON c.corporate_number=b.corporate_number
       WHERE b.supply_point_number IN ('0310112000199999900001','0310112000199999900002') AND NOT b.delete_flg AND c.corporate_number='0000000000000')),
    (14, '現行ARVEに紐づく有効拠点', 2, (SELECT count(*) FROM db_corp.m_building b JOIN db_corp.t_arve_customer_info a
       ON a.cmn_supplypointspecificnum__c=b.supply_point_number WHERE NOT b.delete_flg)),
    (15, '正常系の8月連携先', 62, (SELECT count(*) FROM db_corp.t_electricity_data_30min WHERE supply_point_number IN ('0310112000199999900001','0310112000199999900002') AND acquisition_date BETWEEN '20260801' AND '20260831')),
    (16, '正常系の契約', 0, (SELECT count(*) FROM db_corp.t_ep_contracted_power WHERE qsqb_dcis2_spl_pt_spc_no IN ('0310112000199999900001','0310112000199999900002'))),
    (17, '正常系のEP日数', 730, (SELECT count(*) FROM db_corp.t_ep_electricity_data_30min WHERE t01_kyo_ctn_tok_no IN ('0310112000199999900001','0310112000199999900002') AND t01_get_ymd BETWEEN '20250901' AND '20260831')),
    (18, '8月EP日数', 1549752, (SELECT count(*) FROM db_corp.t_ep_electricity_data_30min WHERE t01_get_ymd BETWEEN '20260801' AND '20260831'))
  ) AS checks(n,item,expected,actual) WHERE expected<>actual;
  IF mismatch IS NOT NULL THEN
    RAISE EXCEPTION 'ダンプとの差異あり。中止項目 %', mismatch;
  END IF;

  CREATE SCHEMA kt3101_bak_20261015;
  REVOKE ALL ON SCHEMA kt3101_bak_20261015 FROM PUBLIC;
  CREATE TABLE kt3101_bak_20261015.t_arve_customer_info AS TABLE db_corp.t_arve_customer_info;
  IF (SELECT count(*) FROM kt3101_bak_20261015.t_arve_customer_info) <> 49997 THEN
    RAISE EXCEPTION 't_arve_customer_info 退避件数不一致';
  END IF;
  CREATE TABLE kt3101_bak_20261015.t_historical_arve_customer_info AS TABLE db_corp.t_historical_arve_customer_info;
  IF (SELECT count(*) FROM kt3101_bak_20261015.t_historical_arve_customer_info) <> 91759 THEN
    RAISE EXCEPTION 't_historical_arve_customer_info 退避件数不一致';
  END IF;
  CREATE TABLE kt3101_bak_20261015.t_30min_import_mng AS TABLE db_corp.t_30min_import_mng;
  IF (SELECT count(*) FROM kt3101_bak_20261015.t_30min_import_mng) <> 49997 THEN
    RAISE EXCEPTION 't_30min_import_mng 退避件数不一致';
  END IF;
  CREATE TABLE kt3101_bak_20261015.t_ep_contracted_power AS TABLE db_corp.t_ep_contracted_power;
  IF (SELECT count(*) FROM kt3101_bak_20261015.t_ep_contracted_power) <> 49991 THEN
    RAISE EXCEPTION 't_ep_contracted_power 退避件数不一致';
  END IF;
  CREATE TABLE kt3101_bak_20261015.t_ep_electricity_data_30min AS TABLE db_corp.t_ep_electricity_data_30min;
  IF (SELECT count(*) FROM kt3101_bak_20261015.t_ep_electricity_data_30min) <> 1550420 THEN
    RAISE EXCEPTION 't_ep_electricity_data_30min 退避件数不一致';
  END IF;
  CREATE TABLE kt3101_bak_20261015.t_electricity_data_30min AS TABLE db_corp.t_electricity_data_30min;
  IF (SELECT count(*) FROM kt3101_bak_20261015.t_electricity_data_30min) <> 40486 THEN
    RAISE EXCEPTION 't_electricity_data_30min 退避件数不一致';
  END IF;

  -- 取込時に残る49,995地点を9月履歴へ退避させ、2地点だけを新規にする。
  DELETE FROM db_corp.t_historical_arve_customer_info WHERE acquisition_year_month='202609';
  DELETE FROM db_corp.t_arve_customer_info WHERE cmn_supplypointspecificnum__c IN ('0310112000199999900001','0310112000199999900002');
  -- 3表とも今回の再取込対象。既存の完了、契約PK重複、EPの上書き計上を避ける。
  TRUNCATE TABLE db_corp.t_30min_import_mng, db_corp.t_ep_contracted_power, db_corp.t_ep_electricity_data_30min;
  -- 他の8月連携済み62行は残す。
  DELETE FROM db_corp.t_electricity_data_30min
  WHERE supply_point_number IN ('0310112000199999900001','0310112000199999900002') AND acquisition_date BETWEEN '20260801' AND '20260831';

  IF (SELECT count(*) FROM db_corp.t_arve_customer_info)<>49995
     OR (SELECT count(*) FROM db_corp.t_historical_arve_customer_info)<>49995
     OR (SELECT count(*) FROM db_corp.t_electricity_data_30min)<>40424 THEN
    RAISE EXCEPTION '準備後件数不一致';
  END IF;
END
$kt3101$;
