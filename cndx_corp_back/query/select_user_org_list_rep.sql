SELECT DISTINCT 
A.org_id, A.org_name
FROM	
db_corp.m_user_organization_info AS A
WHERE	
A.org_id = :org_id
AND 
A.delete_flg = false
ORDER BY	
A.org_name ASC;