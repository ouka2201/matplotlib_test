-- ダンプ取得時と今回の地点別件数を比較。差がなく、エラーもなければ0行。
WITH prev AS (
    SELECT t01_kyo_ctn_tok_no AS p, count(*) AS days
    FROM kt3101_bak_20261015.t_ep_electricity_data_30min GROUP BY 1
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
       coalesce(prev.days,0) AS "前回EP", coalesce(curr.days,0) AS "今回EP",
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
