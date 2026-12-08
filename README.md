# CRM-система управления задачами с ИИ-ассистентом

Веб-приложение на базе flask с интерактивной канбан-доской, ролевой моделью доступа RBAC, JWT-аутентификацией, фоновыми уведомлениями и интеграцией локальной LLM.

## Составляющие проекта
- `app/models.py` — ORM-модели SQLAlchemy (такие как `User`, `Project`, `Task`, `Comment`).
- `app/repositories/` — слой доступа к данным (Repository).
- `app/services/` — асинхронные уведомления `threading` и модуль анализа задач через ИИ.
- `app/auth.py` — регистрация, выдача и валидация JWT-токенов через `Authorization: Bearer`.
- `app/api.py` — REST API для управления проектами, задачами и получения советов ИИ.
- `app/templates/` & `app/static/` — интерфейс на Jinja2, CSS Grid/Flexbox и Fetch API.
- `tests/` — тесты `PyTest` с использованием `unittest.mock`.

## Установка и запуск из исходного кода
1. Создайте и активируйте виртуальное окружение:
   ```bash
   python -m venv venv
   venv\Scripts\activate
   ```
2. Установите зависимости:
   ```bash
   pip install -r requirements.txt
   ```
3. Заполните базу тестовыми данными (опционально) и запустите сервер:
   ```bash
   python seed.py
   python run.py
   ```
   Браузер автоматически откроется по адресу `http://127.0.0.1:5000`.

## Запуск тестов
```bash
pytest -v
```

## Сборка в исполняемый `.exe` файл
```bash
pyinstaller --noconfirm --onefile --windowed --name "CRM_System" --add-data "app/templates;app/templates" --add-data "app/static;app/static" run.py
```
Исполняемый файл `CRM_System.exe` будет создан в директории `dist/`.
