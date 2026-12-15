-- 元の接続が応答しない場合は、同じユーザー・同じDBの別接続で確認する。
-- タイムアウト設定はこのSQLを実行中の接続の値。元接続のセッション設定は別途確認する。
SELECT current_database() AS "DB", pg_backend_pid() AS "確認用PID",
       current_setting('statement_timeout') AS "文の制限",
       current_setting('lock_timeout') AS "ロック待ち制限",
       current_setting('transaction_timeout',true) AS "取引全体の制限",
       to_regnamespace('kt3101_bak_20261015') IS NOT NULL AS "退避先あり",
       a.pid, a.application_name, a.state, clock_timestamp()-a.xact_start AS "経過",
       a.wait_event_type, a.wait_event, pg_blocking_pids(a.pid) AS "待ち先PID",
       EXISTS (SELECT 1 FROM pg_locks l WHERE l.pid=a.pid AND l.granted
               AND l.mode='AccessExclusiveLock' AND l.relation='db_corp.t_ep_electricity_data_30min'::regclass) AS "EP表排他中"
FROM (SELECT 1) AS dummy
LEFT JOIN pg_stat_activity a ON a.datname=current_database() AND a.usename=current_user
  AND a.pid<>pg_backend_pid() AND (a.xact_start IS NOT NULL OR a.state LIKE 'idle in transaction%')
ORDER BY a.xact_start;
