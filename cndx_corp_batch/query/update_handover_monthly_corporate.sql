-- 月次法人別集計データの引継ぎ。
UPDATE db_corp.t_monthly_corporate_energy_aggregation
SET org_id = :handover_to_org_id,
    updated_by = :executed_by,
    updated_at = :current_time
WHERE corporate_number = :corporate_number
  AND org_id = :handover_from_org_id
