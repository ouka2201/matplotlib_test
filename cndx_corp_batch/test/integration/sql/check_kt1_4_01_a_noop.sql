-- KT1-4-01 / 2・3・4、および1・5の--link-only：A前半が全処理空振りになるか確認する。
-- KT1-4-02 / 1・2・9の前半確認にも使用できる。その場合case_numberは空文字にする。
-- PostgreSQL用。バッチと同じ接続先で、BEGINからCOMMITまでまとめて実行する。
-- 業務テーブルは参照のみ。設定はこのトランザクション内だけで有効。
-- 起動前と3バッチ終了後に実行し、結果を保存して比較する。
BEGIN TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY;

-- ここを実際の起動日・バッチ環境変数に合わせる（日時ではなく日付）。
SET LOCAL kt_check.batch_date = '2026-12-16';
SET LOCAL kt_check.cut_off_day = '15';                 -- CUT_OFF_DAY
SET LOCAL kt_check.report_month_offset_before = '3';  -- REPORT_MONTH_OFFSET_BEFORE
SET LOCAL kt_check.report_month_offset_after = '2';   -- REPORT_MONTH_OFFSET_AFTER
SET LOCAL kt_check.arve_cust_month_offset_before = '2'; -- ARVE_CUST_MONTH_OFFSET_BEFORE
SET LOCAL kt_check.arve_cust_month_offset_after = '1';  -- ARVE_CUST_MONTH_OFFSET_AFTER
SET LOCAL kt_check.case_number = '2'; -- 明細表示用：2 / 3 / 4。1・5の--link-onlyでは空文字にして全明細を表示。

-- 1. 総合判定。ケース番号による絞り込みは行わず、実バッチと同じ全体を確認する。
-- arve_noop / contract_noop / regular_noop / new_noop がすべてtrueならPASS。
-- 時間外終了には頼らない。バックアップ・契約電力TRUNCATEはAPI時間判定だけでは防げない。
WITH input AS (
    SELECT current_setting('kt_check.batch_date')::date AS batch_date,
           current_setting('kt_check.cut_off_day')::integer AS cut_off_day,
           current_setting('kt_check.report_month_offset_before')::integer AS report_before,
           current_setting('kt_check.report_month_offset_after')::integer AS report_after,
           current_setting('kt_check.arve_cust_month_offset_before')::integer AS arve_before,
           current_setting('kt_check.arve_cust_month_offset_after')::integer AS arve_after
), params AS (
    SELECT batch_date,
           to_char(batch_date - make_interval(months =>
               CASE WHEN extract(day FROM batch_date) < cut_off_day
                    THEN report_before ELSE report_after END), 'YYYYMM') AS target_year_month,
           to_char(batch_date - make_interval(months =>
               CASE WHEN extract(day FROM batch_date) < cut_off_day
                    THEN arve_before ELSE arve_after END), 'YYYYMM') AS historical_year_month,
           -- 月初へ丸めない。実装は日を保持し、月末だけ翌月末へ補正する。
           (batch_date + CASE WHEN extract(day FROM batch_date) < cut_off_day
                              THEN interval '1 month' ELSE interval '0 month' END)::date AS ep_delete_before
    FROM input
), facts AS (
    SELECT (SELECT max(created_at) FROM db_corp.t_arve_customer_info) AS arve_latest_created_at,
           (SELECT max(acquisition_year_month) FROM db_corp.t_historical_arve_customer_info) AS historical_latest_ym,
           (SELECT max(created_at) FROM db_corp.t_ep_contracted_power) AS contract_latest_created_at
), regular_targets AS (
    -- get_regular_customers.sqlと同じ結合・除外条件。
    SELECT a.cmn_supplypointspecificnum__c
    FROM db_corp.t_arve_customer_info a
    CROSS JOIN params p
    INNER JOIN db_corp.t_historical_arve_customer_info h
        ON h.cmn_supplypointspecificnum__c = a.cmn_supplypointspecificnum__c
       AND h.acquisition_year_month = p.historical_year_month
    LEFT JOIN db_corp.t_30min_import_mng m
        ON m.supply_point_number = a.cmn_supplypointspecificnum__c
       AND m.target_year_month = p.target_year_month AND m.create_status = '3'
    WHERE m.supply_point_number IS NULL
), new_targets AS (
    -- get_new_customers.sqlと同じ結合・除外条件。
    SELECT a.cmn_supplypointspecificnum__c
    FROM db_corp.t_arve_customer_info a
    CROSS JOIN params p
    LEFT JOIN db_corp.t_historical_arve_customer_info h
        ON h.cmn_supplypointspecificnum__c = a.cmn_supplypointspecificnum__c
       AND h.acquisition_year_month = p.historical_year_month
    LEFT JOIN db_corp.t_30min_import_mng m
        ON m.supply_point_number = a.cmn_supplypointspecificnum__c
       AND m.target_year_month = p.target_year_month AND m.create_status = '3'
    WHERE m.supply_point_number IS NULL AND h.cmn_supplypointspecificnum__c IS NULL
), checks AS (
    SELECT p.*, f.*,
           -- ARVEが空、履歴なし、履歴MAX=対象年月の場合は空振りにならない。
           coalesce(f.arve_latest_created_at IS NOT NULL
                    AND f.historical_latest_ym > p.target_year_month, false) AS arve_noop,
           (f.contract_latest_created_at IS NULL
            OR date(f.contract_latest_created_at) >= p.ep_delete_before) AS contract_noop,
           (SELECT count(*) FROM regular_targets) AS regular_target_count,
           (SELECT count(*) FROM new_targets) AS new_target_count
    FROM params p CROSS JOIN facts f
)
SELECT current_database() AS database_name, current_user AS execution_role,
       CASE WHEN arve_noop AND contract_noop AND regular_target_count = 0 AND new_target_count = 0
            THEN 'PASS' ELSE 'FAIL' END AS a_noop_result,
       batch_date, target_year_month, historical_year_month, ep_delete_before,
       arve_latest_created_at, historical_latest_ym, contract_latest_created_at,
       arve_noop, contract_noop,
       regular_target_count = 0 AS regular_noop, new_target_count = 0 AS new_noop,
       regular_target_count, new_target_count
