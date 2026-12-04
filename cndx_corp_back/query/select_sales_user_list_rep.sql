SELECT DISTINCT 	
A.sales_user_name
FROM	
db_corp.t_user_power_report_mng_info AS A
WHERE	
A.org_id = :org_id
AND 
A.create_status IN ('3', '4')
ORDER BY	
A.sales_user_name ASC;