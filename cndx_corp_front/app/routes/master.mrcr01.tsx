import { useEffect, useState } from "react";
import ErrorHint from "~/components/common/error-hint";
import MasterLayout from "~/components/layout/master-layout";
import { useSession } from "~/components/layout/session-provider";
import { reportColumns } from "~/components/screen/master/mrcr01/report-columns";
import ReportDialog from "~/components/screen/master/mrcr01/report-dialog";
import { SelectField } from "~/components/screen/master/mrcr01/select-field";
import { Button } from "~/components/ui/button";
import { Command, CommandList } from "~/components/ui/command";
import { PageableTable } from "~/components/ui/pageable-table";
import { toast } from "~/components/ui/use-toast";
import { Messages } from "~/constants/messages/message";
import { getData } from "~/lib/fetch";
import { Option } from "~/types/screen/energy-building/ebmg/ebmgType";


type ReportResponse = {
    file_name: string,
    file_id: string,
    syousapo_flg: boolean,
    user_org_name: string,
    sales_user_name:string,
    target_year_month:string,
    dialogOpen:boolean    
}

type SearchCondition=Record<string,string>

const breadcrumbItems = [
  { title: "レポート一括ダウンロード", link: "" },
];

// セッション情報を取得
export const useUserOrgInfo = ()=>{
  const {session}=useSession();

  if (!session || !session.authorityInfo){
    return {
      user_id: "",
      org_id: "",
      org_type_code: "",
      role: "",
    };
  }

  const {user_id, org_id, org_type_code, role} = session.authorityInfo;
  
  return{
    user_id: user_id ?? "",
    org_id: org_id ?? "",
    org_type_code: org_type_code ?? "",
    role: role ?? ""
  };
};

