-- 管理者またはシーケンス所有者が、確認済みのバッチ接続先DBで実行する。
-- check_zip_sequence_privileges.sql で execution_role = postgres、
-- sequence_usage / sequence_update がともに false の場合に使用する。
-- 他ロールで実行されている場合は、その実行ロールの権限を別途確認する。
GRANT USAGE ON SEQUENCE db_corp.t_user_power_report_mng_info_file_id_seq TO postgres;
