from flask import current_app
from flask.views import MethodView

from cndx_corp_back.api.report import report_bp
from cndx_corp_back.common.decorators import controller
from cndx_corp_back.service.report.power_report_contact_search_service import (
    PowerReportContactSearchService,
)


class PowerReportContactSearchApi(MethodView):
    @controller
    def get(self, dict_request_data, logger=None):
        """APIのGET処理

        Args:
            dict_request_data (dict): APIへのリクエストパラメータ
            logger (logger): ロガー

        Returns:
            List: APIのレスポンス
        """
        if logger is None:
            logger = current_app.logger

        logger.info(f"{dict_request_data} – 担当者別電力見える化レポート 検索処理開始")

        # サービス呼び出し
        response = PowerReportContactSearchService().execute(dict_request_data)

        logger.info(f"{dict_request_data} – 検索処理正常終了")
        return response


# ルーティング登録
power_report_contact_search_view = PowerReportContactSearchApi.as_view(
    "power_report_contact_search_api"
)
report_bp.add_url_rule(
    "/power-report/contact_search",
    view_func=power_report_contact_search_view,
    methods=["GET"],
)
