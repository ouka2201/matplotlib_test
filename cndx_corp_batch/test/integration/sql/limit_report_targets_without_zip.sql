-- 検証DB用：Bの作成対象を指定地点に絞り、CのZIP対象を0件にする。
-- 作成状態4（完了・警告）とZIP化済フラグを検証用に設定する。実際のZIPは作成しない。
-- バッチ停止中に、補正前のDBダンプを取得してから実行する。
-- 既存ZIP候補は過去月も除外するため、影響範囲は対象年月だけには限定されない。
BEGIN;

SET LOCAL report_test.target_ym = '202610';
-- Bで処理を残す供給地点番号。複数なら半角カンマ区切り（空白なし）。必ず書き換える。
SET LOCAL report_test.keep_points = '<残す供給地点番号1>,<残す供給地点番号2>';

-- 指定地点が対象年月の取込完了データに存在することを、更新前に確認する。
DO $$
BEGIN
    IF EXISTS (
        SELECT 1
        FROM unnest(string_to_array(current_setting('report_test.keep_points'), ',')) AS k(point)
        WHERE NOT EXISTS (
            SELECT 1 FROM db_corp.t_arve_customer_info a
            INNER JOIN db_corp.t_30min_import_mng m
                ON m.supply_point_number = a.cmn_supplypointspecificnum__c
            WHERE a.cmn_supplypointspecificnum__c = k.point
              AND m.target_year_month = current_setting('report_test.target_ym')
              AND m.create_status = '3'
        )
    ) THEN
        RAISE EXCEPTION 'keep_pointsを確認してください。対象年月のARVE・取込完了管理がない地点が含まれています。';
    END IF;
END $$;

-- BEGIN MUTATIONS
-- 1. Cの最終抽出には対象年月条件がないので、既存候補は全月で除外する。
UPDATE db_corp.t_power_report_mng_info
SET zip_flg = TRUE, updated_by = 'test_limit_report_targets', updated_at = CURRENT_TIMESTAMP
WHERE zip_flg = FALSE;

-- 2. 対象年月の既存B対象（状態2・5）のうち、指定外の地点を状態4へ変更する。
-- 指定地点の状態は維持する。既に状態3・4の指定地点を再作成するSQLではない。
UPDATE db_corp.t_power_report_mng_info
SET create_status = '4', updated_by = 'test_limit_report_targets', updated_at = CURRENT_TIMESTAMP
WHERE target_year_month = current_setting('report_test.target_ym')
  AND create_status IN ('2', '5')
  AND supply_point_number NOT IN (
      SELECT unnest(string_to_array(current_setting('report_test.keep_points'), ','))
  );

-- 3. 未登録の管理行も先に用意する。Bによる状態2・zip_flg=falseの自動登録を防ぐ。
INSERT INTO db_corp.t_power_report_mng_info (
    supply_point_number, target_year_month, company_id, syousapo_flg,
    file_name, report_created_at, create_status, error_message, file_path,
    zip_flg, created_by, created_at
)
SELECT a.cmn_supplypointspecificnum__c, m.target_year_month, a.cmn_kigyoid_fk__c,
       CASE WHEN a.recordtypeid = '省エネサポートサービス' THEN TRUE ELSE FALSE END,
       '', NULL,
       CASE WHEN a.cmn_supplypointspecificnum__c IN (
           SELECT unnest(string_to_array(current_setting('report_test.keep_points'), ','))
       ) THEN '2' ELSE '4' END,
       '', '', TRUE, 'test_limit_report_targets', CURRENT_TIMESTAMP
FROM db_corp.t_arve_customer_info a
INNER JOIN db_corp.t_30min_import_mng m
    ON m.supply_point_number = a.cmn_supplypointspecificnum__c
WHERE m.target_year_month = current_setting('report_test.target_ym')
  AND m.create_status = '3'
ON CONFLICT (supply_point_number, target_year_month) DO NOTHING;
-- END MUTATIONS

-- Bの作成対象。指定地点だけになっていることを確認する。
SELECT supply_point_number, target_year_month, create_status, zip_flg
FROM db_corp.t_power_report_mng_info
WHERE target_year_month = current_setting('report_test.target_ym')
  AND create_status IN ('2', '5')
ORDER BY supply_point_number;

-- 0件ならCのZIP対象は0件。全月で確認する（担当者の完了判定前の候補件数）。
SELECT count(*) AS zip_candidate_count
FROM db_corp.t_power_report_mng_info
WHERE create_status = '3' AND zip_flg = FALSE;

COMMIT;
-- 実行途中でエラーになった場合はROLLBACKしてから原因を修正する。
-- 反映後はDBダンプで復元する。除外行・フラグを一律に戻すと補正前の状態は再現できない。
