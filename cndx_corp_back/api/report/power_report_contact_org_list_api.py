from flask import current_app
from flask.views import MethodView

from cndx_corp_back.api.report import report_bp
from cndx_corp_back.common.decorators import controller
from cndx_corp_back.service.report.power_report_contact_org_list_service import (
    PowerReportContactOrgListService,
)


class PowerReportContactOrgListApi(MethodView):
    @controller
    def get(self, dict_request_data, logger=None):
        """APIのGET処理

        Args:
            dict_request_data (dict): APIへのリクエストパラメータ
            logger (logger): ロガー

        Returns:
            Dict: APIのレスポンス
        """
        if logger is None:
            logger = current_app.logger

        logger.info(
            f"{dict_request_data} – 担当者別電力見える化レポート 組織取得処理開始"
        )

        # サービス呼び出し
        response = PowerReportContactOrgListService().execute(dict_request_data)

        logger.info(f"{dict_request_data} – 組織取得処理正常終了")
        return response


# ルーティング登録
power_report_contact_org_list_view = PowerReportContactOrgListApi.as_view(
    "power_report_contact_org_list_api"
)
report_bp.add_url_rule(
    "/power-report/org_list",
    view_func=power_report_contact_org_list_view,
    methods=["GET"],
)
