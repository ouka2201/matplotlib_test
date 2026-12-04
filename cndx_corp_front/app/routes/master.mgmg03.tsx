import { useLocation, useNavigate } from "@remix-run/react";
import { useState } from "react";
import ErrorHint from "~/components/common/error-hint";
import MasterLayout from "~/components/layout/master-layout";
import { useSession } from "~/components/layout/session-provider";
import { AlertModal } from "~/components/modal/alert-modal";
import { HandoverManagerSelector } from "~/components/screen/master/mgmg03/HandoverManagerSelector";
import { HandoverConfirmationModal } from "~/components/screen/master/mgmg05/HandoverConfirmationModal";
import { Button } from "~/components/ui/button";
import { Card, CardContent, CardTitle } from "~/components/ui/card";
import { Checkbox } from "~/components/ui/checkbox";
import { Input } from "~/components/ui/input";
import { Label } from "~/components/ui/label";
import { HANDOVER_TYPE_BULK } from "~/constants/handover";
import { Messages } from "~/constants/messages/message";
import type { HandoverManager } from "~/lib/validations/mgmg03";
import { canRegisterHandover, canTransferReportData, isFutureHandoverDate, isValidHandoverDate, verifyManagerBNK, verifyManagerREP, verifyManagerTCS } from "~/lib/validations/mgmg03";
import type { HandoverState } from "~/types/screen/master/mgmg/mgmg05";

