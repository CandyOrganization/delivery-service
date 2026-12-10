# delivery-service

Микросервис логистики (`Logistics` контекст плана миграции): грузы, назначение
водителей и транспорта, отчёт по свободному транспорту. Пишется по образцу
`file-service`, заменяет собой `CargoService`, `TransportVehicleService` и
`ReportController` монолита `ConditerTrans-Backend`.

Статус: разворачивается, каркас и ручки добавляются по шагам миграции.

## Запуск

```bash
python -m venv venv
venv\Scripts\activate          # Windows, source venv/bin/activate на Linux
pip install -r requirements.txt
copy .env.example .env         # cp на Linux
alembic upgrade head
uvicorn main:app --host 0.0.0.0 --port 8080
```

Swagger: `http://localhost:8080/docs`. Проверка живости: `GET /health`.
