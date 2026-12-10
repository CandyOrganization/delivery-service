# delivery-service

Микросервис логистики (`Logistics` контекст `MIGRATION_PLAN.md`, пункт 4.5):
грузы, назначение водителя и транспорта, отчёт по свободному транспорту.
Написан на Python/FastAPI по образцу `file-service` и заменяет собой
`CargoService`, `TransportVehicleService`, `CargoMapper`, `CargoController`,
`TransportVehicleController` и `ReportController` монолита `ConditerTrans-Backend`.

Своё хранилище — база `delivery_db` на PostgreSQL. Джойнов к другим сервисам нет:
данные заказа, водителя и транспорта лежат в `cargos` снапшотами (план, 3.3).
Cargo создаётся только из order-service через `POST /internal/cargos` — логика
`EnsurePendingCargosFromOrdersAsync` из монолита сознательно не перенесена.

## CargoStatus — контракт с внешним logistic-service

Значения сохранены ровно как в монолите (`Common/Enums/CargoStatus.cs`,
`JsonStringEnumConverter`): их читает внешний `logistic-service` по cargo ID.
**Менять нельзя.** В БД статус хранится строкой (не ordinal).

| Значение на проводе и в БД | Смысл |
|---|---|
| `NotAssignedToLogisticCompany` | груз ещё не взят в работу логистом-координатором |
| `AwaitingTransportation` | водитель и ТС назначены, ждёт выезда |
| `PickedUpFromProduction` | забран с производства |
| `Delivered` | доставлено |
| `Cancelled` | отменено |

`cargo ID` — UUID, генерируется при создании груза (order-service получает его из
ответа `POST /internal/cargos` и сохраняет в `orders.cargo_id`).

Активными считаются `AwaitingTransportation` и `PickedUpFromProduction` — по ним
определяется занятость водителя и ТС (`models/enums.py`, `ACTIVE_CARGO_STATUSES`).

## Ручки

Публичные (gateway проксирует `/api/cargo|transport-vehicles|reports/*`, снимая
`/api`, поэтому префикса `/api` в сервисе нет):

| Метод | Путь | Роль |
|---|---|---|
| GET | `/cargo/coordinator/pending` | Coordinator |
| GET | `/cargo/coordinator/active` | Coordinator |
| GET | `/cargo/coordinator?status=&page=&pageSize=` | Coordinator |
| GET | `/cargo/driver/active` | Driver |
| GET | `/cargo/{cargo_id}` | Coordinator (свой), Driver (свой) |
| POST | `/cargo/{cargo_id}/assign-driver` | Coordinator |
| GET | `/transport-vehicles/brands` | Coordinator |
| GET | `/transport-vehicles/models?brandId=` | Coordinator |
| GET | `/transport-vehicles/available?driverId=` | Coordinator |
| POST | `/transport-vehicles` | Coordinator |
| GET | `/reports/coordinator/free-transport` | Coordinator |
| GET | `/health` | без авторизации |

Внутренние (в gateway не публикуются):

| Метод | Путь | Назначение |
|---|---|---|
| GET | `/internal/drivers/availability?companyIds=a,b&driverIds=x,y` | user-service для `isAvailable` |
| POST | `/internal/cargos` | order-service создаёт груз по заказу |
| GET | `/internal/transport-vehicles/available?companyIds=a,b` | свободные ТС без данных user-service |

`POST /internal/cargos` **идемпотентен по `order_id`**: частичный уникальный
индекс `uq_cargos_order_id` + повторный вызов возвращает тот же `cargoId` и `201`.
Груз всегда создаётся в статусе `NotAssignedToLogisticCompany`, первая запись в
`cargo_change_histories` создаётся там же.

`POST /cargo/{id}/assign-driver` принимает `{driverId, transportVehicleId, comment}`
и делает: проверка водителя через user-service → проверка занятости водителя и ТС →
обновление груза (снапшоты `driver_name`, `employee_id`, `vehicle_display_name`,
`license_plate`) + запись в историю → `POST /internal/orders/{orderId}/mark-shipped`.
Ответ: `{"orderSynced": bool, "warning": string|null}`. Присвоение водителя
фиксируется в БД **до** вызова order-service и не откатывается, если order-service
недоступен — тогда приходит `orderSynced: false` с понятным `warning`.

`GET /internal/drivers/availability` отвечает только по тем водителям, которых
сервис знает (переданы `driverIds` или встречаются в грузах указанных компаний).
Отсутствующий в ответе водитель считается свободным — так `user-service` может
не иметь полного списка водителей в ответе delivery-service.

