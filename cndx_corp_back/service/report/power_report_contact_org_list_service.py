import re

from sqlalchemy import text

from cndx_corp_back.common.database_manager import get_scoped_session
from cndx_corp_back.common.decorators import service
from cndx_corp_back.common.query import load_sql_file
from cndx_corp_back.constant import messages
from cndx_corp_back.constant.constants import OrgTypeCode


class PowerReportContactOrgListService:
    @service
    def execute(self, dict_request_data: dict, logger=None):
        """担当組織取得

        Args:
            dict_request_data (dict): APIからのリクエストパラメータ
            logger (logger): ロガー

        Returns:
            Dict: SQLで取得したレスポンスのマッピング
        """
        org_id = dict_request_data.get("org_id")
        org_type_code = dict_request_data.get("org_type_code")
        org_id, org_type_code = self.validation_check(org_id, org_type_code)
        params = {"org_id": org_id, "org_type_code": org_type_code}

        if org_type_code == OrgTypeCode.EP.value:  # EPの場合
            sales_user_list_sql = "select_sales_user_list_ep.sql"
            org_list_sql = "select_user_org_list_ep.sql"
        if org_type_code == OrgTypeCode.REP.value:  # REPの場合
            sales_user_list_sql = "select_sales_user_list_rep.sql"
            org_list_sql = "select_user_org_list_rep.sql"

        with get_scoped_session() as session:
            sql_query = load_sql_file(sales_user_list_sql)
            sales_user_list = [
                dict(row._mapping)
                for row in session.execute(text(sql_query), params).fetchall()
            ]
            sql_query = load_sql_file(org_list_sql)
            org_list = [
                dict(row._mapping)
                for row in session.execute(text(sql_query), params).fetchall()
            ]

        response = {"sales_user_list": sales_user_list, "org_list": org_list}

        logger.info(
            f"PowerReportContactOrgListService: 顧客担当者・担当組織取得成功 {response}"
        )
        return response

    def validation_check(self, org_id: str, org_type_code: str):
        """Validationチェック

        Args:
            org_id (str): APIからのリクエストパラメータ。組織ID
            org_type_code (str): APIからのリクエストパラメータ。組織種別コード

        Raises:
            Exception(messages.MESSAGES["LMMRCRE0101"])
            Exception(messages.MESSAGES["LMMRCRE0102"])

        Returns:
            str: org_id
            str: org_type_code
        """
        if not re.match(r"^[A-Za-z0-9]+$", org_id):
            raise Exception(messages.MESSAGES["LMMRCRE0101"])
        if org_type_code not in [
            OrgTypeCode.EP.value,
            OrgTypeCode.REP.value,
        ]:
            raise Exception(messages.MESSAGES["LMMRCRE0102"])
        return org_id, org_type_code
