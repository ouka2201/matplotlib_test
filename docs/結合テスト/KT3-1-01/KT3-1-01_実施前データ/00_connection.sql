-- 投入前に専用KT DBへの接続を確認する。
SELECT current_database() AS "接続DB", current_user AS "接続ユーザー",
       inet_server_addr() AS "サーバー", inet_server_port() AS "ポート",
       (SELECT count(*) FROM db_corp.t_arve_customer_info) AS "現行ARVE",
       (SELECT count(*) FROM db_corp.t_arve_customer_info
        WHERE cmn_supplypointspecificnum__c='0310112000199999900001') AS "現行00001（要0件）",
       (SELECT count(*) FROM db_corp.t_arve_customer_info
        WHERE cmn_supplypointspecificnum__c='0310112000199999900002') AS "現行00002（再利用可）",
       (SELECT count(*) FROM db_corp.m_building
        WHERE supply_point_number='0310112000199999900001' AND NOT delete_flg
          AND created_by='KT3-1-01') AS "投入済テスト拠点",
       (SELECT max(acquisition_year_month) FROM db_corp.t_historical_arve_customer_info) AS "最新履歴月",
       (SELECT count(*) FROM db_corp.t_ep_contracted_power) AS "EP契約",
       (SELECT count(*) FROM db_corp.t_30min_import_mng WHERE target_year_month='202608') AS "8月取込管理";
