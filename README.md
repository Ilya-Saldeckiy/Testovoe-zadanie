# Снаблайн · Кабинет покупателя

Прототип показывает, как торговая компания обрабатывает заявку № 853933. Покупатель видит текущий этап, раскрывает реквизиты, сравнивает свой запрос с предложением поставщика и скачивает учебный PDF. Регистрация не требуется.

[Открыть демо](https://p01--frontend--5y2fnz245dhj.code.run/) · [Исходный код на GitHub](https://github.com/Ilya-Saldeckiy/Testovoe-zadanie)

## Запуск

В корне проекта на машине с Docker Engine и Docker Compose V2 или новее выполните

```sh
docker compose up --build
```

Откройте [кабинет](http://127.0.0.1:8080/), [Swagger UI](http://127.0.0.1:8080/docs) или [OpenAPI JSON](http://127.0.0.1:8080/openapi.json). Для фонового запуска есть `docker compose up --build --wait`. Первый запуск загружает зависимости, создаёт БД, применяет миграции и импортирует материалы. Штатный выход init с кодом 0 означает завершение подготовки. Команда `docker compose down` сохраняет именованный том.

![Кабинет на компьютере](docs/screenshots/1440.png)

<details>
<summary>Кабинет на телефоне</summary>

<img src="docs/screenshots/390.png" width="390" alt="Мобильный кабинет с вертикальными этапами и кнопкой скачивания счёта">
<img src="docs/screenshots/pending.png" width="375" alt="Результат фильтра по единственному товару, ожидающему подбора">
</details>

## Что проверить

Откройте «Реквизиты». Для покупателя и плательщика использованы одни данные из payer, включая ведущие нули ИНН и КПП. Даты создания в материалах нет. В таблице исходная строка выделена полужирным, предложение поставщика расположено под ней. Поиск работает по обоим названиям. Фильтр «В подборе» оставит тройник DN160/110 45°, 4 шт. Его цена и срок неизвестны. Фильтрация не меняет общую сумму.

Выберите этап в меню «Демо-режим». Сценарии показывают разные моменты работы менеджера с одной заявкой. Перезагрузка возвращает исходное состояние.

|Этап|Содержание и действие покупателя|
|---|---|
|Заявка получена · received|Список принят, предложений и документа ещё нет. Можно ждать.|
|Подбор товаров · current|Исходный срез. Подобраны 9 из 10, предварительный итог 131 786 ₽. Счёт доступен по девяти строкам. После подбора оставшейся позиции сумма может измениться.|
|На согласовании · review|В демо подбор закрыт исключением десятой позиции. Покупателю нужно сверить девять товаров и ответить менеджеру.|
|Согласовано · approved|В демо покупатель уже дал согласие. Дальше требуется подтверждение менеджера. Оплата по-прежнему не поступила.|

```mermaid
stateDiagram-v2
    [*] --> received
    received --> current: Начат подбор
    current --> review: Есть предложение и нет ожидающих строк
    review --> approved: Покупатель согласовал состав
    approved --> [*]
```

Проверку списка объединили с получением, подготовку предложения — с передачей на согласование. Покупателю достаточно видеть моменты, когда меняются доступная информация или его следующее действие. Переключатель свободно выбирает проекцию, доменный автомат разрешает только соседние переходы вперёд. В БД записана последовательность первых двух этапов без придуманных дат.

У строки отдельные состояния matched, pending, excluded. У документа — available и unavailable. У оплаты — unpaid и not_applicable. Исходный PDF не меняется. В нём десятая позиция ещё ожидает подбора и не включена в сумму. В финальных проекциях об этом сказано рядом с суммой. **Документ учебный, оплачивать его нельзя.**

## Стек и архитектура

React и TypeScript strict описывают состояния страницы и отсутствие данных. Vite собирает статику. Tailwind CSS, адаптированный Button из shadcn/ui, Lucide и локальный Inter задают единый стиль. Для реквизитов используется встроенный dialog. TanStack Query кэширует сценарии раздельно и отменяет устаревшие запросы.

FastAPI и Pydantic проверяют вход и публикуют OpenAPI. SQLAlchemy 2 Async и asyncpg читают связанные записи из PostgreSQL 16. Alembic версионирует схему. Модульный монолит позволяет проверить расчёты независимо от сети и базы. Docker Compose задаёт порядок запуска. Caddy обслуживает статику и проксирует API на одном origin.

```mermaid
flowchart LR
    Browser[React + TanStack Query] --> Web[Caddy]
    Web --> Static[Vite dist]
    Web --> API[FastAPI]
    API --> Repo[Репозиторий SQLAlchemy]
    Repo --> DB[(PostgreSQL)]
    API --> Service[Проекция заявки]
    Service --> Domain[Расчёты и переходы]
    API --> PDF[Фиксированный PDF]
    Source[JSON и CSV] --> Init[Alembic и seed]
    Init --> DB
```

```mermaid
erDiagram
    customers ||--o{ orders : places
    orders ||--|{ order_items : includes
    order_items ||--o| product_offers : matches
    orders ||--o| invoices : has
    orders ||--|{ order_status_history : records
    customers {
        int id PK
        string inn
        string kpp
        boolean is_fictional
    }
    orders {
        string number PK
        int customer_id FK
        string payment_status
        boolean public_demo
    }
    order_items {
        int id PK
        string order_number FK
        int position
        int quantity
        string unit
    }
    product_offers {
        int item_id PK,FK
        numeric price
        string eta
    }
    invoices {
        string order_number PK,FK
        string filename
        boolean is_training
    }
    order_status_history {
        string order_number PK,FK
        int sequence PK
        string stage
    }
```

В БД цена хранится как NUMERIC(16,2). Сервер умножает Decimal на количество и суммирует только оценённые строки. Пустая сумма возвращается как null, нулевая цена остаётся нулём. API передаёт целые копейки. Клиент форматирует рубли для ru-RU. Импорт сверяет каждое поле CSV с JSON, каждую сумму строки и контрольный итог. Повторный запуск оставляет существующую заявку без изменений.

|GET|Ответ|
|---|---|
|`/api/v1/orders/853933?scenario=current`|Реквизиты, строки, сумма, история, этапы, сценарии и ссылка на документ. По умолчанию current.|
|`/api/v1/orders/853933/invoice/download?scenario=current`|PDF как attachment или 404 при недоступности.|
|`/health`, `/ready`|Процесс жив, отдельно проверяется чтение заявки с позициями и историей.|

Ошибка API имеет форму `{"error":{"code":"not_found","message":"Ресурс не найден"}}`. Неизвестный сценарий даёт 422. [Архитектурные решения и границы доступа](docs/ARCHITECTURE.md).

## Конфигурация

Для локального запуска файл .env не требуется. См. [.env.example](.env.example). Значения паролей по умолчанию пригодны только для локального стенда.

|Имя|Назначение|
|---|---|
|WEB_PORT|Порт на 127.0.0.1, по умолчанию 8080|
|DB_PASSWORD, READER_PASSWORD|Пароли инициализатора и роли чтения. Для нового тома задайте разные случайные hex-строки до первого старта. Изменение .env не меняет роли существующей БД.|
|DATABASE_URL|SQLAlchemy URL. Compose формирует отдельно для init и api. При запуске Python вручную задайте в окружении.|
|DOMAIN|Публичное DNS-имя для compose.https.yaml без схемы и пути|
|API_PROXY|Адрес API для npm run dev, по умолчанию http://127.0.0.1:8000|
|BASE_URL|Стенд Playwright, по умолчанию http://127.0.0.1:8080|
|OPENAI_API_KEY|Необязательный GitHub Actions Secret только для отдельного AI-ревью|

## Проверки

Для тестов нужны Python 3.12 с venv, Node.js 24, npm и Docker. Команды из корня поднимают отдельную временную БД для Pytest. Если порт 55439 занят, замените его в обеих строках. Для Playwright оставьте запущенным основной Compose.

```sh
docker run --rm -d --name orders-test-db -p 127.0.0.1:55439:5432 -e POSTGRES_USER=orders -e POSTGRES_PASSWORD=orders postgres:16-alpine
(
  set -e
  cd backend
  python3.12 -m venv .venv
  . .venv/bin/activate
  python -m pip install -r requirements-dev.txt
  export DATABASE_URL=postgresql+asyncpg://orders:orders@127.0.0.1:55439/orders
  ruff check .
  ruff format --check .
  mypy
  alembic upgrade head
  python -m app.seed
  alembic check
  pytest --cov=app.domain --cov-branch --cov-fail-under=80
)
docker stop orders-test-db
```

```sh
docker compose up --build --wait
cd frontend
npm ci
npm run lint
npm run typecheck
npm test
npm run build
npx playwright install --with-deps chromium
npx playwright test
```

[CI](.github/workflows/ci.yml) выполняет серверные и клиентские проверки в двух заданиях. E2E использует собранный стек, сетевой отказ воспроизводится перехватом запроса.

## Публикация на Northflank

1. Подключите GitHub и создайте в одном проекте PostgreSQL 16 с TLS и двумя сервисами типа Combined из ветки `main`. Для БД выберите Private.
2. Для сервиса `api` укажите контекст `/`, Dockerfile `/backend/Dockerfile`, один экземпляр и приватный HTTP-порт 8000. Добавьте секрет `DATABASE_URL` в Runtime variables. Возьмите внутренний POSTGRES_URI из настроек БД, замените схему на `postgresql+asyncpg://`, а параметр `sslmode=require` на `ssl=require`. Не сохраняйте строку подключения в Git.
3. В Docker runtime выберите Custom entrypoint & command. Введите `sh -c` в поле entrypoint и следующую команду целиком, включая одинарные кавычки, в поле command.

```sh
'alembic upgrade head && python -m app.seed && exec uvicorn app.main:app --host 0.0.0.0 --port 8000'
```

4. Для проверки готовности API используйте HTTP GET `/ready`, для проверки процесса — `/health`. В этом демо миграции и API используют одну учётную запись БД. Разделение ролей через deploy/reader.sql относится к Compose.
5. Для сервиса `frontend` выберите контекст `/frontend`, Dockerfile `/frontend/Dockerfile`, стандартную команду и публичный HTTP-порт 8080 с проверкой готовности на `/`. Caddy обращается к `api:8000` по внутренней сети. HTTPS обеспечивает Northflank.
6. Скопируйте публичную ссылку frontend и проверьте её без входа. Для повторной проверки из каталога frontend после установки зависимостей и Chromium выполните

```sh
BASE_URL=https://p01--frontend--5y2fnz245dhj.code.run npx playwright test
```

При повторном развёртывании подставьте адрес нового сервиса.

## Публикация на VPS

1. Проверьте доступ проверяющего к репозиторию GitHub и отсутствие .env в публикуемых файлах.
2. Подготовьте новый Linux VPS с Docker Compose, Git и OpenSSL. Направьте A и при наличии IPv6 AAAA домена на VPS. Откройте TCP 80 и 443. Caddy получает и продлевает сертификат, данные хранятся в отдельном томе. См. [условия автоматического HTTPS](https://caddyserver.com/docs/automatic-https).
3. На VPS в новом каталоге выполните команды ниже. Подставьте адрес своего репозитория и DNS-имя при запросе. Для обновлений используйте уже созданный .env.

```sh
read -r -p 'URL репозитория GitHub: ' REPO
read -r -p 'Домен: ' DOMAIN
git clone "$REPO" buyer
cd buyer
umask 077
(
  set -C
  printf 'DOMAIN=%s\nDB_PASSWORD=%s\nREADER_PASSWORD=%s\n' "$DOMAIN" "$(openssl rand -hex 32)" "$(openssl rand -hex 32)" > .env
)
docker compose -f compose.yaml -f compose.https.yaml up --build --wait
curl -fsS "https://$DOMAIN/ready"
curl -fsS "https://$DOMAIN/api/v1/orders/853933/invoice/download" | cmp - materials/invoice-demo.pdf
```

4. После выдачи сертификата проверьте главную страницу в приватном окне без авторизации, переключите этапы и скачайте файл. Внесите проверенные ссылки в README и форму сдачи. Для обновления сначала сохраните резервную копию БД, затем разверните проверенную версию с теми же файлами Compose и томами. При сбое верните предыдущую совместимую сборку. Для несовместимой миграции потребуется восстановление копии.

## Ограничения и развитие

Одна учебная заявка, одна валюта и целые количества. Нет ERP, настоящего согласования, платежей, генерации новых документов и регистрации. Для production нужны идентификация через OIDC, проверка принадлежности заказа на каждом запросе, закрытое хранилище документов, аудит скачиваний и журнал фактических переходов. Подробнее в [архитектуре](docs/ARCHITECTURE.md).

## AI-Assisted Development

Codex использовался при анализе материалов, реализации, подготовке проверок, независимом ревью и написании документации. [AI workflow](docs/AI_WORKFLOW.md) описывает роли, навыки и ограничения анализа PR. [Финальный отчёт](docs/FINAL_REPORT.md) содержит результаты проверок и вопросы для собеседования.
