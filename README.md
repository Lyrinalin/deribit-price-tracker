# Deribit Price Tracker

Сервис для периодического сбора индексных цен BTC/USD и ETH/USD с биржи [Deribit](https://www.deribit.com/) и предоставления API для работы с сохранёнными данными.

## Стек технологий

- **Python 3.11**
- **FastAPI** — REST API
- **SQLAlchemy 2.0** (async) + **asyncpg** — ORM / работа с PostgreSQL
- **Celery** + **Redis** — периодические задачи (сбор цен каждые 60 сек)
- **aiohttp** — асинхронный HTTP-клиент для Deribit API
- **Docker Compose** — оркестрация контейнеров
- **pytest** + **pytest-asyncio** — юнит-тесты

## Быстрый старт (Docker)

```bash
# Клонировать репозиторий
git clone <repo-url> && cd deribit-price-tracker

# Скопировать переменные окружения
cp .env.example .env

# Запустить все сервисы
docker-compose up --build -d

# API доступен по адресу:
# http://localhost:8000
# Swagger UI: http://localhost:8000/docs
```

Через ~60 секунд Celery Beat запустит первый сбор цен.

## Локальный запуск (без Docker)

```bash
# Создать виртуальное окружение
python -m venv venv
source venv/bin/activate  # Linux/macOS
venv\Scripts\activate     # Windows

# Установить зависимости
pip install -r requirements.txt

# Настроить .env (указать URL доступных PostgreSQL и Redis)
cp .env.example .env
# Отредактировать .env: указать DATABASE_URL и CELERY_BROKER_URL

# Запустить FastAPI
uvicorn app.main:app --reload

# В отдельном терминале — Celery worker
celery -A app.tasks.celery_app worker --loglevel=info

# В ещё одном терминале — Celery beat
celery -A app.tasks.celery_app beat --loglevel=info
```

## API Endpoints

Все методы — **GET**, обязательный query параметр: `ticker`.

| Метод | URL | Описание |
|-------|-----|----------|
| GET | `/prices?ticker=btc_usd` | Все сохранённые данные по тикеру |
| GET | `/prices/latest?ticker=btc_usd` | Последняя цена по тикеру |
| GET | `/prices/filter?ticker=btc_usd&start_date=...&end_date=...` | Цены с фильтром по UNIX timestamp |

### Примеры запросов

```bash
# Все цены BTC
curl "http://localhost:8000/prices?ticker=btc_usd"

# Последняя цена ETH
curl "http://localhost:8000/prices/latest?ticker=eth_usd"

# Цены BTC за период
curl "http://localhost:8000/prices/filter?ticker=btc_usd&start_date=1700000000&end_date=1700100000"
```

## Запуск тестов

```bash
pip install pytest pytest-asyncio httpx aiosqlite
pytest tests/ -v
```

## Структура проекта

```
├── app/
│   ├── main.py              # FastAPI приложение
│   ├── config.py             # Настройки (pydantic-settings)
│   ├── database.py           # Async SQLAlchemy engine
│   ├── models.py             # ORM модель Price
│   ├── schemas.py            # Pydantic-схемы ответов
│   ├── api/
│   │   └── routes.py         # Эндпоинты API
│   ├── services/
│   │   └── deribit_client.py # Клиент Deribit (aiohttp)
│   └── tasks/
│       └── celery_app.py     # Celery + периодическая задача
├── tests/                    # Юнит-тесты
├── alembic/                  # Миграции БД
├── docker-compose.yml        # 5 сервисов: app, worker, beat, db, redis
├── Dockerfile
├── requirements.txt
└── README.md
```

## Design Decisions

### 1. Async SQLAlchemy + asyncpg
Выбран асинхронный драйвер `asyncpg` для неблокирующей работы FastAPI с PostgreSQL. SQLAlchemy 2.0 поддерживает `async/await` нативно, что обеспечивает единый стиль кода.

### 2. aiohttp для Deribit клиента
Согласно требованиям, используется `aiohttp` для асинхронных HTTP-запросов к API биржи. Клиент создаёт новую сессию на каждый запрос — это допустимо для задачи, которая выполняется раз в минуту. Для высоконагруженных сценариев сессию стоило бы переиспользовать.

### 3. Celery + Redis для периодических задач
Celery Beat планирует задачу `fetch_prices` каждые 60 секунд. Redis используется как брокер — минимальная конфигурация, надёжная доставка сообщений. Внутри Celery-воркера используется синхронный SQLAlchemy (через `psycopg2`), так как Celery работает в синхронном режиме. Async Deribit-клиент вызывается через `asyncio.run()`.

### 4. Разделение на сервисы в Docker Compose
- **app** — FastAPI (обработка HTTP-запросов)
- **worker** — Celery worker (выполнение задач)
- **beat** — Celery beat (планировщик)
- **db** — PostgreSQL
- **redis** — брокер сообщений

Такое разделение позволяет масштабировать воркеры независимо от API.

### 5. Автосоздание таблиц при старте
`Base.metadata.create_all` вызывается в `lifespan` FastAPI-приложения. Для production-сценариев предпочтительнее использовать Alembic-миграции (конфигурация уже подготовлена).

### 6. Тестирование с SQLite in-memory
Юнит-тесты используют `aiosqlite` вместо PostgreSQL, что обеспечивает быстрый и изолированный запуск тестов без внешних зависимостей. FastAPI-зависимость `get_session` подменяется через `dependency_overrides`.
