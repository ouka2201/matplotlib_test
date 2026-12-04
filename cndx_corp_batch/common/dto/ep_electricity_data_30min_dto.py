from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from cndx_corp_batch.common.entity.t_ep_electricity_data_30min_entity import (
    TEpElectricityData30min,
)
from cndx_corp_batch.common.time import get_current_time
from cndx_corp_batch.common.utils import get_sysuser


class EpElectricityData30minDto(BaseModel):
    """
    EPデータ参照基盤30分値レスポンスDTO
    """

    t01_kyo_ctn_tok_no: Optional[str] = Field(alias="T01_KYO_CTN_TOK_NO")
    t01_get_ymd: Optional[str] = Field(alias="T01_GET_YMD")
    t01_kskj_ksu: Optional[str] = Field(alias="T01_KSKJ_KSU")
    t01_fsij_ksu: Optional[str] = Field(alias="T01_FSIJ_KSU")
    t01_30t_syr01: Optional[str] = Field(alias="T01_30T_SYR01")
    t01_30t_syr02: Optional[str] = Field(alias="T01_30T_SYR02")
    t01_30t_syr03: Optional[str] = Field(alias="T01_30T_SYR03")
    t01_30t_syr04: Optional[str] = Field(alias="T01_30T_SYR04")
    t01_30t_syr05: Optional[str] = Field(alias="T01_30T_SYR05")
    t01_30t_syr06: Optional[str] = Field(alias="T01_30T_SYR06")
    t01_30t_syr07: Optional[str] = Field(alias="T01_30T_SYR07")
    t01_30t_syr08: Optional[str] = Field(alias="T01_30T_SYR08")
    t01_30t_syr09: Optional[str] = Field(alias="T01_30T_SYR09")
    t01_30t_syr10: Optional[str] = Field(alias="T01_30T_SYR10")
    t01_30t_syr11: Optional[str] = Field(alias="T01_30T_SYR11")
    t01_30t_syr12: Optional[str] = Field(alias="T01_30T_SYR12")
    t01_30t_syr13: Optional[str] = Field(alias="T01_30T_SYR13")
    t01_30t_syr14: Optional[str] = Field(alias="T01_30T_SYR14")
    t01_30t_syr15: Optional[str] = Field(alias="T01_30T_SYR15")
    t01_30t_syr16: Optional[str] = Field(alias="T01_30T_SYR16")
    t01_30t_syr17: Optional[str] = Field(alias="T01_30T_SYR17")
    t01_30t_syr18: Optional[str] = Field(alias="T01_30T_SYR18")
    t01_30t_syr19: Optional[str] = Field(alias="T01_30T_SYR19")
    t01_30t_syr20: Optional[str] = Field(alias="T01_30T_SYR20")
    t01_30t_syr21: Optional[str] = Field(alias="T01_30T_SYR21")
    t01_30t_syr22: Optional[str] = Field(alias="T01_30T_SYR22")
    t01_30t_syr23: Optional[str] = Field(alias="T01_30T_SYR23")
    t01_30t_syr24: Optional[str] = Field(alias="T01_30T_SYR24")
    t01_30t_syr25: Optional[str] = Field(alias="T01_30T_SYR25")
    t01_30t_syr26: Optional[str] = Field(alias="T01_30T_SYR26")
    t01_30t_syr27: Optional[str] = Field(alias="T01_30T_SYR27")
    t01_30t_syr28: Optional[str] = Field(alias="T01_30T_SYR28")
    t01_30t_syr29: Optional[str] = Field(alias="T01_30T_SYR29")
    t01_30t_syr30: Optional[str] = Field(alias="T01_30T_SYR30")
    t01_30t_syr31: Optional[str] = Field(alias="T01_30T_SYR31")
    t01_30t_syr32: Optional[str] = Field(alias="T01_30T_SYR32")
    t01_30t_syr33: Optional[str] = Field(alias="T01_30T_SYR33")
    t01_30t_syr34: Optional[str] = Field(alias="T01_30T_SYR34")
    t01_30t_syr35: Optional[str] = Field(alias="T01_30T_SYR35")
    t01_30t_syr36: Optional[str] = Field(alias="T01_30T_SYR36")
    t01_30t_syr37: Optional[str] = Field(alias="T01_30T_SYR37")
    t01_30t_syr38: Optional[str] = Field(alias="T01_30T_SYR38")
    t01_30t_syr39: Optional[str] = Field(alias="T01_30T_SYR39")
    t01_30t_syr40: Optional[str] = Field(alias="T01_30T_SYR40")
    t01_30t_syr41: Optional[str] = Field(alias="T01_30T_SYR41")
    t01_30t_syr42: Optional[str] = Field(alias="T01_30T_SYR42")
    t01_30t_syr43: Optional[str] = Field(alias="T01_30T_SYR43")
    t01_30t_syr44: Optional[str] = Field(alias="T01_30T_SYR44")
    t01_30t_syr45: Optional[str] = Field(alias="T01_30T_SYR45")
    t01_30t_syr46: Optional[str] = Field(alias="T01_30T_SYR46")
    t01_30t_syr47: Optional[str] = Field(alias="T01_30T_SYR47")
    t01_30t_syr48: Optional[str] = Field(alias="T01_30T_SYR48")

    model_config = {"from_attributes": True}

    def to_dict(self, current_time: datetime = None) -> TEpElectricityData30min:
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
