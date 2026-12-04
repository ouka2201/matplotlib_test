from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from cndx_corp_batch.common.time import get_current_time
from cndx_corp_batch.common.utils import get_sysuser


class ArveCustomerInfoResponseDto(BaseModel):
    """
    ARVEお客さま情報レスポンスDTO
    """

    cmn_supplypointspecificnum__c: Optional[str] = Field(
        alias="CMN_SupplyPointSpecificNum__c"
    )
    cmn_businesstype__c: Optional[str] = Field(alias="CMN_BusinessType__c")
    cmn_oldcustomernum__c: Optional[str] = Field(alias="CMN_OldCustomerNum__c")
    cmn_demandlocationaddress__c: Optional[str] = Field(
        alias="CMN_DemandLocationAddress__c"
    )
    cmn_linkedsourcecontractitem__c: Optional[str] = Field(
        alias="CMN_LinkedSourceContractItem__c"
    )
    cmn_contractenddate2__c: Optional[str] = Field(alias="CMN_ContractEndDate2__c")
    cmn_contractstatus__c: Optional[str] = Field(alias="CMN_ContractStatus__c")
    cmn_demandlocationfullname_ref__c: Optional[str] = Field(
        alias="CMN_DemandLocationFullName_Ref__c"
    )
    cmn_salescontactaccount__c: Optional[str] = Field(
        alias="CMN_SalesContactAccount__c"
    )
    cmn_user_performanceaccountabilityrep__c: Optional[str] = Field(
        alias="CMN_User_PerformanceAccountAbilityRep__c"
    )
    recordtypeid: Optional[str] = Field(alias="RecordTypeId")
    status__c: Optional[str] = Field(alias="Status__c")

    model_config = {"from_attributes": True, "coerce_numbers_to_str": True}

    def to_dict(self, current_time: datetime = None):
        """
        DTOのデータをEntityに変換する。
        """

        data = self.model_dump()

        if current_time is None:
            current_time = get_current_time()

        data["org_id"] = None
        data["user_org_name"] = self.cmn_user_performanceaccountabilityrep__c.split(
            "-"
        )[0]
        data["created_by"] = get_sysuser()
        data["created_at"] = current_time.strftime("%Y/%m/%d %H:%M:%S")
        data["updated_by"] = ""
        data["updated_at"] = None

        return data
