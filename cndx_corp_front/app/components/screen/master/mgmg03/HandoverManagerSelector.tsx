import { Dialog } from "@radix-ui/react-dialog";
import { useEffect, useState } from "react";
import ErrorHint from "~/components/common/error-hint";
import { useSession } from "~/components/layout/session-provider";
import { Button } from "~/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "~/components/ui/card";
import { DialogContent, DialogTitle } from "~/components/ui/dialog";
import { Input } from "~/components/ui/input";
import { Label } from "~/components/ui/label";
import { API_ENDPOINTS } from "~/constants/api-endpoints";
import { Messages } from "~/constants/messages/message";
import { getData } from "~/lib/fetch";
import type { HandoverManager } from "~/lib/validations/mgmg03";
import { handoverSearchResponseSchema } from "~/lib/validations/mgmg03";

type HandoverManagerSelectorProps = {
  id: string;
  title: string;
  value: HandoverManager | null;
  onChange: (value: HandoverManager | null) => void;
  onManagerMessageChange?: (message: string) => void;
  setManagerMessage: (message: string) => void;
  managerMessage: string;
  setErrorMessage: (message: string) => void;
};

export function HandoverManagerSelector({ 
  id, 
  title, 
  value, 
  onChange, 
  onManagerMessageChange,
  setManagerMessage,
  managerMessage,
  setErrorMessage
}: HandoverManagerSelectorProps) {
  const { session } = useSession();
  const authority = session?.authorityInfo;
  const [query, setQuery] = useState(value?.email_address ?? "");
  const [isLoading, setIsLoading] = useState(false);
  // ポップアップのエラー
  const [emailRequiredMessage, setEmailRequiredMessage]=useState("");
  const [isDialogOpen, setIsDialogOpen] = useState(false);
  const [localTouched, setLocalTouched] = useState(false);
  
  useEffect(() => {
    onManagerMessageChange?.(managerMessage);
  }, [managerMessage, onManagerMessageChange]);

  const handleEmailBlur = async () => {
    setLocalTouched(true); 
    const email = query.trim();
    // メールアドレスが空欄の場合、メッセージ表示
    if (!email) {
      setManagerMessage("");
      setEmailRequiredMessage(Messages.LMMGMGW0301);
      onChange(null);
      return;
    }
    if (!authority || !session?.token) return;
    setIsLoading(true);
    setErrorMessage("");
    setEmailRequiredMessage("");
    try {
      const params = new URLSearchParams({
        org_id: authority.org_id,
        org_type_code: authority.org_type_code,
        user_role: authority.role,
        search_query: email,
        search_type: "email_address",
      });
      const response: unknown = await getData(
        `${API_ENDPOINTS.CONTACT_PERSON.API_CONTACT_PERSON_SEARCH}?${params.toString()}`,
        { Authorization: `Bearer ${session.token}` }
      );
      const parsed = handoverSearchResponseSchema.safeParse(response);
      if (!parsed.success) throw new Error("担当者検索の応答を確認できませんでした。");
      if (parsed.data.manager_list.length === 1) {
        // 完全一致または唯一の結果の場合、自動選択
        onChange(parsed.data.manager_list[0]);
      } else {
        // 結果なし
        onChange(null);
      }
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : "担当者検索に失敗しました。");
      onChange(null);
    } finally {
      setIsLoading(false);
    } 
  };
  const handleInputChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    setQuery(event.target.value);
    // 入力があればメッセージを消す
    if (event.target.value.trim()) {
      setEmailRequiredMessage("");
    }
  };
  return (
    <Card 
      style={{ 
        border: "none",
        boxShadow: "none",
     }}>
      <CardHeader><CardTitle>{title}</CardTitle></CardHeader>
      <CardContent className="space-y-4">
        <div className="text-sm text-gray-700">
          <Label htmlFor={`${id}-email`}>メールアドレス <span className="required-mark">必須</span></Label>
          <div className="flex gap-2">
            <Input
              id={`${id}-email`}
              value={query}
              onChange={handleInputChange}
              onBlur={handleEmailBlur}
              disabled={isLoading}
              placeholder="メールアドレスを入力"
            />
            <Dialog open={isDialogOpen} onOpenChange={setIsDialogOpen}>
              <Button 
                type="button" 
                variant="third" 
                onClick={() => {
                  setIsDialogOpen(true);
                }}
                style={{
                  color: "#0E9384",
                  borderColor:"#0E9384",
                  height:"2.25rem"
                }}
              >
                検索
              </Button>
              <ManagerSearchDialog 
                initialQuery={query} 
                onSelect={(manager) => {
                  setQuery(manager.email_address);
                  onChange(manager);
                  setErrorMessage("");
                  setManagerMessage(""),
                  setEmailRequiredMessage("");
                  setLocalTouched(true);
                  setIsDialogOpen(false);
                }} 
              />
            </Dialog>
          </div>
          <div>
              {(localTouched) && (managerMessage || emailRequiredMessage)&& (
                <p id={`${id}-error`} className="text-red-600 text-sm mt-1">
                  {managerMessage || emailRequiredMessage}
                </p>
              )}
          </div>
        </div>
        <div className="space-y-3">
          <div>
            <dt className="text-gray-700 text-xs mb-1">組織名</dt>
            <dd className="bg-gray-50 border border-gray-200 rounded-lg p-2 min-h-[2.25rem]">
              {value?.company_name || ""}
            </dd>
          </div>
          <div>
            <dt className="text-gray-700 text-xs mb-1">氏名</dt>
            <dd className="bg-gray-50 border border-gray-200 rounded-lg p-2 min-h-[2.25rem]">
              {value?.user_name || ""}
            </dd>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
type SearchCriteria = { query: string; type: "email_address" | "all" };
function ManagerSearchDialog({ initialQuery, onSelect }: {
  initialQuery: string;
  onSelect: (manager: HandoverManager) => void;
}) {
  const { session } = useSession();
  const authority = session?.authorityInfo;
  const [query, setQuery] = useState(initialQuery);
  const [searchType, setSearchType] = useState<SearchCriteria["type"]>("email_address");
  const [criteria, setCriteria] = useState<SearchCriteria | null>(null);
  const [managers, setManagers] = useState<HandoverManager[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [hasSearched, setHasSearched] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");
  
  useEffect(() => {
    if (initialQuery.trim()) {
      setQuery(initialQuery);
      setCriteria({ query: initialQuery.trim(), type: "email_address" });
    }
  }, [initialQuery]);

  useEffect(() => {
    if (!criteria || !authority || !session?.token) return;
    let isActive = true;
    const controller = new AbortController();
    setIsLoading(true);
    setErrorMessage("");
    setManagers([]);
    setHasSearched(false);
    
    const params = new URLSearchParams({
      org_id: authority.org_id,
      org_type_code: authority.org_type_code,
      user_role: authority.role,
      search_query: criteria.query,
      search_type: criteria.type,
    });
    
    void (async () => {
      try {
        const response: unknown = await getData(
          `${API_ENDPOINTS.CONTACT_PERSON.API_CONTACT_PERSON_SEARCH}?${params.toString()}`,
          { Authorization: `Bearer ${session.token}` },
          { signal: controller.signal },
        );
        const parsed = handoverSearchResponseSchema.safeParse(response);
        if (!parsed.success) throw new Error("担当者検索の応答を確認できませんでした。");
        
        const sorted = parsed.data.manager_list.sort((a, b) =>
          a.company_name.localeCompare(b.company_name, "ja") ||
          a.user_name.localeCompare(b.user_name, "ja") ||
          a.email_address.localeCompare(b.email_address, "ja"));
        
        if (isActive) {
          setManagers(sorted);
          setHasSearched(true);
        }
      } catch (error) {
        if (isActive) {
          setErrorMessage(error instanceof Error ? error.message : "担当者検索に失敗しました。");
          setHasSearched(true);
        }
      } finally {
        if (isActive) {
          setIsLoading(false);
        }
      } 
    })();
    
    return () => { isActive = false; controller.abort(); };
  }, [criteria, authority, session?.token, onSelect]);
  
  const handleSearch = (event: React.FormEvent) => {
    event.preventDefault();
    if (query.trim()) {
      setCriteria({ query: query.trim(), type: searchType });
    }
  };

  return (
    <DialogContent className="h-auto max-h-[80vh] w-[min(900px,95vw)] overflow-y-auto">
      <DialogTitle>営業担当の選択</DialogTitle>
      <form onSubmit={handleSearch} className="space-y-3">
        <div className="flex gap-2">
          <Input 
            id="manager-query" 
            value={query} 
            onChange={(event) => setQuery(event.target.value)} 
            placeholder="検索キーワードを入力"
          />
          <Button 
            type="submit"
            variant="third" 
            disabled={!query.trim() || isLoading}
            style={{
                  color: "#0E9384",
                  borderColor:"#0E9384",
                  height:"2.25rem"
                  }}
            >
            検索
          </Button>
        </div>
      </form>
      <fieldset className="flex gap-4">
        <legend className="sr-only">検索対象</legend>
        <label>検索</label>
        <label><input type="radio" name="search-type" checked={searchType === "email_address"}
          onChange={() => setSearchType("email_address")} /> メールアドレス</label>
        <label><input type="radio" name="search-type" checked={searchType === "all"}
          onChange={() => setSearchType("all")} /> すべての項目</label>
      </fieldset>
      {errorMessage && <ErrorHint message={errorMessage} />}
        <div className="mt-8 border rounded-md overflow-hidden">
          <table className="w-full caption-bottom text-sm">
            <thead className="sticky top-0 bg-background border-b">
              <tr>
                <th className="w-[10%] p-2 text-left">メールアドレス</th>
                <th className="w-[10%] p-2 text-left">組織名</th>
                <th className="w-[10%] p-2 text-left">氏名</th>
              </tr>
            </thead>
            <tbody>
              {managers.length > 0  && (
                managers.map((manager) => (
                  <tr key={`${manager.org_id}:${manager.user_id}`} className="border-b hover:bg-muted/50 h-10">
                    <td className="w-[10%] p-2">
                      <Button 
                        type="button" variant="link" 
                        className="h-auto whitespace-normal break-all text-left justify-start text-[#00897b] underline font-semibold cursor-pointer bg-transparent border-none p-0 w-full"
                        onClick={() => onSelect(manager)}
                      >
                        {manager.email_address}
                      </Button>
                    </td>
                    <td className="w-[10%] p-2">{manager.company_name}</td>
                    <td className="w-[10%] p-2">{manager.user_name}</td>
                  </tr>
                ))
              )}
              {hasSearched && managers.length===0 && (
                <tr>
                  <td colSpan={3} className="p-2 text-center">
                      {Messages.SEARCH_NONE}
                  </td>
                </tr>
              )
              }
            </tbody>
          </table>
        </div>
    </DialogContent>
  );
}
