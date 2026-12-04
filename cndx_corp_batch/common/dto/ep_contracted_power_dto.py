from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from cndx_corp_batch.common.entity.t_ep_contracted_power_entity import (
    TEpContractedPower,
)
from cndx_corp_batch.common.time import get_current_time
from cndx_corp_batch.common.utils import get_sysuser


class EpContractedPowerDto(BaseModel):
    """
    EPデータ参照基盤契約電力レスポンスDTO
    """

    qsqb_dcis2_spl_pt_spc_no: Optional[str] = Field(alias="QSQB_DCIS2_SPL_PT_SPC_NO")
    qsqb_dcis2_hvpw_ctrt: Optional[str] = Field(alias="QSQB_DCIS2_HVPW_CTRT")

    model_config = {"from_attributes": True, "coerce_numbers_to_str": True}

    def to_dict(self, current_time: datetime = None) -> TEpContractedPower:
        """
        DTOのデータをEntityに変換する。
        """

        data = self.model_dump()

        if current_time is None:
            current_time = get_current_time()

        data["created_by"] = get_sysuser()
        data["created_at"] = current_time.strftime("%Y/%m/%d %H:%M:%S")
        data["updated_by"] = ""
        data["updated_at"] = None

        return data
