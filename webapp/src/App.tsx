import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import type { FormEvent, ReactNode } from "react";
import type { SupabaseClient } from "@supabase/supabase-js";
import { toast } from "sonner";
import {
  AlertTriangle,
  CheckCircle2,
  Database,
  Loader2,
  PackagePlus,
  PlugZap,
  ReceiptText,
  RefreshCw,
  ShoppingCart,
  Trash2,
  Unplug,
  UserPlus,
} from "lucide-react";

import { Alert, AlertDescription } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Toaster } from "@/components/ui/sonner";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Textarea } from "@/components/ui/textarea";
import {
  buildClient,
  clearConfig,
  describeError,
  formatDateTime,
  formatVnd,
  loadConfig,
  normalizeUrl,
  saveConfig,
  type Category,
  type Customer,
  type Employee,
  type OrderSummaryRow,
  type Product,
  type SupabaseConfig,
} from "@/lib/supabase";

type ConnectionState = "disconnected" | "testing" | "connected";

interface OrderLineDraft {
  key: string;
  productId: string;
  quantity: string;
}

const STATUS_LABEL: Record<string, string> = {
  completed: "Hoàn tất",
  pending: "Chờ xử lý",
  cancelled: "Đã huỷ",
};

function newLine(): OrderLineDraft {
  const key =
    typeof crypto !== "undefined" && typeof crypto.randomUUID === "function"
      ? crypto.randomUUID()
      : `line-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
  return { key, productId: "", quantity: "1" };
}

export default function App() {
  // ---------------- Kết nối Supabase ----------------
  const [config, setConfig] = useState<SupabaseConfig | null>(() => loadConfig());
  const [client, setClient] = useState<SupabaseClient | null>(null);
  const [connState, setConnState] = useState<ConnectionState>("disconnected");
  const [urlInput, setUrlInput] = useState(config?.url ?? "");
  const [keyInput, setKeyInput] = useState(config?.anonKey ?? "");
  const [configError, setConfigError] = useState("");

  // ---------------- Dữ liệu danh mục ----------------
  const [categories, setCategories] = useState<Category[]>([]);
  const [products, setProducts] = useState<Product[]>([]);
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [orders, setOrders] = useState<OrderSummaryRow[]>([]);
  const [loadingMaster, setLoadingMaster] = useState(false);

  const loadMaster = useCallback(
    async (sb: SupabaseClient) => {
      setLoadingMaster(true);
      try {
        const [catRes, prodRes, custRes, empRes] = await Promise.all([
          sb.from("categories").select("category_id, name, description").order("name"),
          sb
            .from("products")
            .select(
              "product_id, category_id, sku, name, description, unit_price, stock_quantity, reorder_level, is_active",
            )
            .order("sku"),
          sb
            .from("customers")
            .select("customer_id, full_name, phone, email, city")
            .order("full_name"),
          sb
            .from("employees")
            .select("employee_id, employee_code, full_name, role, is_active")
            .order("employee_code"),
        ]);
        const firstError = catRes.error ?? prodRes.error ?? custRes.error ?? empRes.error;
        if (firstError) throw firstError;
        setCategories((catRes.data ?? []) as Category[]);
        setProducts((prodRes.data ?? []) as Product[]);
        setCustomers((custRes.data ?? []) as Customer[]);
        setEmployees((empRes.data ?? []) as Employee[]);
      } catch (err) {
        toast.error("Không tải được dữ liệu", { description: describeError(err) });
      } finally {
        setLoadingMaster(false);
      }
    },
    [],
  );

  const loadOrders = useCallback(async (sb: SupabaseClient) => {
    const { data, error } = await sb
      .from("v_order_summary")
      .select("*")
      .order("order_id", { ascending: false })
      .limit(80);
    if (error) {
      toast.error("Không tải được danh sách đơn", { description: describeError(error) });
      return;
    }
    setOrders((data ?? []) as OrderSummaryRow[]);
  }, []);

  const connect = useCallback(
    async (candidate: SupabaseConfig) => {
      const next = { url: normalizeUrl(candidate.url), anonKey: candidate.anonKey.trim() };
      const sb = buildClient(next);
      setConnState("testing");
      const { error } = await sb.from("categories").select("category_id").limit(1);
      if (error) {
        setConnState("disconnected");
        setClient(null);
        toast.error("Kết nối thất bại", { description: describeError(error) });
        return false;
      }
      saveConfig(next);
      setConfig(next);
      setClient(sb);
      setConnState("connected");
      toast.success("Đã kết nối Supabase");
      void loadMaster(sb);
      void loadOrders(sb);
      return true;
    },
    [loadMaster, loadOrders],
  );

  // Tự kết nối khi đã có cấu hình lưu trước đó
  const autoTried = useRef(false);
  useEffect(() => {
    if (autoTried.current || !config) return;
    autoTried.current = true;
    void connect(config);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const disconnect = () => {
    clearConfig();
    setConfig(null);
    setClient(null);
    setConnState("disconnected");
    setCategories([]);
    setProducts([]);
    setCustomers([]);
    setEmployees([]);
    setOrders([]);
    toast.message("Đã ngắt kết nối");
  };

  const handleConnect = async (event: FormEvent) => {
    event.preventDefault();
    setConfigError("");
    if (!urlInput.trim()) {
      setConfigError("Vui lòng nhập Project URL.");
      return;
    }
    if (!/^https?:\/\//.test(urlInput.trim())) {
      setConfigError("Project URL phải bắt đầu bằng https://");
      return;
    }
    if (!keyInput.trim()) {
      setConfigError("Vui lòng nhập anon key.");
      return;
    }
    await connect({ url: urlInput, anonKey: keyInput });
  };

  const refreshAll = async () => {
    if (!client) return;
    await Promise.all([loadMaster(client), loadOrders(client)]);
    toast.success("Đã làm mới dữ liệu");
  };

  return (
    <div className="min-h-screen bg-stone-50">
      <Toaster position="top-right" richColors closeButton />

      <header className="border-b bg-white">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-4 py-4">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-slate-900 text-white">
              <Database className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-lg font-semibold leading-tight">MIS Store — Nhập liệu</h1>
              <p className="text-xs text-slate-500">
                Ứng dụng ghi trực tiếp vào Supabase (PostgreSQL)
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <ConnectionBadge state={connState} />
            {connState === "connected" ? (
              <>
                <Button variant="outline" size="sm" onClick={refreshAll} disabled={loadingMaster}>
                  {loadingMaster ? (
                    <Loader2 className="h-4 w-4 animate-spin" />
                  ) : (
                    <RefreshCw className="h-4 w-4" />
                  )}
                  Làm mới
                </Button>
                <Button variant="ghost" size="sm" onClick={disconnect}>
                  <Unplug className="h-4 w-4" />
                  Ngắt kết nối
                </Button>
              </>
            ) : null}
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl space-y-6 px-4 py-6">
        {connState !== "connected" ? (
          <ConnectionPanel
            urlInput={urlInput}
            keyInput={keyInput}
            onUrlChange={setUrlInput}
            onKeyChange={setKeyInput}
            onSubmit={handleConnect}
            testing={connState === "testing"}
            error={configError}
          />
        ) : (
          <>
            <SummaryStrip
              orders={orders}
              products={products}
              customers={customers}
              employees={employees}
            />

            <Tabs defaultValue="order" className="space-y-4">
              <TabsList className="h-auto flex-wrap bg-slate-200/70 p-1">
                <TabsTrigger value="order" className="gap-2">
                  <ShoppingCart className="h-4 w-4" /> Tạo đơn hàng
                </TabsTrigger>
                <TabsTrigger value="customer" className="gap-2">
                  <UserPlus className="h-4 w-4" /> Khách hàng
                </TabsTrigger>
                <TabsTrigger value="product" className="gap-2">
                  <PackagePlus className="h-4 w-4" /> Sản phẩm
                </TabsTrigger>
                <TabsTrigger value="orders" className="gap-2">
                  <ReceiptText className="h-4 w-4" /> Đơn gần đây
                </TabsTrigger>
              </TabsList>

              <TabsContent value="order">
                <OrderTab
                  client={client!}
                  customers={customers}
                  employees={employees}
                  products={products}
                  onDone={() => void loadMaster(client!)}
                />
              </TabsContent>

              <TabsContent value="customer">
                <CustomerTab
                  client={client!}
                  onDone={() => void loadMaster(client!)}
                />
              </TabsContent>

              <TabsContent value="product">
                <ProductTab
                  client={client!}
                  categories={categories}
                  onDone={() => void loadMaster(client!)}
                />
              </TabsContent>

              <TabsContent value="orders">
                <OrdersTab orders={orders} onRefresh={() => void loadOrders(client!)} />
              </TabsContent>
            </Tabs>
          </>
        )}
      </main>
    </div>
  );
}

// =====================================================================
// Các khối giao diện con
// =====================================================================

function ConnectionBadge({ state }: { state: ConnectionState }) {
  if (state === "connected") {
    return (
      <Badge className="gap-1 bg-emerald-600 hover:bg-emerald-600">
        <CheckCircle2 className="h-3.5 w-3.5" /> Đã kết nối
      </Badge>
    );
  }
  if (state === "testing") {
    return (
      <Badge variant="secondary" className="gap-1">
        <Loader2 className="h-3.5 w-3.5 animate-spin" /> Đang kiểm tra
      </Badge>
    );
  }
  return (
    <Badge variant="outline" className="gap-1 text-slate-500">
      <AlertTriangle className="h-3.5 w-3.5" /> Chưa kết nối
    </Badge>
  );
}

function ConnectionPanel(props: {
  urlInput: string;
  keyInput: string;
  onUrlChange: (v: string) => void;
  onKeyChange: (v: string) => void;
  onSubmit: (e: FormEvent) => void;
  testing: boolean;
  error: string;
}) {
  return (
    <Card className="mx-auto max-w-2xl">
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <PlugZap className="h-5 w-5" /> Kết nối tới Supabase
        </CardTitle>
        <CardDescription>
          Nhập Project URL và khóa <code>anon public</code> trong Supabase Dashboard →
          Project Settings → API. Cấu hình được lưu trong trình duyệt của bạn.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <form onSubmit={props.onSubmit} className="space-y-4" noValidate>
          <div className="space-y-2">
            <Label htmlFor="sb-url">Project URL</Label>
            <Input
              id="sb-url"
              placeholder="https://xxxxxxxxxxxx.supabase.co"
              value={props.urlInput}
              onChange={(e) => props.onUrlChange(e.target.value)}
              autoComplete="off"
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="sb-key">Anon key</Label>
            <Textarea
              id="sb-key"
              placeholder="eyJhbGciOiJIUzI1NiIsInR5cCI6..."
              value={props.keyInput}
              onChange={(e) => props.onKeyChange(e.target.value)}
              rows={3}
              className="font-mono text-xs"
            />
          </div>
          {props.error ? (
            <Alert variant="destructive">
              <AlertDescription>{props.error}</AlertDescription>
            </Alert>
          ) : null}
          <Button type="submit" className="w-full" disabled={props.testing}>
            {props.testing ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" /> Đang kiểm tra kết nối…
              </>
            ) : (
              "Kết nối & kiểm tra"
            )}
          </Button>
          <p className="text-xs text-slate-500">
            Phải chạy file <code>supabase_schema_and_seed.sql</code> trước để các bảng và RPC
            tồn tại. Anon key chỉ là khóa công khai, dữ liệu được bảo vệ bằng RLS.
          </p>
        </form>
      </CardContent>
    </Card>
  );
}

function SummaryStrip(props: {
  orders: OrderSummaryRow[];
  products: Product[];
  customers: Customer[];
  employees: Employee[];
}) {
  const orderIds = useMemo(() => new Set(props.orders.map((r) => r.order_id)), [props.orders]);
  const lowStock = props.products.filter(
    (p) => p.is_active && p.stock_quantity <= p.reorder_level,
  );
  const items = [
    { label: "Đơn hàng (gần đây)", value: orderIds.size.toString() },
    { label: "Sản phẩm", value: props.products.length.toString() },
    { label: "Khách hàng", value: props.customers.length.toString() },
    { label: "Tồn kho thấp", value: lowStock.length.toString(), warn: lowStock.length > 0 },
  ];
  return (
    <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
      {items.map((item) => (
        <Card key={item.label}>
          <CardContent className="p-4">
            <p className="text-xs text-slate-500">{item.label}</p>
            <p
              className={
                "mt-1 text-2xl font-semibold tabular-nums " +
                (item.warn ? "text-amber-600" : "text-slate-900")
              }
            >
              {item.value}
            </p>
          </CardContent>
        </Card>
      ))}
    </div>
  );
}

// =====================================================================
// Tab 1 — Tạo đơn hàng
// =====================================================================

function OrderTab(props: {
  client: SupabaseClient;
  customers: Customer[];
  employees: Employee[];
  products: Product[];
  onDone: () => void;
}) {
  const { client, customers, employees, products, onDone } = props;

  const [customerId, setCustomerId] = useState("");
  const [employeeId, setEmployeeId] = useState("");
  const [lines, setLines] = useState<OrderLineDraft[]>([newLine()]);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [submitting, setSubmitting] = useState(false);
  const [lastOrder, setLastOrder] = useState<{ id: number; code: string } | null>(null);

  const productById = useMemo(() => {
    const map = new Map<number, Product>();
    products.forEach((p) => map.set(p.product_id, p));
    return map;
  }, [products]);

  const activeProducts = useMemo(() => products.filter((p) => p.is_active), [products]);

  const setLine = (key: string, patch: Partial<OrderLineDraft>) => {
    setLines((prev) => prev.map((l) => (l.key === key ? { ...l, ...patch } : l)));
  };

  const addLine = () => setLines((prev) => [...prev, newLine()]);
  const removeLine = (key: string) =>
    setLines((prev) => (prev.length > 1 ? prev.filter((l) => l.key !== key) : prev));

  const previewTotal = lines.reduce((sum, line) => {
    const product = productById.get(Number(line.productId));
    const qty = Number(line.quantity);
    if (!product || !Number.isFinite(qty) || qty <= 0) return sum;
    return sum + product.unit_price * qty;
  }, 0);

  const validate = (): { ok: boolean; items: { product_id: number; quantity: number }[] } => {
    const nextErrors: Record<string, string> = {};
    if (!customerId) nextErrors.customer = "Vui lòng chọn khách hàng.";
    if (!employeeId) nextErrors.employee = "Vui lòng chọn nhân viên bán hàng.";

    const seen = new Set<number>();
    const items: { product_id: number; quantity: number }[] = [];

    lines.forEach((line, index) => {
      const label = `Dòng ${index + 1}`;
      if (!line.productId) {
        nextErrors[`line-${line.key}`] = `${label}: chưa chọn sản phẩm.`;
        return;
      }
      const productId = Number(line.productId);
      if (seen.has(productId)) {
        nextErrors[`line-${line.key}`] = `${label}: sản phẩm bị trùng với dòng khác.`;
        return;
      }
      seen.add(productId);

      const product = productById.get(productId);
      if (!product) {
        nextErrors[`line-${line.key}`] = `${label}: sản phẩm không tồn tại.`;
        return;
      }
      if (!product.is_active) {
        nextErrors[`line-${line.key}`] = `${label}: sản phẩm đã ngừng kinh doanh.`;
        return;
      }
      if (!/^\d+$/.test(line.quantity.trim()) || Number(line.quantity) <= 0) {
        nextErrors[`line-${line.key}`] = `${label}: số lượng phải là số nguyên dương.`;
        return;
      }
      const qty = Number(line.quantity);
      if (qty > product.stock_quantity) {
        nextErrors[`line-${line.key}`] =
          `${label}: "${product.name}" chỉ còn ${product.stock_quantity} sản phẩm trong kho.`;
        return;
      }
      items.push({ product_id: productId, quantity: qty });
    });

    if (lines.length === 0) nextErrors.lines = "Đơn hàng phải có ít nhất một sản phẩm.";
    if (Object.keys(nextErrors).length === 0 && items.length !== lines.length) {
      nextErrors.lines = "Vui lòng sửa các dòng hàng đang báo lỗi.";
    }

    setErrors(nextErrors);
    return { ok: Object.keys(nextErrors).length === 0, items };
  };

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setLastOrder(null);
    const result = validate();
    if (!result.ok) {
      toast.error("Dữ liệu chưa hợp lệ", {
        description: "Kiểm tra các trường được đánh dấu đỏ bên dưới.",
      });
      return;
    }

    setSubmitting(true);
    try {
      // Ghi qua RPC: kiểm tra tồn kho + tạo đơn + trừ kho trong 1 transaction
      const { data, error } = await client.rpc("create_order", {
        p_customer_id: Number(customerId),
        p_employee_id: Number(employeeId),
        p_items: result.items,
      });
      if (error) throw error;

      const orderId = Number(data);
      const { data: orderRow } = await client
        .from("orders")
        .select("order_code")
        .eq("order_id", orderId)
        .maybeSingle();

      setLastOrder({ id: orderId, code: orderRow?.order_code ?? `#${orderId}` });
      toast.success(`Đã tạo đơn ${orderRow?.order_code ?? `#${orderId}`}`, {
        description: "Tồn kho đã được trừ tự động trong cùng giao dịch.",
      });
      setLines([newLine()]);
      setErrors({});
      onDone();
    } catch (err) {
      toast.error("Không thể tạo đơn hàng", { description: describeError(err) });
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <ShoppingCart className="h-5 w-5" /> Tạo đơn hàng
        </CardTitle>
        <CardDescription>
          Gọi RPC <code>create_order</code>: tạo đơn, ghi chi tiết, trừ tồn kho và ghi nhật ký
          kho trong một giao dịch. Nếu thiếu hàng, toàn bộ đơn bị huỷ.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <form onSubmit={submit} className="space-y-5" noValidate>
          {lastOrder ? (
            <Alert className="border-emerald-200 bg-emerald-50 text-emerald-800">
              <CheckCircle2 className="h-4 w-4" />
              <AlertDescription>
                Đơn <strong>{lastOrder.code}</strong> (ID {lastOrder.id}) đã được ghi vào
                Supabase.
              </AlertDescription>
            </Alert>
          ) : null}

          <div className="grid gap-4 md:grid-cols-2">
            <div className="space-y-2">
              <Label htmlFor="order-customer">Khách hàng</Label>
              <Select value={customerId} onValueChange={setCustomerId}>
                <SelectTrigger id="order-customer" aria-invalid={Boolean(errors.customer)}>
                  <SelectValue placeholder="Chọn khách hàng" />
                </SelectTrigger>
                <SelectContent>
                  {customers.map((c) => (
                    <SelectItem key={c.customer_id} value={String(c.customer_id)}>
                      {c.full_name} — {c.phone}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              {errors.customer ? <FieldError>{errors.customer}</FieldError> : null}
            </div>

            <div className="space-y-2">
              <Label htmlFor="order-employee">Nhân viên bán hàng</Label>
              <Select value={employeeId} onValueChange={setEmployeeId}>
                <SelectTrigger id="order-employee" aria-invalid={Boolean(errors.employee)}>
                  <SelectValue placeholder="Chọn nhân viên" />
                </SelectTrigger>
                <SelectContent>
                  {employees
                    .filter((e) => e.is_active)
                    .map((e) => (
                      <SelectItem key={e.employee_id} value={String(e.employee_id)}>
                        {e.employee_code} — {e.full_name}
                      </SelectItem>
                    ))}
                </SelectContent>
              </Select>
              {errors.employee ? <FieldError>{errors.employee}</FieldError> : null}
            </div>
          </div>

          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <Label>Dòng sản phẩm</Label>
              <Button type="button" variant="outline" size="sm" onClick={addLine}>
                + Thêm dòng
              </Button>
            </div>

            <div className="space-y-2">
              {lines.map((line, index) => {
                const product = productById.get(Number(line.productId));
                const qty = Number(line.quantity);
                const lineError = errors[`line-${line.key}`];
                const lineTotal =
                  product && Number.isFinite(qty) && qty > 0
                    ? product.unit_price * qty
                    : 0;
                return (
                  <div
                    key={line.key}
                    className={
                      "rounded-lg border p-3 " +
                      (lineError ? "border-red-300 bg-red-50/50" : "border-slate-200 bg-white")
                    }
                  >
                    <div className="grid gap-3 md:grid-cols-[1fr_140px_160px_auto] md:items-end">
                      <div className="space-y-1">
                        <Label htmlFor={`prod-${line.key}`} className="text-xs text-slate-500">
                          Sản phẩm #{index + 1}
                        </Label>
                        <Select
                          value={line.productId}
                          onValueChange={(value) => setLine(line.key, { productId: value })}
                        >
                          <SelectTrigger id={`prod-${line.key}`}>
                            <SelectValue placeholder="Chọn sản phẩm" />
                          </SelectTrigger>
                          <SelectContent>
                            {activeProducts.map((p) => (
                              <SelectItem
                                key={p.product_id}
                                value={String(p.product_id)}
                                disabled={p.stock_quantity <= 0}
                              >
                                {p.sku} — {p.name} ({formatVnd(p.unit_price)}) · tồn {p.stock_quantity}
                              </SelectItem>
                            ))}
                          </SelectContent>
                        </Select>
                      </div>

                      <div className="space-y-1">
                        <Label htmlFor={`qty-${line.key}`} className="text-xs text-slate-500">
                          Số lượng
                        </Label>
                        <Input
                          id={`qty-${line.key}`}
                          type="number"
                          min={1}
                          max={product?.stock_quantity ?? undefined}
                          step={1}
                          value={line.quantity}
                          onChange={(e) => setLine(line.key, { quantity: e.target.value })}
                          className="tabular-nums"
                        />
                      </div>

                      <div className="space-y-1">
                        <Label className="text-xs text-slate-500">Thành tiền</Label>
                        <div className="flex h-9 items-center rounded-md border border-dashed bg-slate-50 px-3 text-sm tabular-nums">
                          {formatVnd(lineTotal)}
                        </div>
                      </div>

                      <div className="flex items-center gap-2">
                        {product ? (
                          <span
                            className={
                              "hidden text-xs md:inline " +
                              (qty > product.stock_quantity
                                ? "text-red-600"
                                : "text-slate-500")
                            }
                          >
                            Tồn: {product.stock_quantity}
                          </span>
                        ) : null}
                        <Button
                          type="button"
                          variant="ghost"
                          size="icon"
                          onClick={() => removeLine(line.key)}
                          disabled={lines.length === 1}
                          aria-label={`Xoá dòng ${index + 1}`}
                        >
                          <Trash2 className="h-4 w-4" />
                        </Button>
                      </div>
                    </div>
                    {lineError ? (
                      <p className="mt-2 text-sm text-red-600">{lineError}</p>
                    ) : null}
                  </div>
                );
              })}
            </div>
            {errors.lines ? <FieldError>{errors.lines}</FieldError> : null}
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3 border-t pt-4">
            <div>
              <p className="text-xs text-slate-500">Tổng tiền tạm tính</p>
              <p className="text-2xl font-semibold tabular-nums">{formatVnd(previewTotal)}</p>
            </div>
            <Button type="submit" size="lg" disabled={submitting}>
              {submitting ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" /> Đang ghi đơn…
                </>
              ) : (
                "Lưu đơn hàng"
              )}
            </Button>
          </div>
        </form>
      </CardContent>
    </Card>
  );
}

// =====================================================================
// Tab 2 — Khách hàng
// =====================================================================

function CustomerTab(props: { client: SupabaseClient; onDone: () => void }) {
  const { client, onDone } = props;
  const [fullName, setFullName] = useState("");
  const [phone, setPhone] = useState("");
  const [email, setEmail] = useState("");
  const [city, setCity] = useState("");
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [submitting, setSubmitting] = useState(false);

  const validate = () => {
    const next: Record<string, string> = {};
    if (!fullName.trim()) next.fullName = "Vui lòng nhập họ tên.";
    else if (fullName.trim().length < 2) next.fullName = "Họ tên quá ngắn.";

    if (!phone.trim()) next.phone = "Vui lòng nhập số điện thoại.";
    else if (!/^0\d{9}$/.test(phone.trim()))
      next.phone = "Số điện thoại phải gồm 10 chữ số và bắt đầu bằng 0.";

    if (email.trim() && !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email.trim()))
      next.email = "Email không đúng định dạng.";

    if (city.trim().length > 100) next.city = "Tên thành phố quá dài.";

    setErrors(next);
    return Object.keys(next).length === 0;
  };

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    if (!validate()) return;
    setSubmitting(true);
    try {
      const { error } = await client.from("customers").insert({
        full_name: fullName.trim(),
        phone: phone.trim(),
        email: email.trim() || null,
        city: city.trim() || null,
      });
      if (error) throw error;
      toast.success("Đã thêm khách hàng", { description: `${fullName.trim()} — ${phone.trim()}` });
      setFullName("");
      setPhone("");
      setEmail("");
      setCity("");
      setErrors({});
      onDone();
    } catch (err) {
      toast.error("Không thể thêm khách hàng", { description: describeError(err) });
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <UserPlus className="h-5 w-5" /> Thêm khách hàng
        </CardTitle>
        <CardDescription>
          Ghi trực tiếp vào bảng <code>customers</code>. Số điện thoại và email là duy nhất.
        </CardDescription>
      </CardHeader>
      <CardContent className="max-w-xl">
        <form onSubmit={submit} className="space-y-4" noValidate>
          <div className="space-y-2">
            <Label htmlFor="cust-name">Họ và tên *</Label>
            <Input
              id="cust-name"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              aria-invalid={Boolean(errors.fullName)}
            />
            {errors.fullName ? <FieldError>{errors.fullName}</FieldError> : null}
          </div>

          <div className="space-y-2">
            <Label htmlFor="cust-phone">Số điện thoại *</Label>
            <Input
              id="cust-phone"
              inputMode="numeric"
              maxLength={10}
              placeholder="09xxxxxxxx"
              value={phone}
              onChange={(e) => setPhone(e.target.value.replace(/\D/g, ""))}
              aria-invalid={Boolean(errors.phone)}
            />
            {errors.phone ? <FieldError>{errors.phone}</FieldError> : null}
          </div>

          <div className="space-y-2">
            <Label htmlFor="cust-email">Email</Label>
            <Input
              id="cust-email"
              type="email"
              placeholder="ten@example.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              aria-invalid={Boolean(errors.email)}
            />
            {errors.email ? <FieldError>{errors.email}</FieldError> : null}
          </div>

          <div className="space-y-2">
            <Label htmlFor="cust-city">Thành phố</Label>
            <Input id="cust-city" value={city} onChange={(e) => setCity(e.target.value)} />
          </div>

          <Button type="submit" disabled={submitting}>
            {submitting ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" /> Đang lưu…
              </>
            ) : (
              "Thêm khách hàng"
            )}
          </Button>
        </form>
      </CardContent>
    </Card>
  );
}

