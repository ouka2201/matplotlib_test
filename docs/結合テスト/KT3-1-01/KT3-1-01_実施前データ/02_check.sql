-- KT3-1-01 / 2026-10-15 両バッチ終了後。正常系2地点の登録結果を照合。
WITH points(p, first_day) AS (
    VALUES ('0310112000199999900001','20250901'), ('0310112000199999900002','20260801')
), results(seq, item, expected, actual) AS (
    SELECT 1, 'ARVEお客さま情報 更新', 2, count(*)
    FROM db_corp.t_arve_customer_info a JOIN points ON a.cmn_supplypointspecificnum__c=p
    UNION ALL
    SELECT 2, 'EP契約情報 追加', 2, count(*)
    FROM db_corp.t_ep_contracted_power q JOIN points ON q.qsqb_dcis2_spl_pt_spc_no=p
    UNION ALL
    SELECT 3, 'EP30分値 追加', 396, count(*)
    FROM db_corp.t_ep_electricity_data_30min e JOIN points ON e.t01_kyo_ctn_tok_no=p
    WHERE e.t01_get_ymd BETWEEN first_day AND '20260831'
    UNION ALL
    SELECT 4, '顧客情報と30分値の連携（00001）', 31, count(*)
    FROM db_corp.t_electricity_data_30min
    WHERE supply_point_number='0310112000199999900001' AND acquisition_date BETWEEN '20260801' AND '20260831'
      AND NOT delete_flg
    UNION ALL
    SELECT 5, '連携対象外（00002）', 0, count(*)
    FROM db_corp.t_electricity_data_30min
    WHERE supply_point_number='0310112000199999900002' AND acquisition_date BETWEEN '20260801' AND '20260831'
      AND NOT delete_flg
    UNION ALL
    SELECT 6, '取込完了地点', 2, count(*)
    FROM db_corp.t_30min_import_mng m JOIN points ON m.supply_point_number=p
    WHERE m.target_year_month='202608' AND m.create_status='3'
    UNION ALL
    SELECT 7, '連携日時の設定状況が想定どおりの地点', 2, count(*)
    FROM db_corp.t_30min_import_mng m JOIN points ON m.supply_point_number=p
    WHERE m.target_year_month='202608' AND (m.linked_date IS NOT NULL)=(p='0310112000199999900001')
      AND coalesce(m.linked_error_message,'')=''
    UNION ALL
    SELECT 8, 'ARVE退避（00002）', 1, count(*)
    FROM db_corp.t_historical_arve_customer_info
    WHERE cmn_supplypointspecificnum__c='0310112000199999900002' AND acquisition_year_month='202609'
)
SELECT item AS "確認項目", expected AS "想定件数", actual AS "実績件数",
       CASE WHEN actual=expected THEN 'OK' ELSE '要確認' END AS "判定"
FROM results ORDER BY seq;
