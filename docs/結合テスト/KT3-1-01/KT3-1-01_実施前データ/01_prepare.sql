-- KT3-1-01 / PostgreSQL / A5:SQL Mk-2。復元できる専用KT DBでのみ実行。
-- このSQLは既存行を変更しない。後続の取込バッチは現行ARVEを全件退避し、全件入れ替える。
WITH points(p) AS (
    VALUES ('0310112000199999900001'), ('0310112000199999900002')
), guard AS (
    SELECT CASE
        WHEN EXISTS (SELECT 1 FROM db_corp.t_historical_arve_customer_info WHERE acquisition_year_month >= '202609')
            THEN '202609以降の履歴あり。現行ARVEがあるとTDVのARVE取得がスキップされます'
        WHEN EXISTS (SELECT 1 FROM db_corp.t_arve_customer_info
                     WHERE cmn_supplypointspecificnum__c='0310112000199999900001')
            THEN '00001が現行ARVEに存在し、新規顧客になりません'
        WHEN EXISTS (SELECT 1 FROM db_corp.t_ep_contracted_power)
            THEN 'EP契約電力にデータあり'
        WHEN EXISTS (SELECT 1 FROM db_corp.t_30min_import_mng WHERE target_year_month = '202608')
            THEN '202608の取込管理あり'
        WHEN NOT EXISTS (SELECT 1 FROM db_corp.m_user_organization_info WHERE org_id = 'TEP')
            THEN '組織TEP未登録'
        WHEN NOT EXISTS (SELECT 1 FROM information_schema.columns
                         WHERE table_schema='db_corp' AND table_name='t_arve_customer_info'
                           AND column_name='cmn_kigyoid_fk__c')
            THEN '連携に必要なcmn_kigyoid_fk__c列を確認できません'
        WHEN EXISTS (SELECT 1 FROM db_corp.m_corporate_basic
                     WHERE corporate_number='KT31000000001' OR created_by='KT3-1-01')
            THEN 'テスト法人が登録済み'
        WHEN EXISTS (SELECT 1 FROM db_corp.m_building
                     WHERE created_by='KT3-1-01' OR building_id='KT3100000000101'
                        OR (supply_point_number IN (SELECT p FROM points) AND NOT delete_flg))
            THEN 'テスト拠点または対象地点の有効拠点あり'
        WHEN EXISTS (SELECT 1 FROM db_corp.t_ep_electricity_data_30min
                     WHERE t01_kyo_ctn_tok_no IN (SELECT p FROM points)
                       AND t01_get_ymd BETWEEN '20250901' AND '20260831')
            THEN '対象期間のEP30分値あり'
        WHEN EXISTS (SELECT 1 FROM db_corp.t_electricity_data_30min
                     WHERE supply_point_number IN (SELECT p FROM points)
                       AND acquisition_date BETWEEN '20260801' AND '20260831')
            THEN '対象月の連携データあり'
    END AS reason,
    EXISTS (SELECT 1 FROM db_corp.t_arve_customer_info
            WHERE cmn_supplypointspecificnum__c='0310112000199999900002') AS reuse_arve
), corp AS (
    INSERT INTO db_corp.m_corporate_basic
        (corporate_number, company_name, delete_flg, created_by, created_at)
    SELECT 'KT31000000001', 'ＫＴ法人1', FALSE, 'KT3-1-01', TIMESTAMP '2026-09-15 12:00:00'
    FROM guard WHERE reason IS NULL
    RETURNING corporate_number
), building AS (
    INSERT INTO db_corp.m_building
        (corporate_number, agreement_category, org_id, building_id, location_identifier_name,
         ep_customer_number, supply_point_number, delete_flg, created_by, created_at)
    SELECT corporate_number, '02', 'TEP', 'KT3100000000101', 'ＫＴ拠点1',
           '9999990000100', '0310112000199999900001', FALSE, 'KT3-1-01', TIMESTAMP '2026-09-15 12:00:00'
    FROM corp
    RETURNING supply_point_number
), arve AS (
    INSERT INTO db_corp.t_arve_customer_info
        (cmn_supplypointspecificnum__c, cmn_businesstype__c, cmn_oldcustomernum__c,
         cmn_demandlocationaddress__c, cmn_linkedsourcecontractitem__c, cmn_contractenddate2__c,
         cmn_contractstatus__c, cmn_demandlocationfullname_ref__c, cmn_salescontactaccount__c,
         cmn_user_performanceaccountabilityrep__c, recordtypeid, status__c,
         org_id, user_org_name, created_by, created_at)
    SELECT '0310112000199999900002', '2：高圧', '0019999990000200',
           '東京都テスト区', NULL, '2028-03-31', '契約中', 'ＫＴ通常２', 'ミドル',
           'パーソルマーケティング-営業マン01', NULL, NULL,
           'REPPER', 'パーソルマーケティング', 'KT3-1-01', TIMESTAMP '2026-09-15 12:00:00'
    FROM building CROSS JOIN guard WHERE NOT reuse_arve
    RETURNING cmn_supplypointspecificnum__c
)
SELECT current_database() AS "接続DB",
       CASE WHEN reason IS NOT NULL THEN '投入中止'
            WHEN EXISTS (SELECT 1 FROM building) AND reuse_arve THEN '投入成功（00002再利用）'
            WHEN EXISTS (SELECT 1 FROM arve) THEN '投入成功' ELSE '要確認' END AS "結果",
       reason AS "中止理由", (SELECT count(*) FROM corp) AS "法人",
       (SELECT count(*) FROM building) AS "拠点", (SELECT count(*) FROM arve) AS "現行ARVE追加"
FROM guard;
