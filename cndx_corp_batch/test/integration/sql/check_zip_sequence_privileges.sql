-- バッチと同じ接続先・認証・ロール設定で実行する（読み取り専用）。
-- nextval / setval は呼び出さず、採番値と業務データを変更しない。
SELECT current_database() AS database_name,
       inet_server_addr() AS server_address,
       inet_server_port() AS server_port,
       session_user AS login_role,
       current_user AS execution_role,
       r.rolsuper AS execution_role_is_superuser
FROM pg_catalog.pg_roles AS r
WHERE r.rolname = current_user;

WITH target AS (
    SELECT pg_get_serial_sequence(
        'db_corp.t_user_power_report_mng_info', 'file_id'
    ) AS sequence_name
)
SELECT sequence_name,
       has_schema_privilege(current_user, 'db_corp', 'USAGE') AS schema_usage,
       has_table_privilege(current_user,
           'db_corp.t_user_power_report_mng_info', 'INSERT') AS table_insert,
       has_sequence_privilege(current_user, sequence_name, 'USAGE') AS sequence_usage,
       has_sequence_privilege(current_user, sequence_name, 'UPDATE') AS sequence_update
FROM target;
