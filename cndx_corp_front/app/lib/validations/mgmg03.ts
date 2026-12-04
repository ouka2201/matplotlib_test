import { z } from "zod";
import type { SessionAuthorityInfo } from "~/components/layout/session-provider";

// API-04のレスポンス項目名に合わせる。
export const handoverManagerSchema = z.object({
  email_address: z.string().email(),
  company_name: z.string(),
  org_id: z.string().regex(/^[A-Z0-9]{1,20}$/),
  org_type_code: z.enum(["01", "02", "03", "04", "05", "06"]),
  user_name: z.string(),
  user_id: z.string().regex(/^[A-Z0-9]{1,8}$/),
});

export const handoverSearchResponseSchema = z.object({
  manager_list: z.array(handoverManagerSchema),
});

export type HandoverManager = z.infer<typeof handoverManagerSchema>;

// 権限チェック
export function canRegisterHandover(authority?: SessionAuthorityInfo): boolean {
  return (authority?.org_type_code === "01" && authority.role === "0") ||
    (authority?.org_type_code === "02" && authority.role === "9");
}

// 拠点・エネルギーデータ、レポートも引き継ぐ　チェック活性化
export function canTransferReportData(fromOrgId: string, toOrgId: string): boolean {
  return fromOrgId !== toOrgId && fromOrgId.startsWith("BNK") && toOrgId.startsWith("BNK");
}

// 日付形式をチェック（YYYY/MM/DD または YYYYMMDD）
export function isValidHandoverDate(value: string): boolean {
  const match = value.match(/^(\d{4})\/?(\d{2})\/?(\d{2})$/);
  if (!match) return false;
  return true;
}
// 整合性チェック
// 翌日以降か、無効な日付チェック
export function isFutureHandoverDate(value: string, today = new Date()): boolean {
  // 形式チェック
  const match = value.match(/^(\d{4})\/?(\d{2})\/?(\d{2})$/);
  if (!match) return false;
  const [, year, month, day] = match.map(v => v ? Number(v) : NaN);
  const date = new Date(year, month - 1, day);
  // 無効な日付をチェック（2月30日など）
  if (!(date.getFullYear() === year && 
        date.getMonth() === month - 1 &&
        date.getDate() === day)) {
    return false;
  }
  const startOfToday = new Date(today.getFullYear(), today.getMonth(), today.getDate());
  return date > startOfToday;
}

// 引継元、先の組み合わせ
export function verifyManagerBNK(fromOrgId: string, toOrgId: string): boolean {
  return fromOrgId.slice(0, 7) === toOrgId.slice(0, 7)
}

export function verifyManagerREP(
  fromOrgTypeCode: string,
  toOrgTypeCode: string,
): boolean {
  return fromOrgTypeCode === toOrgTypeCode
}

export function verifyManagerTCS(
  fromOrgTypeCode: string,
  toOrgTypeCode: string,
): boolean {
  return fromOrgTypeCode === toOrgTypeCode
}