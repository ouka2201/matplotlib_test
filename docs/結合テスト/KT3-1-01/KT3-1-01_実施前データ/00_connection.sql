-- 投入前に専用KT DBへの接続を確認する。
SELECT current_database() AS "接続DB", current_user AS "接続ユーザー",
       inet_server_addr() AS "サーバー", inet_server_port() AS "ポート",
       (SELECT count(*) FROM db_corp.t_arve_customer_info) AS "現行ARVE",
       (SELECT max(acquisition_year_month) FROM db_corp.t_historical_arve_customer_info) AS "最新履歴月",
       (SELECT count(*) FROM db_corp.t_ep_contracted_power) AS "EP契約",
       (SELECT count(*) FROM db_corp.t_30min_import_mng WHERE target_year_month='202608') AS "8月取込管理";
