# Photovision — система автоматизованого моніторингу вебсторінок

Командний проєкт «Data Governance by Design» (дисципліна «Проєктування інформаційних систем»), команда «Lubomur».
Робоча назва в коді — **AnyAlert**.

Сервіс відстежує сторінки товарів у шести українських інтернет-магазинах (Rozetka, Allo, Comfy, Foxtrot, OLX, Prom)
і надсилає сповіщення на email і в Telegram, коли спрацьовує умова користувача: ціна впала, товар з'явився, з'явилася знижка тощо.

## Архітектура

| Компонент | Технології | Папка |
|---|---|---|
| Frontend | Next.js 14, TypeScript | `frontend/` |
| Backend API | FastAPI, SQLAlchemy 2 (async), Alembic, JWT | `backend/` |
| Парсер | Celery worker + Celery beat, Playwright | `parser/` |
| Сховища | PostgreSQL 16, Redis 7 | `docker-compose.yml` |

Парсер кожні 10 хвилин отримує активні трекери з бекенду, розбирає сторінки й надсилає дані на webhook
`POST /api/v1/webhooks/{tracker_id}/{platform}`. Бекенд перевіряє схему і якість даних, зберігає їх і перевіряє тригери.

## Data governance

- **Ролі (RBAC):** поле `users.role` (`user` / `admin`); адмін-ендпоінти повертають 403 для звичайного користувача.
- **Згода на обробку даних:** окремо для email і Telegram — `GET/PUT /api/v1/users/me/consents`, перемикачі на сторінці профілю. Без згоди сповіщення в цей канал не надсилаються.
- **Журнал аудиту:** таблиця `audit_logs` (хто, коли, дія, ресурс, allowed/denied, IP); перегляд для адміністратора — `GET /api/v1/admin/audit-logs` і сторінка `/admin/audit`.
- **Якість даних:** ціна і стара ціна > 0, знижка 0–100 %; невалідні дані від парсера відхиляються з кодом 422 і записом в аудит.

## Запуск

1. Скопіювати налаштування:
   ```bash
   cp backend/.env.example backend/.env
   cp frontend/.env.example frontend/.env.local
   ```
2. Підняти бекенд, парсер, PostgreSQL і Redis:
   ```bash
   docker compose up --build
   ```
   Міграції Alembic застосовуються автоматично. API: http://localhost:8000/docs
3. Запустити фронтенд:
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
   Застосунок: http://localhost:3000
4. Призначити адміністратора (для сторінки журналу аудиту):
   ```bash
   docker compose exec backend python -m app.scripts.set_role user@example.com admin
   ```

## Тести

```bash
cd backend
pip install -e ".[dev]"
pytest
```

`backend/tests/test_governance.py` — 16 сценаріїв: ролі, згода, якість даних, журнал аудиту, включно з негативними.

## Управління проєктом

Kanban-дошка в Jira (проєкт KAN), епіки за етапами методичних вказівок.
