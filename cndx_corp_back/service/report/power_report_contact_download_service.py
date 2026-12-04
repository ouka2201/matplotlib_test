import mimetypes
import os
import urllib.parse

from flask import (
    Blueprint,
    Response,
    abort,
    stream_with_context,
)
from sqlalchemy import text

from cndx_corp_back.common.database_manager import get_scoped_session
from cndx_corp_back.common.decorators import service
from cndx_corp_back.common.query import load_sql_file
from cndx_corp_back.constant import messages

files_bp = Blueprint("files", __name__)


class PowerReportContactDownloadService:
    @service
    def execute(self, dict_request_data: dict, logger=None):
        """ファイルダウンロード実行

        Args:
            dict_request_data (dict): APIからのリクエストパラメータ
            logger (logger): ロガー

        Returns:
            Any: チャンク方式でダウンロードしたファイル
        """
        file_id = dict_request_data.get("file_id")
        file_name = dict_request_data.get("file_name")
        file_id = self.required_validation_check(file_id)
        sql_query = load_sql_file("select_user_power_report_filepath.sql")
        params = {"file_id": file_id}
        with get_scoped_session() as session:
            row = session.execute(text(sql_query), params).first()
            file_path = row[0]

        if not file_path or not os.path.isfile(file_path):
            abort(404)

        mime_type, _ = mimetypes.guess_type(file_path)

        @stream_with_context
        def generate():
            logger.info(
                f"PowerReportContactDownloadService:{file_id},{file_name}, チャンク処理開始"
            )
            with open(file_path, "rb") as file_handle:
                while True:
                    chunk = file_handle.read(64 * 1024)
                    if not chunk:
                        logger.info(
                            f"PowerReportContactDownloadService:{file_id},{file_name}, チャンク処理終了"
                        )
                        break

                    yield chunk

        response = Response(
            generate(), mimetype=mime_type or "application/octet-stream"
        )
        response.headers["Content-Disposition"] = (
            f"attachment; filename=*=UTF-8''{urllib.parse.quote(file_name)}"
        )
        response.content_length = os.path.getsize(file_path)
        logger.info(
            f"PowerReportContactDownloadService:{file_id},{file_name}, レポートダウンロード成功"
        )
        return response

    def required_validation_check(self, file_id: int):
        """必須・Validationチェック

        Args:
            file_id (int): APIからのリクエストパラメータ。ファイルID

        Raises:
            Exception(messages.MESSAGES["LMMRCRE0105"])

        Returns:
            int: file_id
        """
        if not isinstance(file_id, int) or file_id <= 0:
            raise Exception(messages.MESSAGES["LMMRCRE0105"])

        return file_id
