import { useState } from "react";
import {
  CheckCircle2,
  Clock3,
  CornerDownRight,
  MinusCircle,
  Search,
  SearchX,
} from "lucide-react";
import { money, type Item, type ItemStatus, type Order } from "./api";
import { Button } from "./components/ui/button";

const state = {
  matched: { label: "Подобран", icon: CheckCircle2, color: "green" },
  pending: { label: "В подборе", icon: Clock3, color: "amber" },
  excluded: { label: "Исключён", icon: MinusCircle, color: "gray" },
};
function Position({ item }: { item: Item }) {
  const { label, icon: Icon, color } = state[item.status];
  return (
    <tr data-status={item.status}>
      <td>{item.id}</td>
      <td>
        <span className="font-semibold">
          <span className="sr-only">В заявке: </span>
          {item.clientName}
        </span>
        <div className="supplier">
          <CornerDownRight size={15} />
          <span>
            <span className="sr-only">Предложение поставщика: </span>
            {item.supplierName ??
              (item.status === "excluded"
                ? "Не входит в предложение"
                : "Ожидает подбора")}
          </span>
        </div>
      </td>
      <td>
        <span className={"item-status " + color}>
          <Icon size={16} />
          {label}
        </span>
      </td>
      <td data-label="Количество">
        {item.quantity} {item.unit}
      </td>
      <td data-label="Цена за ед.">{money(item.unitPriceKopecks)}</td>
      <td data-label="Сумма">
        {item.status === "pending"
          ? "Уточняется"
          : money(item.lineTotalKopecks)}
      </td>
      <td data-label="Отгрузка">
        {item.shippingEta ??
          (item.status === "excluded" ? "—" : "Срок неизвестен")}
      </td>
    </tr>
  );
}

export function Items({ order }: { order: Order }) {
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState<ItemStatus | "all">("all");
  const filters = [
    ["all", "Все", order.totalCount],
    ["matched", "Подобраны", order.processedCount],
    ["pending", "В подборе", order.pendingCount],
    ["excluded", "Исключены", order.excludedCount],
  ] as const;
  const needle = query.trim().toLocaleLowerCase("ru");
  const items = order.items.filter(
    (item) =>
      (filter === "all" || item.status === filter) &&
      [item.clientName, item.supplierName].some((name) =>
        name?.toLocaleLowerCase("ru").includes(needle),
      ),
  );
  return (
    <section className="panel items">
      <div className="tools">
        <h2>Позиции заявки</h2>
        <div role="group" aria-label="Статус подбора" className="filters">
          {filters.map(
            ([id, label, count]) =>
              count > 0 && (
                <button
                  key={id}
                  aria-pressed={id === filter}
                  onClick={() => setFilter(id)}
                >
                  {label} <span>{count}</span>
                </button>
              ),
          )}
        </div>
        <label className="search">
          <Search size={17} />
          <input
            aria-label="Поиск по товарам"
            type="search"
            placeholder="Поиск по товарам"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
          />
        </label>
      </div>
      <p role="status" className="sr-only">
        Показано позиций: {items.length}
      </p>
      {items.length ? (
        <table aria-label="Позиции заявки">
          <thead>
            <tr>
              {[
                "№",
                "В заявке / Предложение поставщика",
                "Статус",
                "Кол-во",
                "Цена за ед.",
                "Сумма",
                "Отгрузка",
              ].map((title) => (
                <th key={title} scope="col">
                  {title}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {items.map((item) => (
              <Position key={item.id} item={item} />
            ))}
          </tbody>
        </table>
      ) : (
        <div className="border-t border-line p-10 text-center">
          <SearchX className="mx-auto mb-2 text-muted" />
          <p>
            {order.items.length
              ? "Товары не найдены"
              : "В заявке пока нет товаров"}
          </p>
          {order.items.length > 0 && (
            <Button
              variant="ghost"
              onClick={() => {
                setFilter("all");
                setQuery("");
              }}
            >
              Сбросить фильтры
            </Button>
          )}
        </div>
      )}
    </section>
  );
}
