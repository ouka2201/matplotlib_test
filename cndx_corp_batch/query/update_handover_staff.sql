-- バッチ処理内容定義書 7：引継先の組織と担当者に更新する。
UPDATE db_corp.m_staff_info
SET org_id = :handover_to_org_id,
    user_id = :handover_to_user_id,
    updated_by = :executed_by,
    updated_at = :current_time
WHERE corporate_number = :corporate_number
  AND org_id = :handover_from_org_id
  AND user_id = :handover_from_user_id
