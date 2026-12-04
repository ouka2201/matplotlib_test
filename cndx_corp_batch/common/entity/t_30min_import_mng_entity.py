from sqlalchemy import DateTime, PrimaryKeyConstraint, String, func
from sqlalchemy.orm import DeclarativeBase, mapped_column


class Base(DeclarativeBase):
    pass


class T30minImportMng(Base):
    __tablename__ = "t_30min_import_mng"
    __table_args__ = (
        PrimaryKeyConstraint(
            "supply_point_number", "target_year_month", name="t_30min_import_mng_pkey"
        ),
        {"comment": "30分値取込管理", "schema": "db_corp"},
    )

    supply_point_number = mapped_column(
        String(22), primary_key=True, comment="供給地点特定番号(FK)"
    )
    target_year_month = mapped_column(String(6), primary_key=True, comment="対象年月")
    create_status = mapped_column(String(1), nullable=False, comment="作成状態")
    error_message = mapped_column(String(100), comment="エラーメッセージ")
    linked_error_message = mapped_column(String(100), comment="紐付けエラーメッセージ")
    linked_date = mapped_column(DateTime, comment="紐付け日時")
    created_by = mapped_column(String(50), nullable=False, comment="作成者")
    created_at = mapped_column(DateTime, comment="作成日時", default=func.now())
    updated_by = mapped_column(String(50), comment="更新者")
    updated_at = mapped_column(DateTime, comment="更新日時")
