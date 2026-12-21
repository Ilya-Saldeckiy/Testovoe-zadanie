export type Scenario = "received" | "current" | "review" | "approved";
export type ItemStatus = "matched" | "pending" | "excluded";
interface Stage {
  id: Scenario;
  label: string;
}
export interface Item {
  id: number;
  clientName: string;
  supplierName: string | null;
  supplierSku: string | null;
  quantity: number;
  unit: string;
  unitPriceKopecks: number | null;
  lineTotalKopecks: number | null;
  shippingEta: string | null;
  status: ItemStatus;
}
export interface Order {
  number: string;
  paymentStatus: "unpaid" | "not_applicable";
  processedCount: number;
  totalCount: number;
  pendingCount: number;
  excludedCount: number;
  totalKopecks: number | null;
  payer: {
    name: string;
    inn: string;
    kpp: string;
    address: string;
    email: string;
    note: string;
  };
  invoice: {
    number: string;
    filename: string;
    url: string | null;
    status: "available" | "unavailable";
  };
  items: Item[];
  scenario: Scenario;
  scenarios: Stage[];
  status: Scenario;
  steps: Stage[];
  description: string;
  action: string;
  history: Scenario[];
}
export async function fetchOrder(
  scenario: Scenario,
  signal: AbortSignal,
): Promise<Order> {
  const response = await fetch("/api/v1/orders/853933?scenario=" + scenario, {
    signal: AbortSignal.any([signal, AbortSignal.timeout(15000)]),
  });
  if (!response.ok) throw new Error("Ошибка загрузки заявки");
  const data: Order = await response.json();
  if (
    data.scenario !== scenario ||
    !Array.isArray(data.items) ||
    !data.payer ||
    !data.invoice ||
    !data.steps?.length
  )
    throw new Error("Некорректный ответ сервера");
  return data;
}

export async function downloadInvoice(url: string) {
  if (!url.startsWith("/api/v1/orders/853933/invoice/download"))
    throw new Error("Неверная ссылка");
  const response = await fetch(url, {
    signal: AbortSignal.timeout(20000),
    redirect: "error",
  });
  if (
    !response.ok ||
    response.headers.get("content-type") !== "application/pdf"
  )
    throw new Error("Нет документа");
  const file = await response.blob();
  if ((await file.slice(0, 5).text()) !== "%PDF-")
    throw new Error("Повреждённый документ");
  const anchor = document.createElement("a");
  anchor.href = URL.createObjectURL(file);
  anchor.download = "invoice-demo.pdf";
  anchor.click();
  setTimeout(() => URL.revokeObjectURL(anchor.href), 30000);
}

const rubles = new Intl.NumberFormat("ru-RU", { useGrouping: "always" });
export function money(kopecks: number | null) {
  if (kopecks === null) return "—";
  const digits = String(kopecks).padStart(3, "0");
  const fraction = digits.slice(-2);
  return (
    rubles.format(BigInt(digits.slice(0, -2))) +
    (fraction === "00" ? "" : "," + fraction) +
    " ₽"
  );
}