// =====================================================================
// Tab 3 — Sản phẩm
// =====================================================================

function ProductTab(props: {
  client: SupabaseClient;
  categories: Category[];
  onDone: () => void;
}) {
  const { client, categories, onDone } = props;
  const [sku, setSku] = useState("");
  const [name, setName] = useState("");
  const [categoryId, setCategoryId] = useState("");
  const [price, setPrice] = useState("");
  const [initialStock, setInitialStock] = useState("");
  const [reorderLevel, setReorderLevel] = useState("10");
  const [description, setDescription] = useState("");
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [submitting, setSubmitting] = useState(false);

  const validate = () => {
    const next: Record<string, string> = {};
    if (!sku.trim()) next.sku = "Vui lòng nhập mã SKU.";
    else if (!/^[A-Za-z0-9_-]{2,20}$/.test(sku.trim()))
      next.sku = "SKU gồm 2–20 ký tự chữ, số, gạch dưới hoặc gạch ngang.";

    if (!name.trim()) next.name = "Vui lòng nhập tên sản phẩm.";
    if (!categoryId) next.categoryId = "Vui lòng chọn danh mục.";

    const priceNum = Number(price);
    if (!price.trim() || !Number.isFinite(priceNum) || priceNum <= 0)
      next.price = "Đơn giá phải là số dương.";

    const stockNum = Number(initialStock);
    if (
      !initialStock.trim() ||
      !/^\d+$/.test(initialStock.trim()) ||
      !Number.isFinite(stockNum) ||
      stockNum < 0
    ) {
      next.initialStock = "Tồn kho ban đầu phải là số nguyên không âm.";
    }

    const reorderNum = Number(reorderLevel);
    if (!/^\d+$/.test(reorderLevel.trim()) || !Number.isFinite(reorderNum) || reorderNum < 0)
      next.reorderLevel = "Ngưỡng cảnh báo phải là số nguyên không âm.";

    setErrors(next);
    return Object.keys(next).length === 0;
  };

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    if (!validate()) return;
    setSubmitting(true);
    try {
      // Ghi qua RPC: tạo sản phẩm + tồn kho ban đầu + log import trong 1 transaction
      const { data, error } = await client.rpc("create_product", {
        p_category_id: Number(categoryId),
        p_sku: sku.trim(),
        p_name: name.trim(),
        p_description: description.trim() || null,
        p_unit_price: Number(price),
        p_reorder_level: Number(reorderLevel),
        p_initial_stock: Number(initialStock),
      });
      if (error) throw error;
      toast.success("Đã thêm sản phẩm", {
        description: `Mã sản phẩm ${data} — đã ghi nhật ký nhập kho ${Number(initialStock)}.`,
      });
      setSku("");
      setName("");
      setCategoryId("");
      setPrice("");
      setInitialStock("");
      setReorderLevel("10");
      setDescription("");
      setErrors({});
      onDone();
    } catch (err) {
      toast.error("Không thể thêm sản phẩm", { description: describeError(err) });
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <PackagePlus className="h-5 w-5" /> Thêm sản phẩm
        </CardTitle>
        <CardDescription>
          Gọi RPC <code>create_product</code>: tạo sản phẩm, ghi tồn kho ban đầu và nhật ký
          <code> inventory_logs</code> (loại <code>import</code>) trong cùng giao dịch.
        </CardDescription>
      </CardHeader>
      <CardContent className="max-w-2xl">
        <form onSubmit={submit} className="grid gap-4 md:grid-cols-2" noValidate>
          <div className="space-y-2">
            <Label htmlFor="prod-sku">Mã SKU *</Label>
            <Input
              id="prod-sku"
              placeholder="VD: AT004"
              value={sku}
              onChange={(e) => setSku(e.target.value.toUpperCase())}
              aria-invalid={Boolean(errors.sku)}
              className="font-mono"
            />
            {errors.sku ? <FieldError>{errors.sku}</FieldError> : null}
          </div>

          <div className="space-y-2">
            <Label htmlFor="prod-category">Danh mục *</Label>
            <Select value={categoryId} onValueChange={setCategoryId}>
              <SelectTrigger id="prod-category" aria-invalid={Boolean(errors.categoryId)}>
                <SelectValue placeholder="Chọn danh mục" />
              </SelectTrigger>
              <SelectContent>
                {categories.map((c) => (
                  <SelectItem key={c.category_id} value={String(c.category_id)}>
                    {c.name}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            {errors.categoryId ? <FieldError>{errors.categoryId}</FieldError> : null}
          </div>

          <div className="space-y-2 md:col-span-2">
            <Label htmlFor="prod-name">Tên sản phẩm *</Label>
            <Input
              id="prod-name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              aria-invalid={Boolean(errors.name)}
            />
            {errors.name ? <FieldError>{errors.name}</FieldError> : null}
          </div>

          <div className="space-y-2">
            <Label htmlFor="prod-price">Đơn giá (VND) *</Label>
            <Input
              id="prod-price"
              type="number"
              min={1}
              step={1000}
              value={price}
              onChange={(e) => setPrice(e.target.value)}
              aria-invalid={Boolean(errors.price)}
              className="tabular-nums"
            />
            {errors.price ? <FieldError>{errors.price}</FieldError> : null}
          </div>

          <div className="space-y-2">
            <Label htmlFor="prod-stock">Tồn kho ban đầu *</Label>
            <Input
              id="prod-stock"
              type="number"
              min={0}
              step={1}
              value={initialStock}
              onChange={(e) => setInitialStock(e.target.value)}
              aria-invalid={Boolean(errors.initialStock)}
              className="tabular-nums"
            />
            {errors.initialStock ? <FieldError>{errors.initialStock}</FieldError> : null}
          </div>

          <div className="space-y-2">
            <Label htmlFor="prod-reorder">Ngưỡng cảnh báo tồn thấp</Label>
            <Input
              id="prod-reorder"
              type="number"
              min={0}
              step={1}
              value={reorderLevel}
              onChange={(e) => setReorderLevel(e.target.value)}
              aria-invalid={Boolean(errors.reorderLevel)}
              className="tabular-nums"
            />
            {errors.reorderLevel ? <FieldError>{errors.reorderLevel}</FieldError> : null}
          </div>

          <div className="space-y-2 md:col-span-2">
            <Label htmlFor="prod-desc">Mô tả</Label>
            <Textarea
              id="prod-desc"
              rows={2}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
            />
          </div>

          <div className="md:col-span-2">
            <Button type="submit" disabled={submitting}>
              {submitting ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" /> Đang lưu…
                </>
              ) : (
                "Thêm sản phẩm"
              )}
            </Button>
          </div>
        </form>
      </CardContent>
    </Card>
  );
}

// =====================================================================
// Tab 4 — Danh sách đơn gần đây
// =====================================================================

function OrdersTab(props: { orders: OrderSummaryRow[]; onRefresh: () => void }) {
  const { orders, onRefresh } = props;

  // Gom các dòng chi tiết thành 1 dòng/đơn để dễ đọc
  const grouped = useMemo(() => {
    const map = new Map<
      number,
      {
        order_id: number;
        order_code: string;
        order_date: string;
        status: string;
        customer_name: string;
        employee_name: string;
        items: string[];
        total: number;
      }
    >();
    orders.forEach((row) => {
      const current = map.get(row.order_id);
      const itemText = `${row.product_name} ×${row.quantity}`;
      if (!current) {
        map.set(row.order_id, {
          order_id: row.order_id,
          order_code: row.order_code,
          order_date: row.order_date,
          status: row.status,
          customer_name: row.customer_name,
          employee_name: row.employee_name,
          items: [itemText],
          total: row.line_total,
        });
      } else {
        current.items.push(itemText);
        current.total += row.line_total;
      }
    });
    return Array.from(map.values());
  }, [orders]);

  return (
    <Card>
      <CardHeader className="flex-row items-center justify-between space-y-0">
        <div>
          <CardTitle className="flex items-center gap-2">
            <ReceiptText className="h-5 w-5" /> Đơn hàng gần đây
          </CardTitle>
          <CardDescription>
            Nguồn: view <code>v_order_summary</code> — tối đa 80 dòng chi tiết mới nhất.
          </CardDescription>
        </div>
        <Button variant="outline" size="sm" onClick={onRefresh}>
          <RefreshCw className="h-4 w-4" /> Tải lại
        </Button>
      </CardHeader>
      <CardContent>
        {grouped.length === 0 ? (
          <p className="py-8 text-center text-sm text-slate-500">Chưa có đơn hàng nào.</p>
        ) : (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Mã đơn</TableHead>
                <TableHead>Thời gian</TableHead>
                <TableHead>Khách hàng</TableHead>
                <TableHead>Nhân viên</TableHead>
                <TableHead>Sản phẩm</TableHead>
                <TableHead className="text-right">Tổng tiền</TableHead>
                <TableHead>Trạng thái</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {grouped.map((order) => (
                <TableRow key={order.order_id}>
                  <TableCell className="font-mono text-xs">{order.order_code}</TableCell>
                  <TableCell className="whitespace-nowrap text-xs text-slate-600">
                    {formatDateTime(order.order_date)}
                  </TableCell>
                  <TableCell className="text-sm">{order.customer_name}</TableCell>
                  <TableCell className="text-sm">{order.employee_name}</TableCell>
                  <TableCell className="max-w-[260px] text-xs text-slate-600">
                    {order.items.join(", ")}
                  </TableCell>
                  <TableCell className="whitespace-nowrap text-right tabular-nums">
                    {formatVnd(order.total)}
                  </TableCell>
                  <TableCell>
                    <StatusBadge status={order.status} />
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </CardContent>
    </Card>
  );
}

function StatusBadge({ status }: { status: string }) {
  const label = STATUS_LABEL[status] ?? status;
  if (status === "completed") {
    return <Badge className="bg-emerald-600 hover:bg-emerald-600">{label}</Badge>;
  }
  if (status === "pending") {
    return <Badge className="bg-amber-500 hover:bg-amber-500">{label}</Badge>;
  }
  if (status === "cancelled") {
    return <Badge variant="destructive">{label}</Badge>;
  }
  return <Badge variant="secondary">{label}</Badge>;
}

function FieldError({ children }: { children: ReactNode }) {
  return <p className="text-sm text-red-600">{children}</p>;
}
