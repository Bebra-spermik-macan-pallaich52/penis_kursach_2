# Тестирование API олимпиад

[Все 162 тест-кейса в одной таблице](../TEST_CASES_LIST.md) · В VS Code откройте файл и нажмите **Ctrl+Shift+V** для предпросмотра Markdown.

В этой папке находятся 148 автоматизированных проверок приложения. Для работы нужны Python 3.12 и отдельная PostgreSQL. Запускать Uvicorn для этого набора не требуется. Ещё 14 сценариев выполняются [через HTTPX](../tests_http/README.md).

## Подготовка

Откройте PowerShell в папке `07_final_api`. Выполните [шаги установки](../README.md#установка), включая настройку `.env`. В активированном окружении выполните команды ниже.

```powershell
python -m pip install -r requirements-lock.txt
python scripts/create_test_db.py
```

**Тесты очищают таблицы.** Проверьте, что `TEST_DATABASE_URL` указывает на выделенную базу с суффиксом `_test`. При запуске фикстура проверяет имя базы и применяет миграции. Тестовые пользователи и олимпиады создаются автоматически.

## Запуск

```powershell
python -m pytest -v tests --cov=app --cov-report=term-missing --cov-fail-under=80 --junitxml=reports/junit.xml
```

Для проверки сеансов и повторения сценария B03 из баг-репорта можно запустить отдельные команды.

```powershell
python -m pytest -v tests/test_sessions.py tests/test_refresh_pair.py tests/test_refresh.py
python -m pytest -v tests/test_input_values.py -k password_keeps_spaces
```

## Как найти тест по номеру

В [указателе карточек](../docs/testing/INDEX.md) выберите диапазон номеров. В строке «Примечания» указаны файл и функция. Например, TC_API_116 проверяет обновление сеанса после истечения access. Выполните этот тест отдельно следующей командой.

```powershell
python -m pytest -v tests/test_refresh_pair.py::test_refresh_survives_expired_access
```

## Документация

| Материал | Что в нём найти |
|---|---|
| [Записка, раздел 2.5](../docs/coursework/Пояснительная_записка.pdf#page=13) | Требования, план и матрица трассировки |
| [Таблицы 5.1–5.14](../docs/coursework/Пояснительная_записка.pdf#page=21) | Входные данные, коды и результаты |
| [Раздел 3.6](../docs/coursework/Пояснительная_записка.pdf#page=55) | Сводка двух прогонов и покрытие |
| [Приложение 1](../docs/coursework/Пояснительная_записка.pdf#page=62) | Дефекты и повторные проверки |
| [Отдельные документы](../docs/testing/TESTING.md) | Отчёт, JUnit и карточки в Word и PDF |
