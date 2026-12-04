from dataclasses import dataclass
import os

@dataclass(frozen=True)
class ElectricVisJobConfig:
    report_name: str
    workbook_name: str
    dashboard_name_list: list[str]
    datasouce_name_electric_row: str
    datasouce_name_electric_col: str

    @classmethod
    def from_env(cls) -> "ElectricVisJobConfig":
        return cls(
            report_name="Report",
            workbook_name=os.getenv("ElectricPowerReportFormatName_value"),
            dashboard_name_list=[
                "おもて",
                "うら",
            ],
            datasouce_name_electric_row = os.getenv("ElectricPowerDataSourceName_value_row"),
            datasouce_name_electric_col = os.getenv("ElectricPowerDataSourceName_value_col")
        )
