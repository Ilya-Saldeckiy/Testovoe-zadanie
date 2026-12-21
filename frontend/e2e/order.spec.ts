import { readFile } from "node:fs/promises";
import { test, expect } from "@playwright/test";

test.beforeEach(({ page }) => {
  page.on("pageerror", (error) => {
    throw error;
  });
});

test("Заявка, сумма и оригинал счёта", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: /853933/ })).toBeVisible();
  await expect(page.locator("tr[data-status]")).toHaveCount(10);
  await expect(page.locator("tr[data-status=matched]")).toHaveCount(9);
  const pending = page.locator("tr[data-status=pending]");
  await expect(pending).toHaveCount(1);
  await expect(pending).toContainText("Тройник DN160/110");
  await expect(pending).not.toContainText("₽");
  await expect(page.getByText(/131\s786\s₽/).first()).toBeVisible();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  const event = page.waitForEvent("download");
  await page.getByRole("button", { name: /Скачать счёт/ }).click();
  const download = await event;
  expect(download.suggestedFilename()).toBe("invoice-demo.pdf");
  expect(
    (await readFile(await download.path())).equals(
      await readFile("../materials/invoice-demo.pdf"),
    ),
  ).toBe(true);
});

test("Сценарии не меняют исходные данные", async ({ page }) => {
  await page.goto("/");
  const scenario = page.getByLabel("Демо-режим");
  await scenario.focus();
  await scenario.selectOption("received");
  await expect(page.locator("tr[data-status=pending]")).toHaveCount(10);
  await expect(page.getByRole("button", { name: /Скачать счёт/ })).toHaveCount(
    0,
  );
  await expect(page.getByText("Счёт пока недоступен")).toBeVisible();
  await expect(scenario).toBeFocused();
  for (const value of ["review", "approved"]) {
    await scenario.selectOption(value);
    await expect(page.locator('[aria-current="step"]')).toContainText(
      value === "review" ? "На согласовании" : "Согласовано",
    );
    await expect(page.locator("tr[data-status=excluded]")).toHaveCount(1);
    await expect(page.locator("tr[data-status=pending]")).toHaveCount(0);
    await expect(
      page.getByRole("button", { name: /Скачать счёт/ }),
    ).toBeEnabled();
  }
  await scenario.selectOption("current");
  await expect(page.locator("tr[data-status=pending]")).toHaveCount(1);
});

test("Поиск и фильтрация", async ({ page }) => {
  await page.goto("/");
  const search = page.getByRole("searchbox");
  await search.fill("Sinikon");
  await expect(page.locator("tr[data-status]")).toHaveCount(1);
  await search.fill("несуществующий товар");
  await expect(page.locator("tr[data-status]")).toHaveCount(0);
  await search.clear();
  await page.getByRole("button", { name: /В подборе/ }).click();
  await expect(page.locator("tr[data-status]")).toHaveCount(1);
  await expect(page.locator("tr[data-status=pending]")).toBeVisible();
});

test("Повторная загрузка после сетевой ошибки", async ({ page }) => {
  const url = "**/api/v1/orders/**";
  await page.route(url, (route) => route.abort());
  await page.goto("/");
  const retry = page.getByRole("button", { name: /Повторить/ });
  await expect(retry).toBeVisible();
  await page.unroute(url);
  await retry.click();
  await expect(page.locator("tr[data-status]")).toHaveCount(10);
});

test("Реквизиты открываются и закрываются с клавиатуры", async ({ page }) => {
  await page.goto("/");
  const details = page.getByRole("button", { name: "Реквизиты" });
  await details.focus();
  await page.keyboard.press("Enter");
  const dialog = page.getByRole("dialog");
  await expect(dialog).toContainText("buyer@example.com");
  await expect(dialog).toContainText("0000000000");
  await page.keyboard.press("Escape");
  await expect(dialog).not.toBeVisible();
  await expect(details).toBeFocused();
});
