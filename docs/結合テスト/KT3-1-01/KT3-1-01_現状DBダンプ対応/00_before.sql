-- 接続先と2026-12-15取得ダンプの主要件数を照合する。全行一致を確認。
WITH checks(n,item,expected,actual) AS (VALUES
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
)
SELECT current_database() AS "DB", current_user AS "ユーザー", inet_server_addr() AS "サーバー",
       item AS "確認項目", expected AS "ダンプ", actual AS "現在",
       CASE WHEN expected=actual THEN '一致' ELSE '差異あり' END AS "状態",
       to_regnamespace('kt3101_bak_20261015') IS NOT NULL AS "退避先作成済"
FROM checks ORDER BY n;
