# Проверки работающего API через HTTPX

[Все 162 тест-кейса в одной таблице](../TEST_CASES_LIST.md) · В VS Code откройте файл и нажмите **Ctrl+Shift+V** для предпросмотра Markdown.

Папка содержит 14 проверок входа, обновления и завершения сеанса, вложений, списка олимпиад, публикации протокола и выгрузок. Faker создаёт уникальное название мероприятия. Номера карточек — [149–154](../docs/testing/cases/149.md) и [155–162](../docs/testing/cases/155.md).

## Подготовка

Выполните [установку приложения](../README.md#установка). В обоих окнах PowerShell откройте `07_final_api` и активируйте виртуальное окружение. Зависимости HTTPX, pytest, Faker и openpyxl входят в `requirements-lock.txt`.

Используйте пустую учебную базу. Пример подходит для стандартных локальных настроек проекта. При других реквизитах подставьте адрес своей тестовой базы. Не запускайте одновременно основной набор на этой же базе.

## Окно 1. Запуск сервера

```powershell
$env:DATABASE_URL = "postgresql://olympiad:olympiad_local@localhost:5432/olympiads_stage07_test"
$env:STORAGE_DIR = "$PWD\reports\http-storage"
python -m app.init_db --demo
python -m app.run --port 8367 --no-reload
```

## Окно 2. Запуск проверок

```powershell
$env:TEST_HTTP_BASE_URL = "http://127.0.0.1:8367"
python -m pytest -v tests_http --junitxml=reports/http.xml
```

Клиент проверяет `/health` и использует локальный адрес. Для отдельной проверки входа и выхода выполните `python -m pytest -v tests_http/test_auth.py`.

После полного прогона в учебной базе остаётся опубликованная олимпиада. Остановите сервер сочетанием Ctrl+C и закройте первое окно PowerShell. [Сохранённый отчёт](../docs/testing/TESTING.md) содержит результаты контрольного запуска.
