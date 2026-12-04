from sqlalchemy import func
from sqlalchemy.orm import Session

from cndx_corp_batch.common.entity.t_ep_contracted_power_entity import (
    TEpContractedPower,
)


class TEpContractedPowerRepository:
    """EPデータ参照基盤契約電力リポジトリ"""

    def __init__(self, session: Session):
        """
        Parameters:
            session (Session): セッション
        """
        self.session = session

    def get_latest_create_at(self):
        """EPデータ参照基盤契約電力最新作成日時取得

        Returns:
            date: 最新作成日時
        """
        return self.session.scalar(func.max(TEpContractedPower.created_at))
