-- KT1-4-01 No.5 --link-only 専用。2026/12/22ダンプ相当の隔離検証DBでのみ使用。
-- バッチを停止し、バックアップ後、準備PGより先に全体を実行する。
-- 対象月は202610固定。既存行の上書き、削除、DDL変更はしない。
BEGIN;
SET LOCAL lock_timeout = '5s';
LOCK TABLE db_corp.t_arve_customer_info IN SHARE MODE;
LOCK TABLE db_corp.t_30min_import_mng, db_corp.t_power_report_mng_info
    IN SHARE ROW EXCLUSIVE MODE;

DO $$
DECLARE
    tag CONSTANT text := 'kt1401_5_mask_202610';
    n integer;
BEGIN
    -- 主キー制約がない場合も重複・空欄・通常モードのケース5混入を許さない。
    IF (SELECT count(*) FROM db_corp.t_arve_customer_info) <> 802
       OR (SELECT count(DISTINCT cmn_supplypointspecificnum__c)
           FROM db_corp.t_arve_customer_info
           WHERE btrim(cmn_supplypointspecificnum__c) <> ''
             AND cmn_supplypointspecificnum__c NOT IN
                 ('9999040000000000401150','9999040000000000401151',
                  '9999040000000000401170','9999040000000000401171')) <> 802
       OR EXISTS (SELECT 1 FROM db_corp.t_30min_import_mng
                  WHERE target_year_month = '202610' OR created_by = tag)
       OR EXISTS (SELECT 1 FROM db_corp.t_power_report_mng_info
                  WHERE created_by = tag OR zip_flg IS FALSE)
       OR (SELECT count(*) FROM db_corp.t_power_report_mng_info
           WHERE target_year_month = '202610') <> 1
       OR NOT EXISTS (SELECT 1 FROM db_corp.t_power_report_mng_info r
                      JOIN db_corp.t_arve_customer_info a
                        ON a.cmn_supplypointspecificnum__c = r.supply_point_number
                      WHERE r.target_year_month = '202610' AND r.create_status = '3' AND r.zip_flg IS TRUE)
    THEN
        RAISE EXCEPTION 'ダンプと条件が異なるか補正済みです。再実行せず対象月・既存行を確認してください';
    END IF;

    -- A前半の対象外（状態3）かつA後半の対象外（紐付け済み）にする。
    INSERT INTO db_corp.t_30min_import_mng
        (supply_point_number, target_year_month, create_status, linked_date,
         error_message, linked_error_message, created_by, created_at)
    SELECT cmn_supplypointspecificnum__c, '202610', '3', CURRENT_TIMESTAMP,
           '', '', tag, CURRENT_TIMESTAMP
    FROM db_corp.t_arve_customer_info;
    GET DIAGNOSTICS n = ROW_COUNT;
    IF n <> 802 THEN RAISE EXCEPTION '取込管理の追加件数が想定外です (%)', n; END IF;

    -- Bの自動登録とCのZIP作成を抑止する。既存の作成済み1件には触れない。
    INSERT INTO db_corp.t_power_report_mng_info
        (supply_point_number, target_year_month, company_id, syousapo_flg,
         file_name, file_path, create_status, error_message, zip_flg, created_by, created_at)
    SELECT a.cmn_supplypointspecificnum__c, '202610', coalesce(a.cmn_kigyoid_fk__c, ''),
           coalesce(a.recordtypeid = '省エネサポートサービス', false),
           '', '', '4', '', true, tag, CURRENT_TIMESTAMP
    FROM db_corp.t_arve_customer_info a
    WHERE NOT EXISTS (
        SELECT 1 FROM db_corp.t_power_report_mng_info r
        WHERE r.supply_point_number = a.cmn_supplypointspecificnum__c AND r.target_year_month = '202610'
    );
    GET DIAGNOSTICS n = ROW_COUNT;
    IF n <> 801 THEN RAISE EXCEPTION '帳票管理の追加件数が想定外です (%)', n; END IF;
END $$;
COMMIT;
-- この時点では起動不可。続けてケース5の準備PGを実行し、前半の全体PASSを確認する。
