-- 正常系と、ダンプで契約またはEPがなかった地点。取得できなくても行を残す。
WITH points(p,q_expected,days_expected,linked_expected) AS (VALUES
    ('0310112000199999900001',0,365,31),('0310112000199999900002',0,365,31),
    ('0310112000199999900101',0,0,0),('0310112000199999900102',1,0,0),
    ('0310112000199999900202',0,0,0),('0310112000199999900208',0,0,0),
    ('0310112000199999900210',0,0,0)
)
SELECT p AS "地点", a.cmn_supplypointspecificnum__c IS NOT NULL AS "ARVEあり",
       CASE WHEN h.acquisition_year_month IS NULL THEN '新規' ELSE '通常' END AS "区分",
       q_expected AS "契約想定", CASE WHEN q.qsqb_dcis2_spl_pt_spc_no IS NULL THEN 0 ELSE 1 END AS "契約実績",
       days_expected AS "EP想定", (SELECT count(*) FROM db_corp.t_ep_electricity_data_30min WHERE t01_kyo_ctn_tok_no=p) AS "EP実績",
       linked_expected AS "連携想定", (SELECT count(*) FROM db_corp.t_electricity_data_30min
         WHERE supply_point_number=p AND acquisition_date BETWEEN '20260801' AND '20260831' AND NOT delete_flg) AS "連携実績",
       m.create_status, m.linked_date, m.error_message, m.linked_error_message
FROM points
LEFT JOIN db_corp.t_arve_customer_info a ON a.cmn_supplypointspecificnum__c=p
LEFT JOIN db_corp.t_historical_arve_customer_info h ON h.cmn_supplypointspecificnum__c=p AND h.acquisition_year_month='202609'
LEFT JOIN db_corp.t_ep_contracted_power q ON q.qsqb_dcis2_spl_pt_spc_no=p
LEFT JOIN db_corp.t_30min_import_mng m ON m.supply_point_number=p AND m.target_year_month='202608'
ORDER BY p;
