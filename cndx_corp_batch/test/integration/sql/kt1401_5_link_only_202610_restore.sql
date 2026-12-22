-- KT1-4-01 No.5 専用。試験終了後、バッチを停止して実行する。
-- 補正SQLで追加した2表の行だけを取り除く。準備PGの行と実行結果は対象外。
BEGIN;
SET LOCAL lock_timeout = '5s';
LOCK TABLE db_corp.t_30min_import_mng, db_corp.t_power_report_mng_info
    IN SHARE ROW EXCLUSIVE MODE;
DO $$
DECLARE
    tag CONSTANT text := 'kt1401_5_mask_202610';
    n integer;
BEGIN
    DELETE FROM db_corp.t_power_report_mng_info
    WHERE target_year_month = '202610' AND created_by = tag
      AND create_status = '4' AND zip_flg IS TRUE AND file_name = '' AND file_path = ''
      AND updated_at IS NULL AND updated_by IS NULL;
    GET DIAGNOSTICS n = ROW_COUNT;
    IF n <> 801 THEN RAISE EXCEPTION '帳票管理の補正行が想定外です (%)。復元を中止します', n; END IF;
    DELETE FROM db_corp.t_30min_import_mng
    WHERE target_year_month = '202610' AND created_by = tag
      AND create_status = '3' AND linked_date IS NOT NULL
      AND updated_at IS NULL AND updated_by IS NULL;
    GET DIAGNOSTICS n = ROW_COUNT;
    IF n <> 802 THEN RAISE EXCEPTION '取込管理の補正行が想定外です (%)。復元を中止します', n; END IF;
END $$;
COMMIT;
