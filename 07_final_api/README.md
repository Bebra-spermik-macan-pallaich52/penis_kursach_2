# 7. Итоговое API

## Установка в Windows

Установите Python **3.12** и PostgreSQL **18**. Служба PostgreSQL должна работать на порту **5432**. Откройте PowerShell в папке `07_final_api` и выполняйте команды по одной:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe --version
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
& "C:\Program Files\PostgreSQL\18\bin\psql.exe" -h localhost -U postgres -d postgres -v ON_ERROR_STOP=1 -f scripts/setup_database.sql
.\.venv\Scripts\python.exe scripts/configure.py
.\.venv\Scripts\python.exe scripts/create_test_db.py
.\.venv\Scripts\python.exe -m app.migrate
.\.venv\Scripts\python.exe -m app.init_db --demo
```

При запросе psql введите пароль пользователя `postgres`, заданный при установке PostgreSQL. Для PostgreSQL 17 замените `18` в пути на `17`. Скрипт создаёт базы `olympiads_stage07` и `olympiads_stage07_test` автоматически.

Если роль `olympiad` уже существует с другим паролем, после `configure.py` укажите этот пароль в обеих строках подключения файла `.env`, затем продолжите команды. При другом порте добавьте `-p НОМЕР_ПОРТА` к psql и исправьте порт в `.env` перед подключением Python к БД.

## Запуск

Приложение подключается к PostgreSQL через asyncpg.

```powershell
.\.venv\Scripts\python.exe -m app.run
```

Откройте `http://127.0.0.1:8000/api/v1/docs`. Вторая версия: `http://127.0.0.1:8000/api/v2/docs`.

Для входа нажмите **Authorize**:

| Роль | Логин | Пароль |
|---|---|---|
| Администратор | admin | Admin2026! |
| Преподаватель | teacher1 | Teacher2026! |
| Студент | student1 | Student2026! |

Остановка сервера: **Ctrl+C**. При следующих запусках повторяйте только команду запуска. Если порт занят, добавьте `--port 8001` и открывайте адрес на порту 8001.

## Сеансы и ограничения запросов

После обновления проекта выполните `python -m app.migrate`. Миграция
`003_auth_sessions` добавляет реестр токенов. Ранее выданные JWT требуют повторного входа.

- `POST /auth/token` принимает `username` и `password` в форме. В ответе — Bearer JWT
  на `TOKEN_MINUTES` минут (60 по умолчанию).
- `POST /auth/refresh` принимает действующий JWT. Одна транзакция повышает версию
  токенов пользователя, удаляет прежние сеансы и записывает хеш нового JWT.
- `DELETE /auth/session` отзывает все сеансы пользователя. Смена пароля и
  блокировка также отзывают токены. Недействующий JWT даёт 401.
- В PostgreSQL хранятся 32 байта SHA-256 от JWT, идентификатор пользователя и
  срок действия. Сервер проверяет подпись, `exp`, версию, активность пользователя
  и запись сеанса. Истёкшие записи удаляются при следующей выдаче токена этому пользователю.

SlowAPI считает запросы по IP клиента до обработки формы и авторизации.
Версии API v1 и v2 делят счётчик каждой категории.

| Категория | Запросов в минуту на IP |
|---|---:|
| Вход | 10 |
| Обновление токена | 30 |
| Выход | 30 |
| Формирование отчётов | 15 |
| Загрузка и замена вложений, создание шаблонов | 20 |
| Остальные операции API | 120 |

При превышении лимита сервер возвращает HTTP 429 с полем `detail` и заголовком
`Retry-After` в секундах. Счётчики хранятся в памяти процесса Uvicorn. Проверка
`/health`, статические файлы и страницы документации идут вне этих квот.

## Запуск тестов

```powershell
.\.venv\Scripts\python.exe -m pytest --cov=app --cov-report=term-missing --cov-report=html --cov-report=json:reports/coverage.json --junitxml=reports/junit.xml --cov-fail-under=80
```

Сервер для тестов запускать не требуется.

## Запуск клиента и демонстрационного сценария

При работающем сервере откройте второе окно PowerShell в этой папке.

Клиент:

```powershell
.\.venv\Scripts\python.exe -m client.main
```

Автоматический сценарий с созданием учебных данных и четырёх отчётов:

```powershell
.\.venv\Scripts\python.exe -m scripts.smoke
```

Для сценария сервер должен работать на порту 8000. Отчёты сохраняются в `reports\smoke`.
