import { useLocation, useNavigate } from "@remix-run/react";
import { ColumnDef } from "@tanstack/react-table";
import { useCallback, useEffect, useMemo, useState } from "react";
import { z } from "zod";
import ErrorHint from "~/components/common/error-hint";
import MasterLayout from "~/components/layout/master-layout";
import { useSession } from "~/components/layout/session-provider";
import { AlertModal } from "~/components/modal/alert-modal";
import { PageableTable } from "~/components/screen/master/mgmg04/pageable-table-mgmg04";
import { HandoverConfirmationModal } from "~/components/screen/master/mgmg05/HandoverConfirmationModal";
import { Command } from "~/components/ui";
import { Button } from "~/components/ui/button";
import { CommandList } from "~/components/ui/command";
import { Input } from "~/components/ui/input";
import { Label } from "~/components/ui/label";
import { API_ENDPOINTS } from "~/constants/api-endpoints";
import { HANDOVER_TYPE_INDIVIDUAL } from "~/constants/handover";
import { getData } from "~/lib/fetch";
import { canRegisterHandover } from "~/lib/validations/mgmg03";
import type { HandoverState } from "~/types/screen/master/mgmg/mgmg05";

const handoverParamsSchema = z.object({
  handover_from_org_id: z.string(), handover_from_user_id: z.string(),
  handover_to_org_id: z.string(), handover_to_user_id: z.string(),
  handover_schedule_date: z.string(), report_data_flg: z.boolean(),
});
const companiesSchema = z.object({ manager_list: z.array(z.object({
  company_name: z.string(), corporate_number: z.string(), company_address: z.string(),
})) });
const scheduledSchema = z.object({ selected_company_list: z.array(z.string()) });
type Company = z.infer<typeof companiesSchema>["manager_list"][number];
type Filters = { company_name: string; corporate_number: string; company_address: string };
const emptyFilters: Filters = { company_name: "", corporate_number: "", company_address: "" };

