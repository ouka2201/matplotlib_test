-- EP想定は12月15日のCSVで確認した地点別件数。EP退避表は使用しない。
WITH prev AS (
    SELECT cmn_supplypointspecificnum__c AS p,
           CASE WHEN cmn_supplypointspecificnum__c IN ('0310112000199999900001','0310112000199999900002')
                THEN 365 ELSE 31 END AS days
    FROM kt3101_bak_20261015.t_arve_customer_info
    WHERE cmn_supplypointspecificnum__c NOT IN (
        '0310112000199999900101','0310112000199999900102','0310112000199999900202',
        '0310112000199999900208','0310112000199999900210')
), curr AS (
    SELECT t01_kyo_ctn_tok_no AS p, count(*) AS days
    FROM db_corp.t_ep_electricity_data_30min GROUP BY 1
), points AS (
    SELECT cmn_supplypointspecificnum__c AS p FROM kt3101_bak_20261015.t_arve_customer_info
    UNION SELECT cmn_supplypointspecificnum__c FROM db_corp.t_arve_customer_info
    UNION SELECT p FROM prev UNION SELECT p FROM curr
    UNION SELECT qsqb_dcis2_spl_pt_spc_no FROM kt3101_bak_20261015.t_ep_contracted_power
    UNION SELECT qsqb_dcis2_spl_pt_spc_no FROM db_corp.t_ep_contracted_power
)
SELECT x.p AS "地点", a.cmn_supplypointspecificnum__c IS NOT NULL AS "前回ARVE",
       b.cmn_supplypointspecificnum__c IS NOT NULL AS "今回ARVE",
       q.qsqb_dcis2_spl_pt_spc_no IS NOT NULL AS "前回契約", r.qsqb_dcis2_spl_pt_spc_no IS NOT NULL AS "今回契約",
       coalesce(prev.days,0) AS "EP想定", coalesce(curr.days,0) AS "今回EP",
       m.create_status, m.error_message, m.linked_error_message
FROM points x
LEFT JOIN prev ON prev.p=x.p
LEFT JOIN curr ON curr.p=x.p
LEFT JOIN kt3101_bak_20261015.t_arve_customer_info a ON a.cmn_supplypointspecificnum__c=x.p
LEFT JOIN db_corp.t_arve_customer_info b ON b.cmn_supplypointspecificnum__c=x.p
LEFT JOIN kt3101_bak_20261015.t_ep_contracted_power q ON q.qsqb_dcis2_spl_pt_spc_no=x.p
LEFT JOIN db_corp.t_ep_contracted_power r ON r.qsqb_dcis2_spl_pt_spc_no=x.p
LEFT JOIN db_corp.t_30min_import_mng m ON m.supply_point_number=x.p AND m.target_year_month='202608'
WHERE a.cmn_supplypointspecificnum__c IS DISTINCT FROM b.cmn_supplypointspecificnum__c
   OR q.qsqb_dcis2_spl_pt_spc_no IS DISTINCT FROM r.qsqb_dcis2_spl_pt_spc_no
   OR prev.days IS DISTINCT FROM curr.days OR m.create_status IS DISTINCT FROM '3'
   OR coalesce(m.error_message,'')<>'' OR coalesce(m.linked_error_message,'')<>''
ORDER BY x.p;