export default function SalesHandover() {
  const navigate = useNavigate();
  const { state } = useLocation();
  const previous = state as { fromManager?: HandoverManager; toManager?: HandoverManager;
    scheduleDate?: string; hasReportData?: boolean } | null;
  const { session } = useSession();
  const [fromManager, setFromManager] = useState<HandoverManager | null>(previous?.fromManager ?? null);
  const [toManager, setToManager] = useState<HandoverManager | null>(previous?.toManager ?? null);
  const [scheduleDate, setScheduleDate] = useState(previous?.scheduleDate ?? "");
  const [hasReportData, setHasReportData] = useState(previous?.hasReportData ?? false);
  const [confirmationInput, setConfirmationInput] = useState<HandoverState | null>(null);
  const [isCancelOpen, setIsCancelOpen] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");
  const [managerMessage, setManagerMessage]=useState("");
  const [handoverDateMessage, setHandOverDateMessage]=useState("");
  const canTransferReports = canTransferReportData(fromManager?.org_id ?? "", toManager?.org_id ?? "");
  const canConfirm = Boolean(fromManager && toManager && scheduleDate.trim());

  const [touchedFields, setTouchedFields] = useState<{
    fromManager?: boolean;
    toManager?: boolean;
    scheduleDate?: boolean;
  }>({});
    
  const handleConfirm = () => {
    if (!fromManager || !toManager) return;
    // Validation
    if (!isValidHandoverDate(scheduleDate)) {
      setHandOverDateMessage(Messages.LMMGMGE0302);
      return;
    }
    // 整合性
    // 引継元・先組み合わせ
    if (fromManager.user_id === toManager.user_id && fromManager.org_id === toManager.org_id) {
      setManagerMessage("");
      setManagerMessage(Messages.LMMGMGE0301);
      return;
    }
    // ログインユーザーがEP管理者の場合
    if (session?.authorityInfo?.org_type_code === "01" && session?.authorityInfo?.role === "0") {
      if (fromManager.org_type_code === "02" || fromManager.org_type_code === "03") {
        if (!verifyManagerBNK(
          fromManager.org_id,
          toManager.org_id
        )) {
          setManagerMessage(Messages.LMMGMGE0308);
          return;
        }
      }
      else if (fromManager.org_type_code === "04") {
        if (!verifyManagerREP(
          fromManager.org_type_code,
          toManager.org_type_code
        )) {
          setManagerMessage(Messages.LMMGMGE0309);
          return;
        }
      }
      else if (fromManager.org_type_code === "05") {
        if (!verifyManagerTCS(
          fromManager.org_type_code,
          toManager.org_type_code
        )) {
          setManagerMessage(Messages.LMMGMGE0310);
          return;
        }
      }
      else if (fromManager.org_type_code === "01" || fromManager.org_type_code === "06") {
        setManagerMessage(Messages.LMMGMGE0311)
        return;
      }
      setManagerMessage("");
    }
    // 実施予定日
    if (!isFutureHandoverDate(scheduleDate)) {
      setHandOverDateMessage(Messages.LMMGMGE0303);
      return;
    }
    setManagerMessage("");
    setConfirmationInput({
      handover_type: HANDOVER_TYPE_BULK,
      handover: {
        handover_from_org_id: fromManager.org_id, handover_from_user_id: fromManager.user_id,
        handover_to_org_id: toManager.org_id, handover_to_user_id: toManager.user_id,
        handover_schedule_date: scheduleDate.replaceAll("/", ""),
        report_data_flg: canTransferReports && hasReportData,
      },
    });
  };

  const handleIndividual = () => {
    if (!fromManager || !toManager) return;
    // Validation
    if (!isValidHandoverDate(scheduleDate)) {
      setHandOverDateMessage(Messages.LMMGMGE0302);
      return;
    }
    // 整合性
    // 引継元・先組み合わせ
    if (fromManager.user_id === toManager.user_id && fromManager.org_id === toManager.org_id) {
      setManagerMessage(Messages.LMMGMGE0301);
      return;
    }
    // ログインユーザーがEP管理者の場合
    if (session?.authorityInfo?.org_type_code === "01" && session?.authorityInfo?.role === "0") {
      if (fromManager.org_type_code === "02" || fromManager.org_type_code === "03") {
        if (!verifyManagerBNK(
          fromManager.org_id,
          toManager.org_id
        )) {
          setManagerMessage(Messages.LMMGMGE0308);
          return;
        }
      }
      else if (fromManager.org_type_code === "04") {
        if (!verifyManagerREP(
          fromManager.org_type_code,
          toManager.org_type_code
        )) {
          setManagerMessage(Messages.LMMGMGE0309);
          return;
        }
      }
      else if (fromManager.org_type_code === "05") {
        if (!verifyManagerTCS(
          fromManager.org_type_code,
          toManager.org_type_code
        )) {
          setManagerMessage(Messages.LMMGMGE0310);
          return;
        }
      }
      else if (fromManager.org_type_code === "01" || fromManager.org_type_code === "06") {
        setManagerMessage(Messages.LMMGMGE0311)
        return;
      }
    }
    // 実施予定日
    if (!isFutureHandoverDate(scheduleDate)) {
      setHandOverDateMessage(Messages.LMMGMGE0303);
      return;
    }
    setManagerMessage("");
    navigate("/master/mgmg04", { state: {
      handover_from_org_id: fromManager.org_id, handover_from_user_id: fromManager.user_id,
      handover_to_org_id: toManager.org_id, handover_to_user_id: toManager.user_id,
      handover_schedule_date: scheduleDate.replaceAll("/", ""),
      report_data_flg: canTransferReports && hasReportData,
      fromManager, toManager, scheduleDate, hasReportData,
    } });
  };

  // 欄外押下時チェック
  const handleScheduleDateBlur = () => {
    setTouchedFields(prev => ({ ...prev, scheduleDate: true }));
    setHandOverDateMessage("");
    // validation
    if (!scheduleDate.trim()) {
      setHandOverDateMessage(Messages.LMMGMGW0302);
      return;
    } 
    if (!isValidHandoverDate(scheduleDate)) {
      setHandOverDateMessage(Messages.LMMGMGE0302);
      return;
    }
    // 整合性
    // 実施日
    if (!isFutureHandoverDate(scheduleDate)) {
      setHandOverDateMessage(Messages.LMMGMGE0303);
      return;
    }
  };

  return (
    <MasterLayout isEditing={canRegisterHandover(session?.authorityInfo)} breadcrumbItems={[
      { title: "営業担当登録・管理", link: "/master/msmg01" },
      { title: "営業担当引継", link: "" },
    ]}>
      {!canRegisterHandover(session?.authorityInfo) ? <ErrorHint message="営業担当引継を利用する権限がありません。" /> : (
        <div className="space-y-6 pb-8">
          {errorMessage && <ErrorHint message={errorMessage} />}
          <Card>
          <CardContent>
              <div className="grid gap-6 lg:grid-cols-2">
                <div className="space-y-6">
                  <HandoverManagerSelector
                    id="handover-from"
                    title="営業担当（引き継ぎ前）"
                    value={fromManager}
                    onChange={(value) => {
                      setFromManager(value);
                      setHasReportData(false);
                    }}
                    setManagerMessage={setManagerMessage}
                    managerMessage={managerMessage}
                    setErrorMessage={setErrorMessage}
                  />
                  <HandoverManagerSelector
                    id="handover-to"
                    title="営業担当（引き継ぎ後）"
                    value={toManager}
                    onChange={(value) => {
                      setToManager(value);
                      setHasReportData(false);
                    }}
                    setManagerMessage={setManagerMessage}
                    managerMessage={managerMessage}
                    setErrorMessage={setErrorMessage}
                  />
                </div>
                <div className="text-sm pt-6">
                  <div className="space-y-6">
                    <CardTitle>引継の詳細</CardTitle>
                    <div className="text-lg font-bold space-y-6 mt-6 text-gray-700">
                      実施日<span className="required-mark">必須</span>
                    </div>
                  </div>
                  <div className="mt-6">
                  <Input
                    id="handover-date"
                    placeholder="YYYY/MM/DD"
                    maxLength={10}
                    value={scheduleDate}
                    onChange={(event) => {
                      setScheduleDate(event.target.value);
                      if (event.target.value.trim()) {
                        setHandOverDateMessage("");
                      }
                    }}
                    onBlur={handleScheduleDateBlur}
                  />
                  </div>
                  {touchedFields.scheduleDate && handoverDateMessage && (
                    <div className="text-red-600 text-sm">{handoverDateMessage} </div>
                  )}
                  <div className="text-lg font-bold space-y-6 mt-6 text-gray-700">
                    過去データ引き継ぎ
                  </div>
                  <div className="flex items-center gap-2 mt-6">
                    <Checkbox
                      id="handover-reports"
                      disabled={!canTransferReports}
                      checked={canTransferReports && hasReportData}
                      onCheckedChange={(checked) =>
                        setHasReportData(checked === true)
                      }
                    />
                    <Label htmlFor="handover-reports"
                      className={canTransferReports ? '' : "disabled-label"}>
                      拠点・エネルギーデータ、レポートも引き継ぐ
                    </Label>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>
          <footer className="fixed bottom-0 left-[220px] right-0 bg-gray-700 p-4 text-white flex items-center justify-between">
            <div className="flex gap-2 ml-6">
              <Button variant="third" onClick={() => setIsCancelOpen(true)} >キャンセル</Button>
            </div>
            <div className="flex items-center gap-2 mr-6">
              <Button variant="primary" disabled={!canConfirm} onClick={handleIndividual}>個別引継</Button>
              <Button variant="primary" disabled={!canConfirm} onClick={handleConfirm}>一括引継</Button>
            </div>
          </footer>
          {confirmationInput && <HandoverConfirmationModal isOpen input={confirmationInput}
            onClose={() => setConfirmationInput(null)} onRegistered={() => navigate("/master/msmg01")} />}
          <AlertModal isOpen={isCancelOpen} onClose={() => setIsCancelOpen(false)}
            onConfirm={() => navigate("/master/msmg01")} loading={false} title="入力内容の確認"
            description="入力内容が破棄されます。よろしいですか？" cancelText="いいえ" continueText="はい" />
        </div>
      )}
    </MasterLayout>
  );
}
