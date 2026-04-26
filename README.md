# Expense Tracker API

REST API для учета личных финансов: категории, доходы, расходы, фильтрация операций и месячная статистика бюджета.

Проект сделан как pet-проект для демонстрации backend-навыков на Python: проектирование API, работа с базой данных, валидация входных данных, тестирование и оформление репозитория.

## Зачем проект

Сервис помогает пользователю учитывать личные доходы и расходы, группировать расходы по категориям и видеть итоговую статистику за месяц: доход, расход, баланс и распределение расходов по категориям.

## Стек

- Python 3.11+
- FastAPI
- SQLite
- Pydantic
- pytest
- Docker
- GitHub Actions

## Возможности

- Создание категорий расходов
- Добавление доходов и расходов
- Хранение денежных значений в копейках внутри базы данных
- Фильтрация операций по типу, категории и датам
- Месячная статистика: доходы, расходы, баланс
- Группировка расходов по категориям
- Автотесты для основных сценариев
- Swagger-документация через FastAPI

## Структура проекта

```text
expense-tracker-api/
├── app/
│   ├── __init__.py
│   ├── database.py
│   ├── main.py
│   ├── repositories.py
│   └── schemas.py
├── tests/
│   └── test_api.py
├── .github/
│   └── workflows/
│       └── tests.yml
├── .gitignore
├── Dockerfile
├── README.md
├── pyproject.toml
└── requirements.txt
```

## Как запустить локально

```bash
python -m venv .venv
```

Linux/macOS:

```bash
source .venv/bin/activate
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Установка зависимостей:

```bash
pip install -r requirements.txt
```

Запуск приложения:

```bash
uvicorn app.main:app --reload
```

После запуска:

- API: `http://127.0.0.1:8000`
- Swagger-документация: `http://127.0.0.1:8000/docs`
- Healthcheck: `http://127.0.0.1:8000/health`

## Как запустить тесты

```bash
pytest
```

## Запуск через Docker

```bash
docker build -t expense-tracker-api .
docker run -p 8000:8000 expense-tracker-api
```

## Примеры запросов

### Создать категорию

```bash
curl -X POST http://127.0.0.1:8000/categories \
  -H "Content-Type: application/json" \
  -d '{"name": "Food"}'
```

### Добавить расход

```bash
curl -X POST http://127.0.0.1:8000/transactions \
  -H "Content-Type: application/json" \
  -d '{
    "type": "expense",
    "amount": "1299.90",
    "category_id": 1,
    "description": "Groceries",
    "date": "2026-04-25"
  }'
```

### Получить список расходов

```bash
curl "http://127.0.0.1:8000/transactions?type=expense"
```

### Получить месячную статистику

```bash
curl "http://127.0.0.1:8000/statistics/monthly?year=2026&month=4"
```

Пример ответа:

```json
{
  "year": 2026,
  "month": 4,
  "income": "100000.00",
  "expense": "1234.50",
  "balance": "98765.50",
  "expenses_by_category": [
    {
      "category_name": "Food",
      "total": "1234.50"
    }
  ]
}
```

## Что я отработал в проекте

- Проектирование REST API
- Разделение кода на схемы, слой работы с БД и роуты
- Работа с SQLite и SQL-запросами
- Валидация данных через Pydantic
- Обработка ошибок API: `404`, `409`
- Хранение денег в minor units: копейках/центах
- Автотесты через pytest и TestClient
- Оформление README и структуры репозитория
- Базовый CI через GitHub Actions

## Что можно улучшить

- Добавить авторизацию пользователей
- Перейти с SQLite на PostgreSQL
- Добавить SQLAlchemy или другой ORM
- Добавить Alembic-миграции
- Добавить Docker Compose
