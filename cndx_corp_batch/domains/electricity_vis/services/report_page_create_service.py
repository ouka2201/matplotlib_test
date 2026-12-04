import io
from copy import deepcopy
from dataclasses import dataclass
from typing import Iterator, List, Optional

import fitz
import tableauserverclient as TSC

from cndx_corp_batch.common.constants import ReportStatus, ReportType
from cndx_corp_batch.common.context import BatchContext
from cndx_corp_batch.common.db import get_session
from cndx_corp_batch.common.entity.m_building_entity import MBuilding
from cndx_corp_batch.common.entity.t_report_storage_info_entity import (
    TReportStorageInfo,
)
from cndx_corp_batch.common.utils import get_target_period
from cndx_corp_batch.domains.electricity_vis.config import ElectricVisJobConfig
from cndx_corp_batch.domains.repository.m_building_repository import MBuildingRepository
from cndx_corp_batch.domains.repository.m_corporate_basic_repository import (
    MCorpBasicRepository,
)
from cndx_corp_batch.domains.repository.treport_repository import (
    ReportStorageRepository,
)


@dataclass(frozen=True)
class ReportFileResult:
    corp_number: str
    creation_id: str
    create_ret: bool
    pdf_file_name: Optional[str] = None
    pdf_stream: Optional[io.BytesIO] = None
    pdf_png_bytes: Optional[bytes] = None


@dataclass(frozen=True)
class TargetInfo:
    creation_id: str
    corporate_number: str


