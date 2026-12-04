import os

from flask import current_app
from flask.views import MethodView

from cndx_corp_back.api.report import report_bp
from cndx_corp_back.common.decorators import controller
from cndx_corp_back.service.report.power_report_contact_download_service import (
    PowerReportContactDownloadService,
)


class PowerReportContactDownloadApi(MethodView):
    @controller
    def get(self, dict_request_data, logger=None):
        """APIのGET処理

        Args:
            dict_request_data (dict): APIへのリクエストパラメータ
            logger (logger): ロガー

        Returns:
            Any: ファイルレスポンス
        """
        if logger is None:
            logger = current_app.logger

        logger.info(
            f"{os.path.basename(__file__)} – 担当者別電力見える化レポートダウンロードAPI呼び出し開始"
        )

        # サービス呼び出し
        response = PowerReportContactDownloadService().execute(dict_request_data)

        logger.info(f"{os.path.basename(__file__)} – API呼び出し正常終了")
        return response


# ルーティング登録
power_report_contact_download_view = PowerReportContactDownloadApi.as_view(
    "power_report_contact_download_api"
)
report_bp.add_url_rule(
    "/power-report/contact_download",
    view_func=power_report_contact_download_view,
    methods=["GET"],
)
