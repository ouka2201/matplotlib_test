-- 全件取得の実績。管理行の完了だけではEPデータの有無は判定できない。
SELECT (SELECT count(*) FROM db_corp.t_arve_customer_info) AS arve全件,
       (SELECT count(*) FROM db_corp.t_ep_contracted_power) AS 契約全件,
       count(*) AS 管理全件, count(*) FILTER (WHERE create_status='3') AS 取込完了,
       count(*) FILTER (WHERE create_status='5') AS 取込失敗, count(linked_date) AS 連携済地点
FROM db_corp.t_30min_import_mng WHERE target_year_month='202608';
