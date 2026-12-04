SELECT	
A.file_path
FROM	
db_corp.t_user_power_report_mng_info AS A
WHERE	
A.file_id = :file_id;
