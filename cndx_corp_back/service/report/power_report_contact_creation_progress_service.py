import re
from datetime import datetime

from dateutil.relativedelta import relativedelta
from sqlalchemy import text

from cndx_corp_back.common.database_manager import get_scoped_session
from cndx_corp_back.common.decorators import service
from cndx_corp_back.common.query import load_sql_file
from cndx_corp_back.constant import messages


class PowerReportContactCreationProgressService:
    @service
    def execute(self, dict_request_data: dict, logger=None):
        """見える化レポート進捗実行

        Args:
            dict_request_data (dict): APIからのリクエストパラメータ
            logger (logger): ロガー

        Returns:
            Dict: SQLで取得したレスポンスのマッピング
        """
        latest_target_year_month = dict_request_data.get("latest_target_year_month")
        latest_target_year_month = self.required_validation_check(
            latest_target_year_month
        )
        params = {"latest_target_year_month": latest_target_year_month}

        with get_scoped_session() as session:
            sql_query = load_sql_file("count_creating_report.sql")

            # 作成依頼、作成中のレポートを取得
            creating_report_count = session.execute(text(sql_query), params).fetchall()
            count_num = creating_report_count[0][0]

            # 作成依頼、作成中のレポートが0のとき
            if count_num == 0:
                # 対象顧客数
                logger.info(
                    "PowerReportContactCreationProgressService: ARVEお客さま情報TBL検索"
                )
                target_customer_count = session.execute(
                    text(load_sql_file("count_arve_customer.sql"))
                ).fetchall()
                # 対象年月
                target_year_month = latest_target_year_month
            else:
                # 対象顧客数
                logger.info(
                    "PowerReportContactCreationProgressService: 過去分ARVEお客さま情報TBL検索"
                )
                target_customer_count = session.execute(
                    text(load_sql_file("count_historical_arve_customer.sql"))
                ).fetchall()
                # 対象年月に一月前の月を指定
                target_year_month = datetime.strptime(latest_target_year_month, "%Y%m")
                target_year_month = target_year_month - relativedelta(months=1)
                target_year_month = target_year_month.strftime("%Y%m")

            logger.info(
                f"PowerReportContactCreationProgressService: 対象年月に{target_year_month}を設定"
            )

            params = {"target_year_month": target_year_month}

            # レポート作成完了数
            report_completed_count = session.execute(
                text(load_sql_file("count_completed_report.sql")), params
            ).fetchall()

            # レポート作成成功数
            report_success_count = session.execute(
                text(load_sql_file("count_success_report.sql")), params
            ).fetchall()

            # 作成完了日
            report_created_at = session.execute(
                text(load_sql_file("select_latest_report_created_at.sql")), params
            ).fetchall()

        response = {
            "target_year_month": target_year_month,
            "target_customer_count": target_customer_count[0][0],
            "report_completed_count": report_completed_count[0][0],
            "report_success_count": report_success_count[0][0],
            "report_created_at": report_created_at[0][0],
        }

        logger.info(
            f"PowerReportContactCreationProgressService: 作成進捗取得成功 {response}"
        )
        return response

    def required_validation_check(self, latest_target_year_month: str):
        """必須・Validationチェック

        Args:
            latest_target_year_month (str): APIからのリクエストパラメータ。最新対象年月

        Raises:
            Exception(messages.MESSAGES["LMMRCRE0106"])

        Returns:
            str: latest_target_year_month
        """
        if latest_target_year_month is None or not re.match(
            r"^[0-9]{6}$", latest_target_year_month
        ):
            raise Exception(messages.MESSAGES["LMMRCRE0106"])
        return latest_target_year_month
