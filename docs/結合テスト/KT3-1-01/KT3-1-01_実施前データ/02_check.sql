-- 取得できなかった地点も表示する。期待値は正常系2地点の分だけ。
WITH points(p, kind, first_day, expected, link_expected) AS (
  VALUES ('0310112000199999900001','新規','20250901',365,31),
         ('0310112000199999900002','通常','20260801',31,0)
)
SELECT p AS 地点, kind AS 区分,
       h.acquisition_year_month AS 退避月,
       a.cmn_supplypointspecificnum__c IS NOT NULL AS arve取得,
       a.org_id AS 担当組織, a.recordtypeid AS サービス種別,
       q.qsqb_dcis2_hvpw_ctrt AS 契約電力,
       m.create_status AS 取込状態, m.error_message AS 取込エラー,
       expected AS ep期待,
       (SELECT count(*) FROM db_corp.t_ep_electricity_data_30min e
        WHERE e.t01_kyo_ctn_tok_no=p AND e.t01_get_ymd BETWEEN first_day AND '20260831') AS ep実績,
       (SELECT count(*) FROM db_corp.t_ep_electricity_data_30min e
        WHERE e.t01_kyo_ctn_tok_no=p AND e.t01_get_ymd BETWEEN '20260801' AND '20260831') AS ep8月,
       link_expected AS 連携期待,
       (SELECT count(*) FROM db_corp.t_electricity_data_30min d
        WHERE d.supply_point_number=p AND d.acquisition_date BETWEEN '20260801' AND '20260831'
          AND NOT d.delete_flg) AS 連携実績,
       m.linked_date AS 連携日時, m.linked_error_message AS 連携エラー
FROM points
LEFT JOIN db_corp.t_historical_arve_customer_info h ON h.cmn_supplypointspecificnum__c=p AND h.acquisition_year_month='202609'
LEFT JOIN db_corp.t_arve_customer_info a ON a.cmn_supplypointspecificnum__c=p
LEFT JOIN db_corp.t_ep_contracted_power q ON q.qsqb_dcis2_spl_pt_spc_no=p
LEFT JOIN db_corp.t_30min_import_mng m ON m.supply_point_number=p AND m.target_year_month='202608'
ORDER BY p;

-- 全件取得の実績。管理行の完了だけではEPデータの有無は判定できない。
SELECT (SELECT count(*) FROM db_corp.t_arve_customer_info) AS arve全件,
       (SELECT count(*) FROM db_corp.t_ep_contracted_power) AS 契約全件,
       count(*) AS 管理全件, count(*) FILTER (WHERE create_status='3') AS 取込完了,
       count(*) FILTER (WHERE create_status='5') AS 取込失敗, count(linked_date) AS 連携済地点
FROM db_corp.t_30min_import_mng WHERE target_year_month='202608';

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
