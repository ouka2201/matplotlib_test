from dataclasses import dataclass
import os

@dataclass(frozen=True)
class CnkarteJobConfig:
    report_name: str
    single_workbook_name: str
    multiple_workbook_name: str
    dashboard_name_list: list[str]
    datasouce_name: str

    @classmethod
    def from_env(cls) -> "CnkarteJobConfig":
        return cls(
            report_name = "Karte",
            single_workbook_name=os.getenv("CnProfileReportFormatName_value_single"),
            multiple_workbook_name=os.getenv("CnProfileReportFormatName_value_multiple"),
            datasouce_name = os.getenv("CnProfileDataSourceName_value"),
            dashboard_name_list = [
                "CNカルテ_P1", # title
                "CNカルテ_P2", # pie chart
                "CNカルテ_P5", # ZEB raida
                "CNカルテ_P3", # single table
                "CNカルテ_P4", # multiple table
            ],
            # # 可視化単拠点標準版
            # vis_single_dashboard_name_list = [
            #     "CNカルテ_P1", # title
            #     "CNカルテ_P2", # pie chart
            #     "CNカルテ_P5", # ZEB raida
            #     "CNカルテ_P3", # single table
            # ]
            # # 可視化複数拠点標準版
            # vis_multi_dashboard_name_list = [
            #     "CNカルテ_P1", # title
            #     "CNカルテ_P2", # pie chart
            #     "CNカルテ_P5", # ZEB raida
            #     "CNカルテ_P4", # multiple table
            # ]

            # # 可視化単拠点簡易版
            # vis_single_simple_dashboard_name_list = [
            #     "CNカルテ_P1", # title
            #     "CNカルテ_P2", # pie chart
            #     "CNカルテ_P3", # single table
            # ]
            # # 可視化複数拠点簡易版
            # vis_multi_simple_dashboard_name_list = [
            #     "CNカルテ_P1", # title
            #     "CNカルテ_P2", # pie chart
            #     "CNカルテ_P4", # multiple table
            # ]

            # # 地銀単拠点
            # single_dashboard_name_list = [
            #     "CNカルテ_P1", # title
            #     "CNカルテ_P2", # pie chart
            #     "CNカルテ_P3", # single table
            # ]
            # # 地銀複数拠点    
            # multi_dashboard_name_list = [
            #     "CNカルテ_P1", # title
            #     "CNカルテ_P2", # pie chart
            #     "CNカルテ_P4", # multiple table
            # ]
        )

