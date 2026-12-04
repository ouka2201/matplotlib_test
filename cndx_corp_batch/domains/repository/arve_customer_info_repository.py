from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from cndx_corp_batch.common.entity.t_arve_customer_info_entity import (
    TArveCustomerInfo,
)


class TArveCustomerInfoRepository:
    """ARVEお客さま情報リポジトリ"""

    def __init__(self, session: Session):
        """
        Parameters:
            session (Session): セッション
        """
        self.session = session

    def get_latest_create_at(self):
        """ARVEお客さま情報最新作成日時取得

        Returns:
            date: 最新作成日時
        """
        return self.session.scalar(func.max(TArveCustomerInfo.created_at))
