-- 正常系以外も返った場合の内訳。EP件数は期間内の既存行も含む。
SELECT a.cmn_supplypointspecificnum__c AS 追加地点, m.create_status, m.error_message,
       q.qsqb_dcis2_hvpw_ctrt, m.linked_date, m.linked_error_message,
       (SELECT count(*) FROM db_corp.t_ep_electricity_data_30min e
        WHERE e.t01_kyo_ctn_tok_no=a.cmn_supplypointspecificnum__c
          AND e.t01_get_ymd BETWEEN '20250901' AND '20260831') AS ep期間内件数
FROM db_corp.t_arve_customer_info a
LEFT JOIN db_corp.t_30min_import_mng m ON m.supply_point_number=a.cmn_supplypointspecificnum__c AND m.target_year_month='202608'
LEFT JOIN db_corp.t_ep_contracted_power q ON q.qsqb_dcis2_spl_pt_spc_no=a.cmn_supplypointspecificnum__c
WHERE a.cmn_supplypointspecificnum__c NOT IN ('0310112000199999900001','0310112000199999900002')
ORDER BY 1;
