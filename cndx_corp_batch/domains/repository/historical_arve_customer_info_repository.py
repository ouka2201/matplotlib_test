from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from cndx_corp_batch.common.entity.t_historical_arve_customer_info_entity import (
    THistoricalArveCustomerInfo,
)


class THistoricalArveCustomerInfoRepository:
    """過去分ARVEお客さま情報リポジトリ"""

    def __init__(self, session: Session):
        """
        Parameters:
            session (Session): セッション
        """
        self.session = session

    def get_latest_acquisition_year_month(self):
        """過去分ARVEお客さま情報取得年月取得

        Returns:
            str: 取得年月(YYYYMM)
        """
        return self.session.scalar(
            func.max(THistoricalArveCustomerInfo.acquisition_year_month)
        )
