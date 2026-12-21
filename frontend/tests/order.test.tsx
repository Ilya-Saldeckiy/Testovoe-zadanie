import { afterEach, expect, it, vi } from "vitest";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { App } from "../src/App";
import { money, type Order } from "../src/api";

const order: Order = {
  number: "853933",
  processedCount: 1,
  totalCount: 2,
  pendingCount: 1,
  excludedCount: 0,
  totalKopecks: 110,
  paymentStatus: "unpaid",
  scenario: "current",
  status: "current",
  description: "Идёт подбор.",
  action: "Подождите.",
  steps: [{ id: "current", label: "Подбор товаров" }],
  scenarios: [{ id: "current", label: "Подбор товаров" }],
  history: ["received", "current"],
  payer: {
    name: "Компания",
    inn: "001",
    kpp: "002",
    address: "Адрес",
    email: "buyer@example.com",
    note: "Учебные данные",
  },
  invoice: {
    status: "available",
    url: "/api/v1/orders/853933/invoice/download",
    filename: "invoice-demo.pdf",
    number: "1",
  },
  items: [
    {
      id: 1,
      clientName: "Труба",
      supplierName: "Труба ПВХ",
      supplierSku: null,
      quantity: 2,
      unit: "шт.",
      unitPriceKopecks: 55,
      lineTotalKopecks: 110,
      shippingEta: null,
      status: "matched",
    },
    {
      id: 2,
      clientName: "Муфта",
      supplierName: null,
      supplierSku: null,
      quantity: 1,
      unit: "шт.",
      unitPriceKopecks: null,
      lineTotalKopecks: null,
      shippingEta: null,
      status: "pending",
    },
  ],
};
function mount() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  render(
    <QueryClientProvider client={client}>
      <App />
    </QueryClientProvider>,
  );
  return userEvent.setup();
}
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

it("различает ноль, отсутствие цены и дробную сумму", () => {
  expect(money(null)).toBe("—");
  expect(money(0)).toBe("0 ₽");
  expect(money(5)).toBe("0,05 ₽");
  expect(money(200010)).toBe("2 000,10 ₽");
  expect(money(13178600)).toBe("131 786 ₽");
});
it("показывает исходное название, предложение и неопределённую стоимость", async () => {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue(Response.json(order)));
  const user = mount();
  await screen.findByText("Труба");
  screen.getByText("Труба ПВХ");
  screen.getByText("Ожидает подбора");
  screen.getByText("Уточняется");
  screen.getByText("Не оплачено");
  expect(document.querySelector("[aria-current=step]")?.textContent).toContain(
    "Подбор товаров",
  );
  await user.click(screen.getByRole("button", { name: /В подборе/ }));
  expect(screen.queryByText("Труба")).toBeNull();
  await user.type(screen.getByRole("searchbox"), "ПВХ");
  screen.getByText("Товары не найдены");
  await user.click(screen.getByRole("button", { name: "Сбросить фильтры" }));
  screen.getByText("Муфта");
});
it("позволяет загрузить заявку повторно и скрывает отсутствующий документ", async () => {
  vi.stubGlobal(
    "fetch",
    vi
      .fn()
      .mockResolvedValueOnce(new Response(null, { status: 503 }))
      .mockResolvedValueOnce(
        Response.json({
          ...order,
          invoice: { ...order.invoice, url: null, status: "unavailable" },
        }),
      ),
  );
  const user = mount();
  await user.click(await screen.findByRole("button", { name: "Повторить" }));
  await screen.findByText("Счёт пока недоступен");
  expect(screen.queryByRole("button", { name: /Скачать счёт/ })).toBeNull();
});
it("отклоняет ответ HTML вместо PDF и оставляет кнопку для повтора", async () => {
  vi.stubGlobal(
    "fetch",
    vi
      .fn()
      .mockResolvedValueOnce(Response.json(order))
      .mockResolvedValueOnce(new Response("<p>Error</p>")),
  );
  const user = mount();
  const download = await screen.findByRole("button", { name: /Скачать счёт/ });
  await user.click(download);
  await screen.findByText(/Не удалось скачать/);
  expect(download.hasAttribute("disabled")).toBe(false);
});
