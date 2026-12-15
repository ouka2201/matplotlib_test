-- 準備後、バッチ起動前。
WITH checks(item,expected,actual) AS (VALUES
    ('t_arve_customer_info', 49995, (SELECT count(*) FROM db_corp.t_arve_customer_info)),
    ('t_historical_arve_customer_info', 49995, (SELECT count(*) FROM db_corp.t_historical_arve_customer_info)),
    ('t_30min_import_mng', 0, (SELECT count(*) FROM db_corp.t_30min_import_mng)),
    ('t_ep_contracted_power', 0, (SELECT count(*) FROM db_corp.t_ep_contracted_power)),
    ('t_ep_electricity_data_30min', 0, (SELECT count(*) FROM db_corp.t_ep_electricity_data_30min)),
    ('t_electricity_data_30min', 40424, (SELECT count(*) FROM db_corp.t_electricity_data_30min)),
    ('現行の正常系2地点', 0, (SELECT count(*) FROM db_corp.t_arve_customer_info WHERE cmn_supplypointspecificnum__c IN ('0310112000199999900001','0310112000199999900002'))),
    ('8月履歴', 49995, (SELECT count(*) FROM db_corp.t_historical_arve_customer_info WHERE acquisition_year_month='202608')),
    ('正常系8月連携済み', 0, (SELECT count(*) FROM db_corp.t_electricity_data_30min WHERE supply_point_number IN ('0310112000199999900001','0310112000199999900002')
      AND acquisition_date BETWEEN '20260801' AND '20260831'))
)
SELECT item AS "項目",expected AS "準備後想定",actual AS "実績",
       CASE WHEN actual=expected THEN 'OK' ELSE '要確認' END AS "判定" FROM checks;
