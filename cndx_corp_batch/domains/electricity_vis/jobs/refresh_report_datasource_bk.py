import io
from copy import deepcopy
from typing import List

import fitz
import tableauserverclient as TSC

from cndx_corp_batch.common.constants import ReportStatus, ReportType
from cndx_corp_batch.common.context import BatchContext
from cndx_corp_batch.common.entity.t_report_storage_info_entity import (
    TReportStorageInfo,
)
from cndx_corp_batch.common.exceptions import BatchError
from cndx_corp_batch.domains.electricity_vis.config import ElectricVisJobConfig
from cndx_corp_batch.domains.repository.treport_repository import (
    ReportStorageRepository,
)
from cndx_corp_batch.domains.services.file_upload_service import FileUploadService
from cndx_corp_batch.jobs.base import BaseJob


class ElectricVisJob(BaseJob):
    def __init__(self, context: BatchContext):
        self.context = context
        self.config = ElectricVisJobConfig.from_env()
        self.report_targets: List[TReportStorageInfo] = []

    def run(self):
        self.context.logger.info(
            "start",
            extra={"workbook": self.config.workbook_name},
        )

        with self.context.tableau.signed_in() as tableau_server:
            # データソース抽出
            self._refresh_for_pg(tableau_server)

            # with self.context.db_session as session:
            #     repo = ReportStorageRepository(session)

            #     self.report_targets =  repo.find_by_conditions(
            #         report_type=ReportType.ELEC_VISUAL_PDF,
            #         status=ReportStatus.WORKING,
            #     )

            #     self._get_pages_list_postgres(tableau_server)

    def _refresh_for_pg(self, server: TSC.Server):

        # 全てのデータソースを取得
        all_datasources, _ = server.datasources.get()

        # 電力見えるかデータソース抽出
        datasouce_name_electric_row = self.config.datasouce_name_electric_row
        datasouce_name_electric_col = self.config.datasouce_name_electric_col

        for ds in all_datasources:

            if (
                not datasouce_name_electric_col
                and ds.name == datasouce_name_electric_col
            ) or (
                not datasouce_name_electric_row
                and ds.name == datasouce_name_electric_row
            ):
                # データソース抽出
                job = server.datasources.refresh(datasource_item=ds, incremental=True)
                server.jobs.wait_for_job(job.id, timeout=3600)

        if not job:
            self.context.logger.error(
                "電力見える化レポートのデータソースは見つかりません。"
            )
            raise BatchError("データソース見つかりません")

    # def _get_pages_list_postgres(self, tableau_server:TSC.Server):

    #         # ビュー（ダッシュボード）の検索
    #         all_workbooks, _ = tableau_server.workbooks.get()

    #         self.context.logger.info(f"self.workbook_name：★★{self.config.workbook_name}")
    #         target_workbook = next(
    #             wb for wb in all_workbooks if wb.name == self.config.workbook_name
    #         )

    #         tableau_server.workbooks.populate_views(target_workbook)

    #         # PDF印字オプション設定
    #         pdf_req_option = TSC.PDFRequestOptions()

    #         # ページタイプ
    #         pdf_req_option.page_type = TSC.PDFRequestOptions.PageType.A4

    #         pdf_req_option.parameter(name="locale", value="ja-jp")

    #         # 全ての対象ビューを取得 TODO 性能最適化
    #         target_views = {
    #             v_nm: None for v_nm in self.config.dashboard_name_list
    #         }
    #         for view_name in target_workbook.views:
    #             if view_name.name in target_views:
    #                 target_views[view_name.name] = view_name

    #         for report_target in self.report_targets:
    #             option = deepcopy(pdf_req_option)
    #             option.vf("Creation_Id_K", report_target.creation_id)

    #             # report pages取得
    #             report_pages = self._get_pages(target_views, option, tableau_server)
    #             # pagesからpdfストリーム取得
    #             pdf_stream = self._to_pdf(report_pages)

    #             pdf_file_name = f"{self.config.report_name}_{report_target.creation_id}.csv"

    #             # プレビュー生成
    #             pdf_png_bytes = self.pdf_to_img(pdf_stream)

    #             # ===== PDFを一時ファイルへ =====
    #             pdf_temp_path = self.file_upload.write_stream_to_temp_file(
    #                 pdf_stream,
    #                 suffix=".pdf",
    #             )

    #             # フォルダ構成名取得
    #             target_path_dict = {
    #                 "put_path": "corp",
    #                 "put_sub_path": "electricity_vis",
    #                 "corp_number" : report_target.corporate_number
    #             }

    #             upload_target_path = self.file_upload.pathjoin(
    #                 self.context.config.hdfs_base_path, *target_path_dict)

    #             # ファイル転送 comp を呼出
    #             self.file_upload.excute(
    #                 local_file_path=pdf_temp_path,
    #                 upload_target_path=upload_target_path,
    #                 logger=self.context.logger
    #             )

    #             try:
    #                 with self.context.db_session as session:
    #                     report_target.report_save_path = pdf_file_name
    #                     report_target.png_bytes = pdf_png_bytes
    #                     session.commit()

    #             except Exception as e:
    #                 self.context.logger.error("pdfレポート情報の生成に失敗しました。")
    #                 raise e

    # def _get_pages(
    #     self,
    #     views: dict[str, TSC.ViewItem],
    #     pdf_option: TSC.PDFRequestOptions,
    #     server: TSC.Server,
    # ) -> list[bytes]:
    #     """
    #     1つのレポートの pdf ページ・リストを返す
    #         :param views: ビュー リスト
    #         :param pdf_option: 作成用情報
    #         :param server: Tablue Server
    #     """

    #     pdf_pages = []

    #     for target_view in views.values():
    #         # レポートのデータを取得
    #         server.views.populate_pdf(target_view, pdf_option)

    #         # 結果の PDF をエクスポート
    #         pdf_bytes = target_view.pdf
    #         pdf_pages.append(pdf_bytes)

    #     return pdf_pages

    # def pdf_to_img(self, pdf_stream):
    #     pdf_doc = fitz.open("pdf", pdf_stream)

    #     # 1ページ目を取得
    #     page: fitz.Page = pdf_doc.load_page(0)

    #     # 元ページのサイズを取得
    #     page_rect = page.rect

    #     # プレビュー用の最大横幅（縮略図サイズ）
    #     max_width = 300

    #     # 横幅を基準に等比率でスケーリング
    #     scale = max_width / page_rect.width
    #     matrix = fitz.Matrix(scale, scale)

    #     # ページを画像としてレンダリング
    #     # ・alpha=False：透過情報を除外し、メモリ使用量を削減
    #     pix: fitz.Pixmap = page.get_pixmap(
    #         matrix=matrix,
    #         alpha=False
    #     )

    #     # JPEG形式のバイト列を生成（DB保存・高速処理向け）
    #     img_bytes = pix.tobytes(
    #         "jpeg",
    #         jpg_quality=80
    #     )

    #     return img_bytes

    # def _to_pdf(self, pdf_pages:list[bytes]) -> io.BytesIO:

    #     pdf_stream = io.BytesIO()
    #     pdf_doc = fitz.open()  # 新しいPDFドキュメントを作成

    #     for page in pdf_pages:
    #         page_pdf = fitz.open("pdf", page)
    #         pdf_doc.insert_pdf(page_pdf)
    #         page_pdf.close()

    #     pdf_doc.save(
    #         pdf_stream,
    #         incremental=False,
    #         garbage=4,
    #         deflate=True,
    #         clean=True,
    #     )

    #     pdf_doc.close()
    #     pdf_stream.seek(0)

    #     # TODO debug用
    #     size = pdf_stream.getbuffer().nbytes
    #     pos = pdf_stream.tell()

    #     return pdf_stream
