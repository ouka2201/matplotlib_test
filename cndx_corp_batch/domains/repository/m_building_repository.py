from typing import Iterable

from cndx_corp_batch.common.entity.t_building_info_entity import TBuildingInfo
from sqlalchemy.orm import Session
from sqlalchemy import and_

from cndx_corp_batch.common.entity.m_building_entity import MBuilding


class MBuildingRepository:
    def __init__(self, session: Session):
        self.session = session

    def find_by_corpnumber(self, corporate_number: str, org_id: str):
        return (
            self.session.query(MBuilding)
            .filter(
                MBuilding.corporate_number == corporate_number,
                MBuilding.agreement_org == org_id,
                MBuilding.delete_flg.is_(False),
            )
            .all()
        )

    def find_by_conditions(self, *filters):
        query = (
            self.session.query(MBuilding)
            .join(
                TBuildingInfo,
                and_(
                    MBuilding.corporate_number == TBuildingInfo.corporate_number,
                    MBuilding.agreement_category == TBuildingInfo.agreement_category,
                    MBuilding.building_id == TBuildingInfo.building_id,
                )
            )
            .filter(*filters)
            .distinct()
        )

        return query.all()
