from sqlalchemy import Boolean, DateTime, Integer, PrimaryKeyConstraint, String, func
from sqlalchemy.orm import DeclarativeBase, mapped_column


class Base(DeclarativeBase):
    pass


class TUserPowerReportMngInfo(Base):
    __tablename__ = "t_power_report_mng_info"
    __table_args__ = (
        PrimaryKeyConstraint(
            "supply_point_number",
            "target_year_month",
            name="t_power_report_mng_info_pkey",
        ),
        {"comment": "電力見える化レポート管理情報", "schema": "db_corp"},
    )

    supply_point_number = mapped_column(
        String(27), primary_key=True, comment="供給地点特定番号(FK)"
    )
    target_year_month = mapped_column(
        String(6), primary_key=True, nullable=False, comment="対象年月"
    )
    company_id = mapped_column(String(14), comment="企業ID")
    syousapo_flg = mapped_column(
        Boolean,
        nullable=False,
        comment="省エネサポートサービス加入フラグ",
        default=False,
    )
    file_name = mapped_column(String(255), comment="ファイル名")
    report_created_at = mapped_column(DateTime, comment="レポート作成年月日")
    create_status = mapped_column(String(1), nullable=False, comment="作成状態")
    error_message = mapped_column(String(100), comment="エラーメッセージ")
    file_path = mapped_column(String(255), comment="ファイルパス")
    created_by = mapped_column(String(50), nullable=False, comment="作成者")
    created_at = mapped_column(
        DateTime, nullable=False, comment="作成日時", default=func.now()
    )
    updated_by = mapped_column(String(50), comment="更新者")
    updated_at = mapped_column(DateTime, comment="更新日時")
