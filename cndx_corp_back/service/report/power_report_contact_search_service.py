import re

from sqlalchemy import text

from cndx_corp_back.common.database_manager import get_scoped_session
from cndx_corp_back.common.decorators import service
from cndx_corp_back.common.query import load_sql_file
from cndx_corp_back.constant import messages
from cndx_corp_back.constant.constants import OrgTypeCode


class PowerReportContactSearchService:
    @service
    def execute(self, dict_request_data: dict, logger=None):
        """見える化レポート進捗実行

        Args:
            dict_request_data (dict): APIからのリクエストパラメータ
            logger (logger): ロガー

        Returns:
            List: SQLで取得したレスポンスのマッピング
        """
        org_id = dict_request_data.get("org_id")
        org_type_code = dict_request_data.get("org_type_code")
        sales_user_name = dict_request_data.get("sales_user_name")
        user_org_id = dict_request_data.get("user_org_id")
        targe_year_month = dict_request_data.get("target_year_month")
        org_id, org_type_code, sales_user_name, user_org_id, targe_year_month = (
            self.validation_check(
                org_id, org_type_code, sales_user_name, user_org_id, targe_year_month
            )
        )
        if org_type_code == OrgTypeCode.EP.value:
            sql_query = load_sql_file("search_user_power_report_ep.sql")
            params = {
                "target_year_month": targe_year_month,
                "sales_user_name": sales_user_name,
                "user_org_id": user_org_id,
            }
        if org_type_code == OrgTypeCode.REP.value:
            sql_query = load_sql_file("search_user_power_report_rep.sql")
            params = {
                "org_id": org_id,
                "target_year_month": targe_year_month,
                "sales_user_name": sales_user_name,
            }

        with get_scoped_session() as session:
            response = [
                dict(row._mapping)
                for row in session.execute(text(sql_query), params).fetchall()
            ]

        logger.info(f"PowerReportContactSearchService: レポート検索成功 {response}")
        return response

    def validation_check(
        self,
        org_id: str,
        org_type_code: str,
        sales_user_name: str,
        user_org_id: str,
        target_year_month: str,
    ):
        """Validationチェック

        Args:
            org_id (str): APIからのリクエストパラメータ。組織ID
            org_type_code (str): APIからのリクエストパラメータ。組織種別コード
            sales_user_name (str): APIからのリクエストパラメータ。顧客所有者
            user_org_id (str): APIからのリクエストパラメータ。担当者組織ID
            target_year_month (str): APIからのリクエストパラメータ。対象年月

        Raises:
            Exception(messages.MESSAGES["LMMRCRE0101"])
            Exception(messages.MESSAGES["LMMRCRE0102"])
            Exception(messages.MESSAGES["LMMRCRE0104"])
            Exception(messages.MESSAGES["LMMRCRE0107"])

        Returns:
            str: org_id
            str: org_type_code
            str: sales_user_name
            str: user_org_id
            str: target_year_month
        """
        if not re.match(r"^[A-Za-z0-9]+$", org_id):
            raise Exception(messages.MESSAGES["LMMRCRE0101"])
        if org_type_code not in [
            OrgTypeCode.EP.value,
            OrgTypeCode.REP.value,
        ]:
            raise Exception(messages.MESSAGES["LMMRCRE0102"])
        if sales_user_name is not None:
            if not re.match(
                r"^[0~9!-/:@[-`{-~ぁ-んァ-ヶー々ヵ\u4E00-\u9FFF]+$", sales_user_name
            ):
                raise Exception(messages.MESSAGES["LMMRCRE0103"])
        if user_org_id is not None:
            if not re.match(r"^[A-Za-z0-9]+$", user_org_id):
                raise Exception(messages.MESSAGES["LMMRCRE0104"])
        if target_year_month is not None:
            if not re.match(r"^[0-9]+$", target_year_month):
                raise Exception(messages.MESSAGES["LMMRCRE0107"])
        return org_id, org_type_code, sales_user_name, user_org_id, target_year_month
