import { createClient, type SupabaseClient } from "@supabase/supabase-js";

const STORAGE_KEY = "mis-store-supabase-config";

export interface SupabaseConfig {
  url: string;
  anonKey: string;
}

export interface Category {
  category_id: number;
  name: string;
  description: string | null;
}

export interface Product {
  product_id: number;
  category_id: number;
  sku: string;
  name: string;
  description: string | null;
  unit_price: number;
  stock_quantity: number;
  reorder_level: number;
  is_active: boolean;
}

export interface Customer {
  customer_id: number;
  full_name: string;
  phone: string;
  email: string | null;
  city: string | null;
}

export interface Employee {
  employee_id: number;
  employee_code: string;
  full_name: string;
  role: string;
  is_active: boolean;
}

export interface OrderSummaryRow {
  order_id: number;
  order_code: string;
  order_date: string;
  status: string;
  customer_name: string;
  employee_name: string;
  sku: string;
  product_name: string;
  category_name: string;
  quantity: number;
  unit_price: number;
  line_total: number;
}

export function loadConfig(): SupabaseConfig | null {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as SupabaseConfig;
    if (!parsed.url || !parsed.anonKey) return null;
    return parsed;
  } catch {
    return null;
  }
}

export function saveConfig(config: SupabaseConfig): void {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(config));
}

export function clearConfig(): void {
  localStorage.removeItem(STORAGE_KEY);
}

export function normalizeUrl(url: string): string {
  return url.trim().replace(/\/+$/, "");
}

export function buildClient(config: SupabaseConfig): SupabaseClient {
  return createClient(normalizeUrl(config.url), config.anonKey.trim(), {
    auth: { persistSession: false, autoRefreshToken: false },
  });
}

/** Tách thông báo lỗi từ Postgres/Supabase thành chuỗi tiếng Việt thân thiện */
export function describeError(error: unknown): string {
  const raw = error as { message?: string; code?: string; details?: string } | null;
  const code = raw?.code ?? "";
  const message = raw?.message ?? "Lỗi không xác định";

  if (code === "23505") {
    if (message.includes("uq_customers_phone")) return "Số điện thoại này đã tồn tại trong hệ thống.";
    if (message.includes("uq_customers_email")) return "Email này đã được đăng ký.";
    if (message.includes("uq_products_sku")) return "Mã SKU đã tồn tại. Vui lòng chọn mã khác.";
    return "Dữ liệu bị trùng với bản ghi đã có.";
  }
  if (code === "23514") return message;
  if (code === "23503") return message;
  if (code === "42501" || /permission denied/i.test(message)) {
    return "Không có quyền thực hiện thao tác này. Kiểm tra RLS policy và anon key.";
  }
  if (/failed to fetch|network|load failed/i.test(message)) {
    return "Không kết nối được Supabase. Kiểm tra URL, anon key và mạng.";
  }
  return message;
}

export function formatVnd(value: number): string {
  return new Intl.NumberFormat("vi-VN", { style: "currency", currency: "VND" }).format(value);
}

export function formatDateTime(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return date.toLocaleString("vi-VN", { dateStyle: "short", timeStyle: "short" });
}