class ReportPageCreateService:
    """
    Tableau レポートページ生成サービス
    """

    def __init__(self, context: BatchContext, logger):
        self.context = context
        self.config = ElectricVisJobConfig.from_env()
        self.logger = logger

    def create(
        self, tableau_server: TSC.Server, targets: list[TReportStorageInfo]
    ) -> Iterator[ReportFileResult]:
        target_views = self._resolve_views(tableau_server)
        pdf_req_option = self._build_pdf_option()

        # session = self.context.db_session
        # with session.begin():
        for target in targets:
            try:
                with get_session() as session:
                    self.logger.info(f"{target.creation_id}のPDFファイルを作成します。")

                    pdf_req_option.orientation = (
                        TSC.PDFRequestOptions.Orientation.Landscape
                    )
                    option = deepcopy(pdf_req_option)
                    option.vf("Creation_Id_K", target.creation_id)
                    option.parameter("Creation_Id_K", target.creation_id)

                    pages = self._get_pages(target_views, option, tableau_server)
                    pdf_stream = self._to_pdf(pages)
                    png_bytes = self._to_preview_image(pdf_stream)

                    # レポート作成期間
                    report_period = get_target_period(
                        target.report_selection_period_from
                    )
                    # お客さま名
                    corp_repo = MCorpBasicRepository(session)
                    target_corp = corp_repo.find_by_corpnumber(target.corporate_number)
                    corp_name = target_corp.company_name
                    # 拠点名
                    building_repo = MBuildingRepository(session)
                    building_filters = [
                        MBuilding.corporate_number == target.corporate_number,
                        MBuilding.building_id == target.building_id,
                        MBuilding.agreement_category == target.agreement_category,
                        MBuilding.delete_flg.is_(False),
                    ]

                    building_targets = building_repo.find_by_conditions(
                        *building_filters
                    )
                    building_name = (
                        building_targets[0].location_identifier_name
                        if building_targets and len(building_targets) > 0
                        else "dummy"
                    )

                report_ret = ReportFileResult(
                    corp_number=target.corporate_number,
                    creation_id=target.creation_id,
                    create_ret=True,
                    pdf_file_name=f"{self.config.report_name}_{corp_name}_{building_name}_{report_period}_{int(target.target_month[4:6])}.pdf",
                    pdf_stream=pdf_stream,
                    pdf_png_bytes=png_bytes,
                )
                yield report_ret

            except Exception:
                self.logger.exception(
                    f"{target.creation_id}のPDFファイル作成が失敗しました。"
                )
                # status 更新は Job 側で
                report_ret = ReportFileResult(
                    corp_number=target.corporate_number,
                    creation_id=target.creation_id,
                    create_ret=False,
                )

                yield report_ret

    def create_bk(self, tableau_server: TSC.Server) -> List[ReportFileResult]:
        target_views = self._resolve_views(tableau_server)
        pdf_req_option = self._build_pdf_option()

        results: list[ReportFileResult] = []

        # if True:
        #     targets = [
        #         TargetInfo("10000007_1767591968_0", "2025071400001"),
        #         TargetInfo("10000007_1767593927_0", "2025071400001"),
        #         TargetInfo("10000007_1767594810_0", "2025071400001"),
        #         TargetInfo("10000007_1767597044_0", "2025071400001"),
        #     ]
        session = self.context.db_session
        with session.begin():
            repo = ReportStorageRepository(session)
            targets = repo.find_by_conditions(
                report_type=ReportType.ELEC_VISUAL_PDF,
                status=[ReportStatus.WORKING, ReportStatus.ERROR],
            )

            for target in targets:
                try:
                    self.logger.info(
                        "Create report pdf",
                        # extra={"creation_id": target.creation_id},
                    )

                    pdf_req_option.orientation = (
                        TSC.PDFRequestOptions.Orientation.Landscape
                    )
                    option = deepcopy(pdf_req_option)
                    option.vf("Creation_Id_K", target.creation_id)
                    option.parameter("Creation_Id_K", target.creation_id)

                    pages = self._get_pages(target_views, option, tableau_server)
                    pdf_stream = self._to_pdf(pages)
                    png_bytes = self._to_preview_image(pdf_stream)
                    pdf_bytes = pdf_stream.getvalue()
                    is_pdf = pdf_bytes.startswith(b"%PDF-")
                    self.logger.info(f"処理中対象{target.creation_id}: {is_pdf}")
                    results.append(
                        ReportFileResult(
                            corp_number=target.corporate_number,
                            creation_id=target.creation_id,
                            create_ret=True,
                            pdf_file_name=f"{self.config.report_name}_{target.creation_id}.pdf",
                            pdf_stream=pdf_stream,
                            pdf_png_bytes=png_bytes,
                        )
                    )

                except Exception:
                    self.logger.exception(
                        "PDF create failed",
                        extra={"creation_id": target.creation_id},
                    )
                    # status 更新は Job 側で
                    results.append(
                        ReportFileResult(
                            corp_number=target.corporate_number,
                            creation_id=target.creation_id,
                            create_ret=False,
                        )
                    )

                    continue

        return results

    def _resolve_views(self, server: TSC.Server) -> dict[str, TSC.ViewItem]:
        all_workbooks, _ = server.workbooks.get()
        workbook = next(
            wb for wb in all_workbooks if wb.name == self.config.workbook_name
        )

        server.workbooks.populate_views(workbook)

        views = {}
        # for v in workbook.views:
        #     if v.name in self.config.dashboard_name_list:
        #         views[v.name] = v

        for name in self.config.dashboard_name_list:
            for v in workbook.views:
                if v.name == name:
                    views[name] = v
                    break

        return views

    def _build_pdf_option(self) -> TSC.PDFRequestOptions:
        opt = TSC.PDFRequestOptions()
        opt.page_type = TSC.PDFRequestOptions.PageType.A4
        opt.parameter(name="locale", value="ja-jp")
        return opt

    def _get_pages(self, views, option, server) -> list[bytes]:
        pages = []
        for v in views.values():
            server.views.populate_pdf(v, option)
            pages.append(v.pdf)
        return pages

    def _to_pdf(self, pages: list[bytes]) -> io.BytesIO:
        stream = io.BytesIO()
        doc = fitz.open()

        for p in pages:
            src = fitz.open("pdf", p)
            doc.insert_pdf(src)
            src.close()

        doc.save(stream, garbage=4, deflate=True)
        doc.close()
        stream.seek(0)
        return stream

    def _to_preview_image(self, pdf_stream: io.BytesIO) -> bytes:
        doc = fitz.open("pdf", pdf_stream)
        page = doc.load_page(0)

        scale = 300 / page.rect.width
        pix = page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False)

        return pix.tobytes("jpeg", jpg_quality=80)
