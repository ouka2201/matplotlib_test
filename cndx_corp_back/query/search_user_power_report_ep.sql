SELECT	
A.sales_user_name,
A.file_name,
A.file_id,
A.syousapo_flg,
A.user_org_name,
A.target_year_month
FROM	
db_corp.t_user_power_report_mng_info AS A
WHERE	
(:target_year_month IS NULL OR A.target_year_month = :target_year_month)
AND	
(:sales_user_name IS NULL OR A.sales_user_name = :sales_user_name)
AND	
(:user_org_id IS NULL OR A.org_id = :user_org_id)
AND	
A.create_status IN ('3', '4')	
ORDER BY	
A.file_created_at DESC,
A.user_org_name ASC,
A.sales_user_name ASC,
A.file_name ASC;