`GET /cargo/{id}` для неназначенного груза (`logistic_company_id IS NULL`) отдаёт
`403` координатору — поведение перенесено из монолита: детали открываются только
по активным грузам, pending выбираются через модалку назначения.

## Идентичность

Сервис не проверяет JWT. Gateway валидирует токен, удаляет входящие заголовки и
простставляет свои (план, 3.1):

```
X-User-Id: <uuid>            обязателен
X-User-Role: Coordinator     обязателен (Manager|Dispatcher|Coordinator|Driver)
X-Company-Id: <uuid>         обязателен для ручек координатора
X-User-Email: <email>        опционально
```

Отсутствующий или некорректный заголовок → `401`, чужая роль → `403`.
Существование пользователя в `user-service` на списочных ручках дополнительно не
проверяется (в монолите это был запрос к той же БД): считаем, что токен уже
проверен на gateway.

Ошибки — единый формат `{"error": "<сообщение>"}` с кодом 4xx/5xx.

## Конфигурация

Переменные окружения (см. `.env.example`):

```
DB_HOST, DB_PORT, DB_USER, DB_PASS, DB_NAME=delivery_db
USER_SERVICE_BASE_URL=http://user-service:8080
ORDER_SERVICE_BASE_URL=http://order-service:8080
SERVICE_HTTP_TIMEOUT_SECONDS=5
SERVICE_HOST, SERVICE_PORT
```

HTTP-ответы и запросы — camelCase, как в JSON монолита. В Python имена полей
`snake_case`, алиасы генерируются (`schemas/common.py`).

Запросы к соседям идут через `httpx` с таймаутом; недоступность соседа
превращается в `502 {"error": "user-service недоступен: ..."}`, а там, где данные
только обогащают ответ (ФИО водителей в списке ТС, город в отчёте, `mark-shipped`),
сервис деградирует: отдаёт строки с пустыми значениями или `orderSynced: false` и
пишет warning в лог.

## Запуск локально

```bash
python -m venv venv
venv\Scripts\activate              # source venv/bin/activate на Linux
pip install -r requirements.txt
copy .env.example .env             # cp на Linux, значения — свои
alembic upgrade head
uvicorn main:app --host 127.0.0.1 --port 8100
```

Порт `8100` — пример для локального прогона, чтобы не занимать `8080`, который в
кластере отдан под auth-gateway. В контейнере сервис слушает `8080` (Dockerfile).

Swagger: `http://127.0.0.1:8100/docs`. Живость: `GET /health` — не трогает ни БД,
ни соседние сервисы, поэтому подходит для healthcheck.

## Структура

```
main.py             сборка приложения, lifespan, роутеры
config.py           pydantic-settings, get_settings()
dependencies.py     composition root: клиент, identity, сервисы
identity.py         X-User-* заголовки -> Identity
exceptions.py       иерархия ошибок + exception_handler
constants.py        тексты ошибок и пределы пагинации
db/db.py            engine, async_session_maker, Base, get_async_session
models/             ORM: cargos, cargo_change_histories, transport_vehicles,
                    vehicle_brands, vehicle_models + enums
schemas/            Pydantic DTO (wire = camelCase)
mappers/            ORM -> DTO и DTO -> ORM
repositories/       Protocol + SQLAlchemy-реализации
clients/            httpx-клиенты user-service и order-service
services/           CargoService, TransportVehicleService
routers/            cargo, transport_vehicles, reports, internal, health
migrations/         Alembic (схема пишется с нуля, история EF Core не переносится)
```

Справочный каталог марок и моделей ТС сидируется в первой миграции теми же UUID,
что и в монолите (`AddTransportVehicles`), — иначе выпадающие списки в UI пусты.
Бизнес-данных в базе нет.

## Зависимости от соседних сервисов

Требуется ровно этот контракт `user-service` (реализуется параллельно):

```
GET /internal/users/{id}                 {id, email, role, isAdmin, companyId, employeeId}
GET /internal/users/{id}/driver-profile  {userId, employeeId, companyId, fullName, phone}
GET /internal/employees?ids=a,b          [{id, companyId, fullName, phone, employeeNumber}]
GET /internal/companies/{id}             {id, inn, name, email, phone, address,
                                          description, companyType}
```

От `order-service` используется одна ручка:
`POST /internal/orders/{orderId}/mark-shipped`.
