import io
from copy import deepcopy
from dataclasses import dataclass
from typing import Iterable, List, Optional

import fitz
import tableauserverclient as TSC

from cndx_corp_batch.common.constants import ReportStatus, ReportType
from cndx_corp_batch.common.context import BatchContext
from cndx_corp_batch.common.db import get_session
from cndx_corp_batch.common.entity.m_building_entity import MBuilding
from cndx_corp_batch.common.entity.t_building_info_entity import TBuildingInfo
from cndx_corp_batch.common.entity.t_report_storage_info_entity import (
    TReportStorageInfo,
)
from cndx_corp_batch.common.utils import get_target_period
from cndx_corp_batch.domains.cn_karte.config import CnkarteJobConfig
from cndx_corp_batch.domains.repository.cn_snapshot_repository import (
    TCnReportSnapshotRepository,
)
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
        self.config = CnkarteJobConfig.from_env()
        self.logger = logger

    def create(
        self, tableau_server: TSC.Server, targets: list[TReportStorageInfo]
    ) -> Iterable[ReportFileResult]:
        pdf_req_option = self._build_pdf_option()

        # session = self.context.db_session
        with get_session() as session:
            building_repo = MBuildingRepository(session)
            snapshot_repo = TCnReportSnapshotRepository(session)
            is_vis: bool = True
            is_simple: bool = True

            for target_report in targets:
                is_single: bool = True
                # レポート作成ページ決め

                target_seq = target_report.registration_seq
                is_vis = target_seq == 0

                target_format = target_report.format_type
                is_simple = target_format == "00"

                target_building_id = target_report.building_id
                is_group = target_building_id == "1"
                print(f"★★{target_report.creation_id}")

                try:
                    snapshot_target = snapshot_repo.find_by_creation_id(
                        target_report.creation_id
                    )
                    org_id = snapshot_target.org_id
                    min_year_month = snapshot_target.year_month
                    agreement_category = target_report.agreement_category
                    if target_building_id == "0":
                        # 企業全体

                        building_filters = [
                            TBuildingInfo.corporate_number
                            == target_report.corporate_number,
                            TBuildingInfo.agreement_category == agreement_category,
                            TBuildingInfo.org_id == org_id,
                            TBuildingInfo.delete_flg.is_(False),
                        ]
                        building_targets = building_repo.find_by_conditions(
                            *building_filters
                        )

                        # if not is_vis:
                        #     building_filters.append(
                        #         MBuilding.agreement_org == agreement_org
                        #     )
                        if building_targets:
                            if len(building_targets) > 1:
                                # 複数拠点テンプレートにする
                                is_single = False
                            else:
                                target_building_id = building_targets[0].building_id

                    elif is_group:
                        # グループ

                        building_filters = [
                            TBuildingInfo.corporate_number
                            == target_report.corporate_number,
                            TBuildingInfo.agreement_category == agreement_category,
                            TBuildingInfo.org_id == org_id,
                            TBuildingInfo.delete_flg.is_(False),
                        ]

                        if target_report.group1_id:
                            building_filters = self._get_group_condition(
                                target_report.group1_id,
                                target_report.option1_id,
                                building_filters,
                            )
                        if target_report.group2_id:
                            building_filters = self._get_group_condition(
                                target_report.group2_id,
                                target_report.option2_id,
                                building_filters,
                            )

                        building_targets = building_repo.find_by_conditions(
                            *building_filters
                        )

                        if building_targets:
                            if len(building_targets) > 1:
                                # 複数拠点テンプレートにする
                                is_single = False
                            else:
                                target_building_id = building_targets[0].building_id

                    if is_single:
                        workbook_name = self.config.single_workbook_name
                    else:
                        workbook_name = self.config.multiple_workbook_name

                    dashboard_name_list = self._get_dashboard_list(
                        is_single, is_vis, is_simple
                    )

                    # try:
                    self.logger.info(
                        f"{target_report.creation_id}のpdfファイルを作成します。"
                    )

                    target_views = self._resolve_views(
                        tableau_server, workbook_name, dashboard_name_list
                    )

                    option = deepcopy(pdf_req_option)
                    option.vf("Creation_Id_K", target_report.creation_id)
                    option.vf("Creation_Id_R", target_report.creation_id)

                    if is_vis:
                        if is_single:
                            # 単拠点フィルタ
                            option.vf("building_id", target_building_id)
                            self.logger.info(f"★★単拠点：{target_building_id}")

                        elif is_group:
                            # 複数拠点フィルタ
                            option.vf(
                                "group" + target_report.group1_id,
                                target_report.option1_id,
                            )
                            if target_report.group2_id:
                                option.vf(
                                    "group" + target_report.group2_id,
                                    target_report.option2_id,
                                )

                            self.logger.info(
                                f"★★グループ：{target_report.group1_id}:{target_report.option1_id}"
                            )

                    pages = self._get_pages(target_views, option, tableau_server)
                    pdf_stream = self._to_pdf(pages)
                    png_bytes = self._to_preview_image(pdf_stream)
                    # pdf_bytes = pdf_stream.getvalue()

                    # レポート作成期間
                    report_period = (
                        get_target_period(target_report.report_selection_period_from)
                        if target_report.report_selection_period_from
                        else get_target_period(min_year_month)
                    )
                    # お客さま名
                    corp_repo = MCorpBasicRepository(session)
                    target_corp = corp_repo.find_by_corpnumber(
                        target_report.corporate_number
                    )
                    corp_name = target_corp.company_name

                    pdf_file_name = (
                        f"{self.config.report_name}_{corp_name}_{report_period}.pdf"
                    )
                    if is_vis:
                        if is_single:
                            building_filters = [
                                MBuilding.corporate_number
                                == target_report.corporate_number,
                                MBuilding.agreement_category == agreement_category,
                                MBuilding.building_id == target_building_id,
                                MBuilding.delete_flg.is_(False),
                            ]
                            building_targets = building_repo.find_by_conditions(
                                *building_filters
                            )

                            if building_targets:
                                target_building_name = building_targets[
                                    0
                                ].location_identifier_name
                                pdf_file_name = f"{target_report.report_created_at.strftime('%Y%m%d%H%M%S')}_{self.config.report_name}_{corp_name}_{target_building_name}.pdf"
                        else:
                            pdf_file_name = f"{target_report.report_created_at.strftime('%Y%m%d%H%M%S')}_{self.config.report_name}_multi_{corp_name}.pdf"

                    report_ret = ReportFileResult(
                        corp_number=target_report.corporate_number,
                        creation_id=target_report.creation_id,
                        create_ret=True,
                        pdf_file_name=pdf_file_name,
                        pdf_stream=pdf_stream,
                        pdf_png_bytes=png_bytes,
                    )
                    yield report_ret

                except Exception:
                    self.logger.exception(
                        f"{target_report.creation_id}のPDFファイル作成が失敗しました。"
                    )

                    report_ret = ReportFileResult(
                        corp_number=target_report.corporate_number,
                        creation_id=target_report.creation_id,
                        create_ret=False,
                    )
                    yield report_ret

    def _get_group_condition(self, group_id, option_id, building_filters):
        GROUP_COLUMN_MAP = {
            "1": MBuilding.group1,
            "2": MBuilding.group2,
            "3": MBuilding.group3,
            "4": MBuilding.group4,
            "5": MBuilding.group5,
        }

        if group_id in GROUP_COLUMN_MAP:
            building_filters.append(GROUP_COLUMN_MAP[group_id] == option_id)
        return building_filters

    def _get_dashboard_list(
        self,
        is_single: bool,
        is_vis: bool,
        is_simple: bool,
    ) -> list[str]:
        dashboards = [
            "CNカルテ_P1",  # title
            "CNカルテ_P2",  # pie chart
        ]

        # 可視化 × 標準 のときだけ ZEB
        if is_vis and not is_simple:
            dashboards.append("CNカルテ_P5")  # ZEB raida

        # 拠点数によるテーブル
        if is_single:
            dashboards.append("CNカルテ_P3")  # single table
        else:
            dashboards.append("CNカルテ_P4")  # multiple table

        return dashboards

    def _resolve_views(
        self, server: TSC.Server, workbook_name, dashboard_name_list
    ) -> dict[str, TSC.ViewItem]:
        all_workbooks, _ = server.workbooks.get()
        workbook = next(wb for wb in all_workbooks if wb.name == workbook_name)

        server.workbooks.populate_views(workbook)

        views = {}
        # for v in workbook.views:
        #     if v.name in dashboard_name_list:
        #         views[v.name] = v

        # バッチ決めページ順保つため、ループベース変更
        for name in dashboard_name_list:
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
