SELECT	
COUNT(*)
FROM	
db_corp.t_power_report_mng_info AS A
WHERE	
A.target_year_month = :latest_target_year_month
AND 
A.create_status IN ('1', '2');