function App() {
  // エラーメッセージ
  const [errorMessage, setErrorMessage] = useState<string | string[]>("");
  
  // セッション情報取得
  const { org_id, org_type_code, role } = useUserOrgInfo() ?? {};
  const isSessionReady = org_type_code !== "" && role !== "";

  // 権限制御
  const hasAuthority =
    (org_type_code === "01" && role === "0") ||
    (org_type_code === "04" && role === "0");

  const isUnauthorized = isSessionReady && !hasAuthority;

  useEffect(()=>{
    if (org_type_code != "" && role !="" && 
      !(
        (org_type_code === "01" && role === "0") || 
        (org_type_code === "04" && role === "0")
      )
    ) {
        setErrorMessage("利用権限がありません。");
        return
      }
  }, [org_type_code, role])  

  // 最新対象年月を設定
  const [AdjustDate, setAdjustDate]=useState<string>();

  useEffect(()=>{
    const now=new Date();
    const day=now.getDate();
    let year=now.getFullYear();
    let month=now.getMonth()+1;

    if (day >=1 && day <=14){
      month -=3;
    } else{
      month -=2;
    }

    if (month <=0){
      month+=12;
      year-=1;
    }

    const formattedMonth=String(month).padStart(2,"0");
    const formattedDate=`${year}${formattedMonth}`

    setAdjustDate(formattedDate);
  },[]);

  
  
  // 見える化レポート進捗確認API実行
  const [message, setMessage] =useState("")
  const [latestTargetYearMonth, setLatestTargetYearMonth]=useState<String>("");
  useEffect(() => {
    if (isUnauthorized || !AdjustDate) return; 
    const fetchData = async ()=>{
      try{
        const url = `/api/report/power-report/creation_progress?latest_target_year_month=${AdjustDate}`;  
        const response = await getData(url); 
        
        const {
          target_year_month,
          target_customer_count,
          report_completed_count,
          report_success_count,
          report_created_at
        } = response;

        const formattedReportSuccessCount=report_success_count.toLocaleString();

        if (AdjustDate){
          setLatestTargetYearMonth(target_year_month)
          // EPの場合、メッセージとしてマッピング＆表示
          if (org_type_code=="01"){
            setMessage(Messages.LMMRCRI0101(report_created_at, formattedReportSuccessCount, target_customer_count))
          }
        }
      } catch (error) {
        setErrorMessage(`見える化レポート作成進捗取得に失敗しました。`);
      }
    };
    fetchData();
  },[org_type_code,AdjustDate]);

  // 作成対象年月プルダウン項目設定
  const [yearMonthOptions, setYearMonthOptions]=useState<Option[]>([]);
  useEffect(()=>{
    if (!latestTargetYearMonth) return;
    const yearStr=latestTargetYearMonth.substring(0,4);
    const monthStr=latestTargetYearMonth.substring(4,6);
    const startYear=parseInt(yearStr,10);
    const startMonth=parseInt(monthStr,10);

    const pastYearMonth=[];

    const date=new Date(startYear,startMonth -1,1);

    for (let i=0; i<=2*12; i++){
      const y=date.getFullYear();
      const m=date.getMonth()+1;
      const yStr=y.toString();
      const mStr=m.toString().padStart(2,"0");
      pastYearMonth.push({id:`${yStr}${mStr}`, name:`${yStr}年${mStr}月`});

      date.setMonth(date.getMonth()-1);
    }

    setYearMonthOptions(pastYearMonth);
  },[latestTargetYearMonth])

  // 担当組織取得API実行
  const [salesUserOptions, setSalesUserOptions]=useState<Option[]>([]);
  const [orgOptions, setOrgOptions]=useState<Option[]>([]);

  useEffect(() => {
    if (isUnauthorized) return;
    if (org_id && org_type_code){
      const fetchData = async ()=>{
        try{
          const url = `/api/report/power-report/org_list?org_id=${org_id}&org_type_code=${org_type_code}`;  
          const response = await getData(url); 
          
          const {sales_user_list, org_list}=response;

          // Options配列に変換
          setSalesUserOptions(
            sales_user_list.map((item)=>({
              id:item.sales_user_name, 
              name:item.sales_user_name
            }))
          );

          setOrgOptions(
            org_list.map((item)=>({
              id:item.org_id,
              name:item.org_name
            }))
          );
        } catch (error) {
          setErrorMessage(`プルダウン項目取得に失敗しました。`);
        }
      };
      fetchData();
    }
  },[org_id,org_type_code]);
  
  const selectFields = [
    {
      label: "担当組織", 
      name: "user_org_name", 
      Option: orgOptions,
      isDisabled: org_type_code==="04"
    },
    {
      label: "顧客 所有者", 
      name: "sales_user_name", 
      Option: salesUserOptions,
    },
    {
      label: "作成対象年月", 
      name: "target_year_month", 
      Option: yearMonthOptions,
    },
  ];

  // プルダウン選択
  const [selectedValues, setSelectedValues]=useState<SearchCondition>({});
  const handleSelectChange=(fieldName:string,value:string)=>{
    setSelectedValues(prev =>({
      ...prev,
      [fieldName]:value,
    }));
  };

  // 初期表示
  useEffect(()=>{
    if (isUnauthorized) return;
    const init=async()=>{
      if (yearMonthOptions.length===0) return;
      
      const latestMonth = yearMonthOptions[0].id;
      const initialCondition:SearchCondition={
        target_year_month:latestMonth,
      };

      if (org_type_code==="04" && org_id){
        initialCondition.user_org_name=org_id;
      }
      setSelectedValues(initialCondition);

      const paramsArray=[
        `target_year_month=${latestMonth}`,
        `org_id=${org_id}`,
        `org_type_code=${org_type_code}`
      ];

      const queryString=paramsArray.join("&");

      const response=await getData(`/api/report/power-report/contact_search?${queryString}`);

      setResults(response);
    };

    init();
  },[yearMonthOptions,org_id,org_type_code]);
  
  // リセット実行
  const handleReset = async () => {
    if (yearMonthOptions.length===0) return;
    
    const latestMonth = yearMonthOptions[0].id;
    const initialCondition:SearchCondition={
      target_year_month:latestMonth,
    };

    if (org_type_code==="04" && org_id){
      initialCondition.user_org_name=org_id;
    }
    setSelectedValues(initialCondition);

    const paramsArray=[
      `target_year_month=${latestMonth}`,
      `org_id=${org_id}`,
      `org_type_code=${org_type_code}`
    ];
    const queryString=paramsArray.join("&");
    
    const response=await getData(`/api/report/power-report/contact_search?${queryString}`);

    setResults(response);
  }
  
  // 検索API実行
  const handleSearch = async (searchCondition=selectedValues)=>{
    const paramsArray=[];

    // 初期表示
    if (searchCondition["target_year_month"]){
      paramsArray.push(
        `target_year_month=${searchCondition["target_year_month"]}`
      );
    }

    // REPの場合、担当組織に自社を表示し検索
    if (org_type_code=="04"){
      paramsArray.push(
        `user_org_id=${org_id}`
      );
    } 
    else if (selectedValues["user_org_name"]){
      paramsArray.push(`user_org_id=${selectedValues["user_org_name"]}`);
    }

    if (selectedValues["sales_user_name"]){
      paramsArray.push(`sales_user_name=${selectedValues["sales_user_name"]}`);
    }

    if (selectedValues["target_year_month"]){
      paramsArray.push(`target_year_month=${selectedValues["target_year_month"]}`);
    }

    paramsArray.push(`org_id=${org_id}`);
    paramsArray.push(`org_type_code=${org_type_code}`);
    
    const queryString=paramsArray.join("&");

    try{
      const url = `/api/report/power-report/contact_search?${queryString}`;
      const response = await getData(url);
      setResults(response);
      setIsLoading(false);
    } catch (error){
      setIsLoading(false);
    }
  };

  // 検索結果表示
  const [results, setResults]=useState<ReportResponse[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(false);

  // ダイアログ
  const [dialogOpen, setDialogOpen]=useState(false);

  // ダウンロード
  const handleFileClick = async (fileId:string, fileName:string)=>{
        try{
          const response=await getData(`/api/report/power-report/contact_download?file_id=${fileId}&file_name=${fileName}`);
          const blob = await response.blob();
  
          const url = window.URL.createObjectURL(blob);
          const link = document.createElement("a");
          link.href = url;
          link.setAttribute("download", fileName);
          document.body.appendChild(link);
          link.click();
          setDialogOpen(true);
            
        } catch {
          toast({
            title: "エラー",
            description: "ファイルのダウンロードに失敗しました。お手数ですが、しばらく時間をおいて再度ダウンロードしてください。",
            variant: "destructive",
            duration: 5000,
          });
        }
      };

  return (
    <MasterLayout breadcrumbItems={breadcrumbItems} isEditing={false}>
      {/* レポート作成完了メッセージ */}
      <div className="text-gray-700" style={{textAlign: "right"}}>
      {message}
      </div>
      {errorMessage && (
        <div className="w-4/5">
          <ErrorHint
            message={errorMessage}
            bodyClassName="py-4"
          />
        </div>
      )}
      {/* 権限がある場合のみ表示 */}
      {hasAuthority && (
        <>
          <section className="card">
            {/* 検索条件 */}
            <div className="space-y-4 mb-10">
              <div className="flex flex-wrap gap-x-4 gap-y-4 items-end w-full">
                {selectFields.map((item) => (
                  <div
                    key={item.name}
                    className={`flex flex-col gap-1 ${item.name === "target_year_month" ? "w-36 flex-none" : "flex-1 min-w-[200px]"}`}
                  >
                    <SelectField
                      label={item.label}
                      name={item.name}
                      options={item.Option}
                      value={selectedValues[item.name] || ""}
                      onChange={(e)=> handleSelectChange(item.name,e)}
                      {...item.Option.map((option)=>(
                        <option key={option.id} value={option.id}>
                          {option.name}
                        </option>
                      )
                      )}
                      placeholder="選択してください"
                      isDisabled={item.isDisabled}
                    />
                  </div>
                ))}
                <Button variant="second" size="second" onClick={handleSearch} className="w-[100px]">
                  検索
                </Button>
                <Button variant="third" size="third" onClick={handleReset} className="w-[100px]">
                  リセット
                </Button>
              </div>
            </div>
            <Command>
              <CommandList>
                {isLoading ? (
                  <div className="p-4 flex justify-center items-center text-gray-500 text-sm">
                    <div className="w-5 h-5 border-2 border-gray-300 border-t-gray-500 rounded-full animate-spin mr-2"></div>
                    読み込み中...
                  </div>
                ) : (
                  // データあり
                  <PageableTable<ReportResponse, unknown>
                    columns={reportColumns(handleFileClick)}
                    data={results}
                    totalCount={results.length}
                    pageCount={Math.ceil(results.length / 10)}
                    initailSort={[]}
                  />
                )}
              </CommandList>
            </Command>
          </section>
          <div>
            {dialogOpen && (
              <ReportDialog
                open={dialogOpen}
                size="sm"
                onOpenChange={(open) => setDialogOpen(open)}
                title="ダウンロード完了"
                description=""
              />
            )}
          </div>
        </>
      )}
    </MasterLayout>
  );
}

export default App;
