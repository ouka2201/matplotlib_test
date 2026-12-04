import { ColumnDef } from "@tanstack/react-table";



// カスタムソート関数 (日本語)
const japaneseCollator = new Intl.Collator("ja", { numeric: true });


type ReportResponse = {
    file_name: string,
    file_id: string,
    syousapo_flg: boolean,
    user_org_name: string,
    sales_user_name:string,
    target_year_month:string,
    dialogOpen:boolean    
}

export const reportColumns=(handleFileClick:(fileId:string, fileName:string)=>Promise<void>): ColumnDef<ReportResponse>[] => [
  {
    accessorKey: "file_name",
    header: "ファイル名",
    enableResizing: true,    
    cell: ({ row }) => {
      const fileId=row.original.file_id;
      const fileName=row.original.file_name;

      return (
        <div
          className="textlink"
          role="button"
          tabIndex={0}
          onClick={()=>handleFileClick(fileId, fileName)}
          onKeyDown={(e) => {
            if (e.key === 'Enter' || e.key === ' ') {
              handleFileClick(fileId, fileName);
            }
          }}
        >
          {row.getValue("file_name")}   
        </div>
      );
    },
  },
  {
    accessorKey: "syousapo_flg",
    header: "省サポ",
    enableResizing: true,
    cell:({getValue})=>(getValue<boolean>()?"対象":""),
  },
  {
    accessorKey: "user_org_name",
    header: "担当組織",
    enableResizing: true,
  },
  {
    accessorKey: "sales_user_name",
    header: "顧客 所有者",
    enableResizing: true,
  },
  {
    accessorKey: "target_year_month",
    header: "作成対象年月",
    enableResizing: true,
    sortingFn: (rowA, rowB, columnId) => {
      const valueA = rowA.getValue<string>(columnId) || "";
      const valueB = rowB.getValue<string>(columnId) || "";
      return japaneseCollator.compare(valueA, valueB);
    },
    cell:({row})=>{
      const value = String(row.getValue("target_year_month"));
      return `${value.slice(0,4)}年${Number(value.slice(4,6))}月`
    }
  },

];
