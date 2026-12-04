SELECT 	
TO_CHAR(MAX(A.report_created_at), 'YYYY/MM/DD') 
FROM	
db_corp.t_power_report_mng_info AS A
WHERE	
A.target_year_month = :target_year_month;