FROM checks;

-- 2. Aが更新する5テーブルの全体件数・監査日時。ケース番号では絞らない。
-- 件数・MAX日時の一致だけでは全行不変の証明にならない。厳密な比較はDBダンプを使う。
SELECT 't_historical_arve_customer_info' AS table_name, count(*) AS row_count,
       min(created_at) AS min_created_at, max(created_at) AS max_created_at,
       max(updated_at) AS max_updated_at FROM db_corp.t_historical_arve_customer_info
UNION ALL
SELECT 't_arve_customer_info', count(*), min(created_at), max(created_at), max(updated_at)
FROM db_corp.t_arve_customer_info
UNION ALL
SELECT 't_ep_contracted_power', count(*), min(created_at), max(created_at), max(updated_at)
FROM db_corp.t_ep_contracted_power
UNION ALL
SELECT 't_30min_import_mng', count(*), min(created_at), max(created_at), max(updated_at)
FROM db_corp.t_30min_import_mng
UNION ALL
SELECT 't_ep_electricity_data_30min', count(*), min(created_at), max(created_at), max(updated_at)
FROM db_corp.t_ep_electricity_data_30min
ORDER BY table_name;

-- 3. 全ARVE地点のEP取込判定。is_ep_target=trueの行があれば取込対象が残っている。
-- 履歴の有無は通常/新規の分類に使うだけ。両方を0件にするには対象年月の状態3が必要。
WITH input AS (
    SELECT current_setting('kt_check.batch_date')::date AS batch_date,
           current_setting('kt_check.cut_off_day')::integer AS cut_off_day
), params AS (
    SELECT to_char(batch_date - make_interval(months => CASE
               WHEN extract(day FROM batch_date) < cut_off_day
               THEN current_setting('kt_check.report_month_offset_before')::integer
               ELSE current_setting('kt_check.report_month_offset_after')::integer END), 'YYYYMM') AS target_ym,
           to_char(batch_date - make_interval(months => CASE
               WHEN extract(day FROM batch_date) < cut_off_day
               THEN current_setting('kt_check.arve_cust_month_offset_before')::integer
               ELSE current_setting('kt_check.arve_cust_month_offset_after')::integer END), 'YYYYMM') AS historical_ym
    FROM input
)
SELECT a.cmn_supplypointspecificnum__c AS supply_point_number, a.created_by,
       p.target_ym, p.historical_ym, m.create_status,
       CASE WHEN h.cmn_supplypointspecificnum__c IS NOT NULL THEN '通常' ELSE '新規' END AS customer_type,
       (m.create_status IS DISTINCT FROM '3') AS is_ep_target
FROM db_corp.t_arve_customer_info a
CROSS JOIN params p
LEFT JOIN db_corp.t_historical_arve_customer_info h
    ON h.cmn_supplypointspecificnum__c = a.cmn_supplypointspecificnum__c
   AND h.acquisition_year_month = p.historical_ym
LEFT JOIN db_corp.t_30min_import_mng m
    ON m.supply_point_number = a.cmn_supplypointspecificnum__c
   AND m.target_year_month = p.target_ym
ORDER BY a.cmn_supplypointspecificnum__c;

-- 4～8. 各テーブルの全列明細。case_numberは表示だけに使用し、総合判定には使用しない。
-- 明細には他年月の行も含める。古い起動日で準備したデータの混在を見落とさないため。
-- ケース4の契約電力・EP30分値は準備PGでは0件（既存データがあれば全体判定には影響する）。
SELECT h.* FROM db_corp.t_historical_arve_customer_info h
WHERE current_setting('kt_check.case_number') = ''
   OR h.created_by = 'it_KT1-4-01_' || current_setting('kt_check.case_number')
ORDER BY h.acquisition_year_month, h.cmn_supplypointspecificnum__c;

SELECT a.* FROM db_corp.t_arve_customer_info a
WHERE current_setting('kt_check.case_number') = ''
   OR a.created_by = 'it_KT1-4-01_' || current_setting('kt_check.case_number')
ORDER BY a.cmn_supplypointspecificnum__c;

SELECT e.* FROM db_corp.t_ep_contracted_power e
WHERE current_setting('kt_check.case_number') = ''
   OR e.created_by = 'it_KT1-4-01_' || current_setting('kt_check.case_number')
ORDER BY e.qsqb_dcis2_spl_pt_spc_no;

SELECT m.* FROM db_corp.t_30min_import_mng m
WHERE current_setting('kt_check.case_number') = ''
   OR m.created_by = 'it_KT1-4-01_' || current_setting('kt_check.case_number')
ORDER BY m.target_year_month, m.supply_point_number;

SELECT d.* FROM db_corp.t_ep_electricity_data_30min d
WHERE current_setting('kt_check.case_number') = ''
   OR d.created_by = 'it_KT1-4-01_' || current_setting('kt_check.case_number')
ORDER BY d.t01_kyo_ctn_tok_no, d.t01_get_ymd;

COMMIT;
