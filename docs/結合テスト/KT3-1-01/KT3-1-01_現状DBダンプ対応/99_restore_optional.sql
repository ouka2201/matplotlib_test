-- 任意。専用DBを試験前に戻す場合のみ。6表の試験中の変更は全て失われる。
-- 実行する場合だけ下の FALSE を TRUE に変更。退避スキーマは残す。
DO $kt3101$
BEGIN
  IF NOT FALSE THEN
    RAISE EXCEPTION '復元は無効です。専用KT DBと退避元を確認してください';
  END IF;
  LOCK TABLE db_corp.t_arve_customer_info,
             db_corp.t_historical_arve_customer_info,
             db_corp.t_30min_import_mng,
             db_corp.t_ep_contracted_power,
             db_corp.t_ep_electricity_data_30min,
             db_corp.t_electricity_data_30min IN ACCESS EXCLUSIVE MODE NOWAIT;
  LOCK TABLE kt3101_bak_20261015.t_arve_customer_info,
                 kt3101_bak_20261015.t_historical_arve_customer_info,
                 kt3101_bak_20261015.t_30min_import_mng,
                 kt3101_bak_20261015.t_ep_contracted_power,
                 kt3101_bak_20261015.t_ep_electricity_data_30min,
                 kt3101_bak_20261015.t_electricity_data_30min IN SHARE MODE NOWAIT;
  IF (SELECT count(*) FROM kt3101_bak_20261015.t_arve_customer_info)<>49997
     OR (SELECT count(*) FROM kt3101_bak_20261015.t_historical_arve_customer_info)<>91759
     OR (SELECT count(*) FROM kt3101_bak_20261015.t_30min_import_mng)<>49997
     OR (SELECT count(*) FROM kt3101_bak_20261015.t_ep_contracted_power)<>49991
     OR (SELECT count(*) FROM kt3101_bak_20261015.t_ep_electricity_data_30min)<>1550420
     OR (SELECT count(*) FROM kt3101_bak_20261015.t_electricity_data_30min)<>40486 THEN
    RAISE EXCEPTION '退避件数不一致';
  END IF;
  TRUNCATE TABLE db_corp.t_arve_customer_info,
                 db_corp.t_historical_arve_customer_info,
                 db_corp.t_30min_import_mng,
                 db_corp.t_ep_contracted_power,
                 db_corp.t_ep_electricity_data_30min,
                 db_corp.t_electricity_data_30min;
  INSERT INTO db_corp.t_arve_customer_info SELECT * FROM kt3101_bak_20261015.t_arve_customer_info;
  IF (SELECT count(*) FROM db_corp.t_arve_customer_info)<>49997 THEN
    RAISE EXCEPTION 't_arve_customer_info 復元件数不一致';
  END IF;
  INSERT INTO db_corp.t_historical_arve_customer_info SELECT * FROM kt3101_bak_20261015.t_historical_arve_customer_info;
  IF (SELECT count(*) FROM db_corp.t_historical_arve_customer_info)<>91759 THEN
    RAISE EXCEPTION 't_historical_arve_customer_info 復元件数不一致';
  END IF;
  INSERT INTO db_corp.t_30min_import_mng SELECT * FROM kt3101_bak_20261015.t_30min_import_mng;
  IF (SELECT count(*) FROM db_corp.t_30min_import_mng)<>49997 THEN
    RAISE EXCEPTION 't_30min_import_mng 復元件数不一致';
  END IF;
  INSERT INTO db_corp.t_ep_contracted_power SELECT * FROM kt3101_bak_20261015.t_ep_contracted_power;
  IF (SELECT count(*) FROM db_corp.t_ep_contracted_power)<>49991 THEN
    RAISE EXCEPTION 't_ep_contracted_power 復元件数不一致';
  END IF;
  INSERT INTO db_corp.t_ep_electricity_data_30min SELECT * FROM kt3101_bak_20261015.t_ep_electricity_data_30min;
  IF (SELECT count(*) FROM db_corp.t_ep_electricity_data_30min)<>1550420 THEN
    RAISE EXCEPTION 't_ep_electricity_data_30min 復元件数不一致';
  END IF;
  INSERT INTO db_corp.t_electricity_data_30min SELECT * FROM kt3101_bak_20261015.t_electricity_data_30min;
  IF (SELECT count(*) FROM db_corp.t_electricity_data_30min)<>40486 THEN
    RAISE EXCEPTION 't_electricity_data_30min 復元件数不一致';
  END IF;
END
$kt3101$;
