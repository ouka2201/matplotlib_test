from sqlalchemy import Boolean, DateTime, Integer, PrimaryKeyConstraint, String, func
from sqlalchemy.orm import DeclarativeBase, mapped_column


class Base(DeclarativeBase):
    pass


class TUserPowerReportMngInfo(Base):
    __tablename__ = "t_user_power_report_mng_info"
    __table_args__ = (
        PrimaryKeyConstraint(
            "file_id",
            name="t_user_power_report_mng_info_pkey",
        ),
        {"comment": "担当者別電力見える化レポート管理情報", "schema": "db_corp"},
    )

    file_id = mapped_column(
        Integer, primary_key=True, nullable=False, comment="ファイルID"
    )
    file_name = mapped_column(String(255), comment="ファイル名")
    file_path = mapped_column(String(255), comment="ファイルパス")
    file_created_at = mapped_column(DateTime, comment="ファイル作成日時")
    create_status = mapped_column(String(1), comment="作成状態")
    org_id = mapped_column(String(20), nullable=False, comment="組織ID")
    user_org_name = mapped_column(String(1300), nullable=False, comment="担当組織")
    sales_user_name = mapped_column(String(1300), nullable=False, comment="顧客担当者")
    target_year_month = mapped_column(String(6), nullable=False, comment="対象年月")
    syousapo_flg = mapped_column(
        Boolean,
        nullable=False,
        comment="省エネサポートサービス加入フラグ",
        default=False,
    )
    created_by = mapped_column(String(50), nullable=False, comment="作成者")
    created_at = mapped_column(
        DateTime, nullable=False, comment="作成日時", default=func.now()
    )
    updated_by = mapped_column(String(50), comment="更新者")
    updated_at = mapped_column(DateTime, comment="更新日時")
