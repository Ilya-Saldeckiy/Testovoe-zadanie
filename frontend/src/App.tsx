import { useRef, useState } from "react";
import { keepPreviousData, useMutation, useQuery } from "@tanstack/react-query";
import {
  Building2,
  Check,
  ChevronDown,
  ChevronRight,
  CircleAlert,
  Download,
  Info,
  SlidersHorizontal,
  X,
} from "lucide-react";
import { Button } from "./components/ui/button";
import {
  fetchOrder,
  downloadInvoice,
  money,
  type Order,
  type Scenario,
} from "./api";
import { Items } from "./Items";

function Customer({ payer }: { payer: Order["payer"] }) {
  const modal = useRef<HTMLDialogElement>(null);
  return (
    <>
      <div className="customer flex items-center gap-2 text-muted">
        <Building2 size={17} className="shrink-0" />
        <span>{payer.name}</span>
        <Button
          variant="ghost"
          size="sm"
          onClick={() => modal.current?.showModal()}
          aria-haspopup="dialog"
          className="gap-1 px-2"
        >
          Реквизиты <ChevronRight />
        </Button>
      </div>
      <dialog
        ref={modal}
        aria-labelledby="payer-title"
        className="m-auto w-108 max-w-[94%] rounded-2xl p-6 text-ink shadow-lg backdrop:bg-slate-950/40"
      >
        <div className="flex items-center justify-between">
          <h2 id="payer-title">Покупатель и плательщик</h2>
          <Button
            variant="outline"
            size="icon"
            aria-label="Закрыть"
            onClick={() => modal.current?.close()}
          >
            <X />
          </Button>
        </div>
        <p className="my-4 font-semibold">{payer.name}</p>
        <dl className="grid grid-cols-[auto_1fr] gap-x-6 gap-y-3 [&_dt]:text-muted">
          <dt>ИНН</dt>
          <dd>{payer.inn}</dd>
          <dt>КПП</dt>
          <dd>{payer.kpp}</dd>
          <dt>Адрес</dt>
          <dd>{payer.address}</dd>
          <dt>Эл. почта</dt>
          <dd className="wrap-anywhere">{payer.email}</dd>
        </dl>
        <p className="mt-5 text-sm text-muted">{payer.note}</p>
      </dialog>
    </>
  );
}

function Progress({ order }: { order: Order }) {
  return (
    <section className="panel progress">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2>Ход обработки</h2>
        <span className="text-muted">
          Подобрано{" "}
          <strong className="font-semibold text-ink">
            {order.processedCount} из {order.totalCount}
          </strong>
        </span>
      </div>
      <ol className="steps">
        {order.steps.map((step, i) => {
          const active = step.id === order.status;
          const done = !active && order.history.includes(step.id);
          return (
            <li
              key={step.id}
              aria-current={active ? "step" : undefined}
              className={done ? "done" : active ? "active" : ""}
            >
              <span className="node">
                {done ? (
                  <>
                    <Check size={16} strokeWidth={3} />
                    <span className="sr-only">Пройдено</span>
                  </>
                ) : (
                  i + 1
                )}
              </span>
              {step.label}
            </li>
          );
        })}
      </ol>
      <div className="info">
        <Info size={18} />
        <p>
          {order.description} {order.action}
        </p>
      </div>
    </section>
  );
}

function Invoice({ order }: { order: Order }) {
  const { invoice, paymentStatus, totalKopecks, pendingCount } = order;
  const request = useMutation({ mutationFn: downloadInvoice });
  return (
    <section className="panel invoice">
      <div className="flex items-center justify-between gap-2">
        <h2>Сумма предложения</h2>
        {paymentStatus === "unpaid" && (
          <span className="badge amber">Не оплачено</span>
        )}
      </div>
      <p className="amount">
        {totalKopecks === null ? "Цена уточняется" : money(totalKopecks)}
      </p>
      <p className="text-muted">
        {pendingCount
          ? "Итог может измениться после подбора."
          : "В исходном PDF исключённая позиция ещё отмечена как ожидающая подбора."}
      </p>
      {invoice.status === "available" && invoice.url ? (
        <>
          <Button
            disabled={request.isPending}
            onClick={() => invoice.url && request.mutate(invoice.url)}
            className="mt-4 w-full"
          >
            <Download />
            {request.isPending ? "Загружаем…" : "Скачать счёт"}{" "}
            <span className="border-l border-white/50 pl-2 text-xs">PDF</span>
          </Button>
          {request.isError && (
            <p role="alert" className="mt-2 text-red-800">
              Не удалось скачать счёт. Попробуйте ещё раз.
            </p>
          )}
          <p className="mt-2 text-center text-xs text-muted">
            Учебный счёт. Не предназначен для оплаты.
          </p>
        </>
      ) : (
        <p className="mt-4 rounded-lg bg-slate-100 p-3 text-center">
          Счёт пока недоступен
        </p>
      )}
    </section>
  );
}

export function Failure({ retry }: { retry: () => void }) {
  return (
    <div role="alert" className="panel mx-auto my-12 max-w-lg text-center">
      <CircleAlert className="mx-auto mb-4 text-muted" />
      <h2>Не удалось загрузить заявку</h2>
      <p className="my-4 text-muted">
        Проверьте подключение и повторите попытку.
      </p>
      <Button onClick={retry}>Повторить</Button>
    </div>
  );
}
export function App() {
  const [scenario, setScenario] = useState<Scenario>("current");
  const {
    data: order,
    isPending,
    isPlaceholderData,
    isError,
    refetch,
  } = useQuery({
    placeholderData: keepPreviousData,
    queryKey: ["order", scenario],
    queryFn: ({ signal }) => fetchOrder(scenario, signal),
  });
  return (
    <>
      <header className="border-b border-line bg-white">
        <div className="shell flex min-h-17 items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <img src="/mark.svg" alt="" width="34" height="34" />
            <span className="brand">Снаблайн</span>
            <span className="ml-3 hidden border-l border-line pl-5 text-muted md:block">
              Кабинет покупателя
            </span>
          </div>
          {order && (
            <label className="demo">
              <SlidersHorizontal size={16} />
              <span>Демо-режим</span>
              <strong>
                {order.scenarios.find((s) => s.id === scenario)?.label}
              </strong>
              <ChevronDown size={16} />
              <select
                aria-label="Демо-режим"
                value={scenario}
                onChange={(event) =>
                  setScenario(event.target.value as Scenario)
                }
              >
                {order.scenarios.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.label}
                  </option>
                ))}
              </select>
            </label>
          )}
        </div>
      </header>
      <main className="shell">
        {isPending || isPlaceholderData ? (
          <div
            role="status"
            className="mt-10 space-y-5 motion-safe:animate-pulse"
          >
            <span className="sr-only">Загрузка заявки</span>
            <div className="h-14 w-1/2 rounded-xl bg-slate-200" />
            <div className="h-60 rounded-xl bg-slate-200" />
            <div className="h-96 rounded-xl bg-slate-200" />
          </div>
        ) : isError ? (
          <Failure retry={() => refetch()} />
        ) : (
          <>
            <div className="heading">
              <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
                <h1>Заявка №&#8239;{order.number}</h1>
                <span
                  role="status"
                  className={
                    "badge " + (order.status === "approved" ? "green" : "blue")
                  }
                >
                  {order.steps.find((s) => s.id === order.status)?.label}
                </span>
              </div>
              <Customer payer={order.payer} />
            </div>
            <div className="overview">
              <Progress order={order} />
              <Invoice key={scenario} order={order} />
            </div>
            <Items key={scenario} order={order} />
          </>
        )}
      </main>
    </>
  );
}