export default function IndividualHandover() {
  const navigate = useNavigate();
  const { state } = useLocation();
  const { session } = useSession();
  const handover = useMemo(() => {
    const parsed = handoverParamsSchema.safeParse(state);
    return parsed.success ? parsed.data : null;
  }, [state]);
  const [filters, setFilters] = useState<Filters>(emptyFilters);
  const [criteria, setCriteria] = useState<Filters>(emptyFilters);
  const [autoSelectScheduled, setAutoSelectScheduled] = useState(true);
  const [companies, setCompanies] = useState<Company[]>([]);
  const [selected, setSelected] = useState<string[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState("");
  const [confirmInput, setConfirmInput] = useState<HandoverState | null>(null);
  const [cancelOpen, setCancelOpen] = useState(false);
  const previous = state as { fromManager?: unknown; toManager?: unknown;
    scheduleDate?: string; hasReportData?: boolean } | null;

  const load = useCallback(async (next: Filters, signal: AbortSignal) => {
    if (!handover || !session?.token) return;
    setIsLoading(true);
    setError("");
    try {
      const params = new URLSearchParams({ handover_from_user_id: handover.handover_from_user_id, ...next });
      const result: unknown = await getData(
        `${API_ENDPOINTS.CONTACT_PERSON.API_INDIVIDUAL_HANDOVER_SEARCH}?${params}`,
        { Authorization: `Bearer ${session.token}` }, { signal },
      );
      const list = companiesSchema.parse(result).manager_list;
      if (signal.aborted) return;
      if (!autoSelectScheduled) {
        setCompanies(list);
        return;
      }
      const scheduledParams = new URLSearchParams({
        handover_to_org_id: handover.handover_to_org_id,
        handover_to_user_id: handover.handover_to_user_id,
      });
      list.forEach(({ corporate_number: corporateNumber }) => scheduledParams.append("corp_number_list", corporateNumber));
      const scheduled: unknown = await getData(
        `${API_ENDPOINTS.CONTACT_PERSON.API_SELECT_SCHEDULED_COMPANY}?${scheduledParams}`,
        { Authorization: `Bearer ${session.token}` }, { signal },
      );
      if (signal.aborted) return;
      setCompanies(list);
      setSelected((current) => [...new Set([...current, ...scheduledSchema.parse(scheduled).selected_company_list])]);
    } catch (cause) {
      if (!signal.aborted) setError(cause instanceof Error ? cause.message : "企業検索に失敗しました。");
    } finally {
      if (!signal.aborted) setIsLoading(false);
    }
  }, [handover, session?.token, autoSelectScheduled]);

  useEffect(() => {
    const controller = new AbortController();
    void load(criteria, controller.signal);
    return () => controller.abort();
  }, [criteria, load]);

  const handleReset = () => {
    setFilters(emptyFilters);
    setCriteria({ ...emptyFilters });
    setCompanies([]);
    setSelected([]);
    // リセット後は再検索しても引継予定の企業を自動選択しない。
    setAutoSelectScheduled(false);
    setError("");
  };

  const allSelected = companies.length > 0 && companies.every((company) => selected.includes(company.corporate_number));
  const toggleAll = () => setSelected((current) => allSelected
    ? current.filter((number) => !companies.some((company) => company.corporate_number === number))
    : [...new Set([...current, ...companies.map((company) => company.corporate_number)])]);
  const toggle = (number: string) => setSelected((current) => current.includes(number)
    ? current.filter((item) => item !== number) : [...current, number]);
  let screenError = "";
  if (!canRegisterHandover(session?.authorityInfo)) {
    screenError = "個別引継を利用する権限がありません。";
  } else if (!handover) {
    screenError = "引継情報がありません。営業担当引継画面から開いてください。";
  }

  const columns: ColumnDef<Company>[]=[
    {
      accessorKey: "checkbox",
      id: "select",
      size: 10,
      enableResizing: true,
      header: ({table}) =>(
        <input
          type="checkbox"
          aria-label="すべて選択" 
          checked={allSelected} 
          onChange={toggleAll}
          />
      ),
      cell: ({row}) =>(
        <input
          type="checkbox" 
          aria-label={`${row.original.company_name}を選択`} 
          checked={selected.includes(row.original.corporate_number)}
          onChange={() => toggle(row.original.corporate_number)} 
          />
      ),
      enableSorting: false,
    },
    {
      accessorKey: "company_name",
      header:"お客さま名",
      enableResizing: true,
      size: 250,
    },
    {
      accessorKey: "corporate_number",
      header: "法人番号",
      enableResizing: true,
      size: 250,
    },
    {
      accessorKey: "company_address",
      header: "本社所在地",
      enableResizing: true,
      size: 250,
    }
  ]

  return <MasterLayout isEditing={canRegisterHandover(session?.authorityInfo)} breadcrumbItems={[
    { title: "営業担当引継", link: "/master/mgmg03" }, { title: "個別引継", link: "" },
  ]}>
    {screenError ? <ErrorHint message={screenError} /> : <div className="space-y-6 pb-8">
        <h1 className="text-xl font-semibold">個別引継</h1>
        <form onSubmit={(event) => {
          event.preventDefault(); setCriteria({ ...filters });
        }}>
          <div className="space-y-4 mb-10">
            <div className="flex flex-wrap gap-x-4 gap-y-4 items-end w-full">
              <div className="flex flex-col gap-1 flex-1 min-w-[200px]">
                <Label htmlFor="company-name" className="text-sm font-medium text-[#667085] w-fit">
                  お客さま名
                </Label>
                <div className="flex items-center relative w-full">
                  <svg 
                    xmlns="http://www.w3.org/2000/svg" 
                    width="24" 
                    height="24" 
                    viewBox="0 0 24 24" 
                    fill="none" 
                    stroke="currentColor" 
                    strokeWidth="2" 
                    strokeLinecap="round" 
                    strokeLinejoin="round" 
                    className="lucide lucide-search absolute left-3 top-1/2 -translate-y-1/2 h-4 w-fit opacity-50 pointer-events-none"
                  >
                    <circle cx="11" cy="11" r="8" />
                    <path d="m21 21-4.3-4.3" />
                  </svg>
                  <Input 
                    className="input-text-default-style pl-10 h-10"
                    id="company-name" 
                    maxLength={100}
                    value={filters.company_name} 
                    onChange={(event) => setFilters({ ...filters, company_name: event.target.value })} 
                    placeholder="xx株式会社"
                  />
                </div>
              </div>
              <div className="flex flex-col gap-1 flex-1 min-w-[200px]">
                <Label htmlFor="corporate_number" className="text-sm font-medium text-[#667085] w-fit">
                  法人番号
                </Label>
                <div className="flex items-center relative w-full">
                  <svg 
                    xmlns="http://www.w3.org/2000/svg" 
                    width="24" 
                    height="24" 
                    viewBox="0 0 24 24" 
                    fill="none" 
                    stroke="currentColor" 
                    strokeWidth="2" 
                    strokeLinecap="round" 
                    strokeLinejoin="round" 
                    className="lucide lucide-search absolute left-3 top-1/2 -translate-y-1/2 h-4 w-fit opacity-50 pointer-events-none"
                  >
                    <circle cx="11" cy="11" r="8" />
                    <path d="m21 21-4.3-4.3" />
                  </svg>
                  <Input 
                    className="input-text-default-style pl-10 h-10"
                    id="corporate_number" 
                    maxLength={13}
                    value={filters.corporate_number} 
                    onChange={(event) => setFilters({ ...filters, corporate_number: event.target.value })} 
                    placeholder="半角数字13桁"
                  />
                </div>
              </div>
              <div className="flex flex-col gap-1 flex-1 min-w-[200px]">
                <Label htmlFor="company_address" className="text-sm font-medium text-[#667085] w-fit">
                  本社所在地
                </Label>
                <div className="flex items-center relative w-full">
                  <svg 
                    xmlns="http://www.w3.org/2000/svg" 
                    width="24" 
                    height="24" 
                    viewBox="0 0 24 24" 
                    fill="none" 
                    stroke="currentColor" 
                    strokeWidth="2" 
                    strokeLinecap="round" 
                    strokeLinejoin="round" 
                    className="lucide lucide-search absolute left-3 top-1/2 -translate-y-1/2 h-4 w-fit opacity-50 pointer-events-none"
                  >
                    <circle cx="11" cy="11" r="8" />
                    <path d="m21 21-4.3-4.3" />
                  </svg>
                <Input 
                  className="input-text-default-style pl-10 h-10"
                  id="company_address" 
                  maxLength={120}
                  value={filters.company_address} 
                  onChange={(event) => setFilters({ ...filters, company_address: event.target.value })} 
                  placeholder="東京都xx区…"
                />
                </div>
              </div>
              <div className="flex items-end gap-2 flex-none">
                <Button 
                  type="submit" 
                  variant="second" 
                  disabled={isLoading} 
                  className="w-[100px]"
                >
                  検索
                </Button>
                <Button 
                  type="button" 
                  variant="third" 
                  className="w-[100px]" 
                  onClick={handleReset}
                >
                  リセット
                </Button>
              </div>
            </div>
          </div>
        </form>
        {error && <ErrorHint message={error} />}
        <Command>
          <CommandList>
            {isLoading ? (
              <div className="p-4 flex justify-center items-center text-gray-500 text-sm">
                <div className="w-5 h-5 border-2 border-gray-300 border-t-gray-500 rounded-full animate-spin mr-2" />
                読み込み中...
              </div>
            ) : (
              // データあり
              <PageableTable<Company, unknown>
                columns={columns}
                data={companies}
                totalCount={companies.length}
                pageCount={Math.ceil(companies.length / 10)}
                initailSort={[]}
                />
            )}
          </CommandList>
        </Command>
        <footer className="fixed bottom-0 left-[220px] right-0 bg-gray-700 p-4 text-white flex items-center justify-between">
            <div className="flex gap-2 ml-6">
              <Button variant="third" onClick={() => setCancelOpen(true)} >キャンセル</Button>
            </div>
            <div className="flex items-center gap-2 mr-6">
              <Button 
                variant="primary" 
                disabled={selected.length === 0 || isLoading} 
                onClick={() => setConfirmInput({
                handover_type: HANDOVER_TYPE_INDIVIDUAL,
                handover: { ...handover, corp_number_list: selected },
              })}>
                引継実施
              </Button>
          </div>
        </footer>
        {confirmInput && <HandoverConfirmationModal isOpen input={confirmInput}
          onClose={() => setConfirmInput(null)} onRegistered={() => navigate("/master/msmg01")} />}
        <AlertModal isOpen={cancelOpen} onClose={() => navigate("/master/mgmg03", { state: previous })}
          onConfirm={() => navigate("/master/msmg01")} isLoading={false} title="入力内容の確認"
          description="入力内容が破棄されます。よろしいですか？" cancelText="いいえ" continueText="はい" />
      </div>}
  </MasterLayout>;
}
