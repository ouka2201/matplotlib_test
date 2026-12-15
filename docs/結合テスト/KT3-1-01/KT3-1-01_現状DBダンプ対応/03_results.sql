-- 両バッチ終了後。ダンプと同一のTDV応答を仮定。差異は取得実績・ログで確認。
WITH results(n,item,baseline,actual) AS (VALUES
    (1,'ARVEお客さま情報 更新後',49997,(SELECT count(*) FROM db_corp.t_arve_customer_info)),
    (2,'EP契約情報 追加',49991,(SELECT count(*) FROM db_corp.t_ep_contracted_power)),
    (3,'EP30分値 追加',1550420,(SELECT count(*) FROM db_corp.t_ep_electricity_data_30min)),
    (4,'8月連携（正常系2地点）',62,(SELECT count(*) FROM db_corp.t_electricity_data_30min
      WHERE supply_point_number IN ('0310112000199999900001','0310112000199999900002') AND acquisition_date BETWEEN '20260801' AND '20260831' AND NOT delete_flg)),
    (5,'9月ARVE退避',49995,(SELECT count(*) FROM db_corp.t_historical_arve_customer_info WHERE acquisition_year_month='202609')),
    (6,'8月取込完了',49997,(SELECT count(*) FROM db_corp.t_30min_import_mng WHERE target_year_month='202608' AND create_status='3')),
    (7,'8月取込失敗',0,(SELECT count(*) FROM db_corp.t_30min_import_mng WHERE target_year_month='202608' AND create_status='5')),
    (8,'8月連携済み地点',2,(SELECT count(*) FROM db_corp.t_30min_import_mng WHERE target_year_month='202608' AND linked_date IS NOT NULL)),
    (9,'8月EP日数',1549752,(SELECT count(*) FROM db_corp.t_ep_electricity_data_30min WHERE t01_get_ymd BETWEEN '20260801' AND '20260831')),
    (10,'通常顧客',49995,(SELECT count(*) FROM db_corp.t_arve_customer_info a JOIN db_corp.t_historical_arve_customer_info h
        USING(cmn_supplypointspecificnum__c) WHERE h.acquisition_year_month='202609')),
    (11,'新規顧客',2,(SELECT count(*) FROM db_corp.t_arve_customer_info a WHERE NOT EXISTS
        (SELECT 1 FROM db_corp.t_historical_arve_customer_info h WHERE h.acquisition_year_month='202609'
         AND h.cmn_supplypointspecificnum__c=a.cmn_supplypointspecificnum__c)))
)
SELECT item AS "項目", baseline AS "想定", actual AS "実績", actual-baseline AS "差分",
       CASE WHEN baseline=actual THEN 'OK' ELSE '要確認' END AS "判定"
FROM results ORDER BY n;
