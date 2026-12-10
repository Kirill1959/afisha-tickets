# Афиша: микросервис генерации и валидации билетов

Система продажи билетов из двух сервисов:

- **Django** (порт 8000) хранит мероприятия и билеты, ведёт статусы, даёт админку.
- **Flask** (порт 5000) генерирует данные билета: электронный, QR или бумажный.

После покупки Django отправляет во Flask тип билета и ID транзакции, получает
уникальную строку и сохраняет её в билет со статусом «Оплачен».

## Структура проекта

```
afisha_tickets/
├── requirements.txt
├── README.md
├── django_service/
│   ├── manage.py
│   ├── db.sqlite3            база с тестовыми данными
│   ├── demo_data.json        копия данных (запасной вариант)
│   ├── config/settings.py    адрес Flask (FLASK_SERVICE_URL)
│   └── tickets/
│       ├── models.py         Event, Ticket
│       ├── services.py       покупка, обращение к Flask, использование билета
│       ├── admin.py          админка и кнопки-действия
│       └── management/commands/seed_demo.py   заполнение базы
└── flask_service/
    ├── app.py                endpoint и валидация
    └── tickets.py            классы билетов (полиморфизм), HMAC
```

## Схема работы

```
Покупка билета (админка Django)
        |
        v
[Django] создаёт Ticket, генерирует transaction_id (UUID)
        |
        |  POST /api/tickets/generate  (JSON)
        v
[Flask]  validate() -> create_ticket() -> ticket.generate()
        |
        |  { "ticket_type": "...", "ticket_data": "..." }
        v
[Django] сохраняет ticket_data, статус «Оплачен»
        |
        v
Отметка «Использован» -> повторно нельзя (проверка статуса)
```

## Запуск на новом ПК (Windows)

Нужен установленный Python 3.

1. Скопировать папку проекта (папку `venv` копировать не нужно).
2. Открыть терминал в папке проекта и создать окружение:

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

Если PowerShell запрещает активацию, выполнить:
`Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned`

3. **Терминал 1: Flask**

```
cd flask_service
$env:TICKET_SECRET="my-super-secret-key-123"
python app.py
```

4. **Терминал 2: Django** (снова активировать venv)

```
cd django_service
python manage.py migrate
python manage.py runserver 8000
```

5. Открыть `http://127.0.0.1:8000/admin/`, войти под администратором.

Если `db.sqlite3` отсутствует, создать базу и наполнить её:

```
python manage.py migrate
python manage.py createsuperuser
python manage.py loaddata demo_data.json
```

Секрет `TICKET_SECRET` хранится только в переменной окружения, в коде его нет.

## API Flask

**Метод и путь:** `POST /api/tickets/generate`
**Формат:** JSON

Входные поля:

| Поле | Тип | Правило |
|------|-----|---------|
| ticket_type | строка | `electronic`, `qr` или `paper` |
| transaction_id | строка | UUID |
| event_id | число | целое, больше 0 |
| event_title | строка | не пустая, до 200 символов |

Пример запроса:

```json
{
  "ticket_type": "qr",
  "transaction_id": "3f2b8c1e-5a4d-4e8f-9b7a-1c2d3e4f5a6b",
  "event_id": 1,
  "event_title": "Концерт"
}
```

Успешный ответ (200):

```json
{
  "ticket_type": "qr",
  "ticket_data": "AFISHA|TX=3f2b8c1e-5a4d-4e8f-9b7a-1c2d3e4f5a6b|EV=1|SIG=0580c063a3498a72"
}
```

Ошибки:

| Код | Когда | Пример ответа |
|-----|-------|---------------|
| 400 | входные данные не прошли проверку | `{"error": "ticket_type должен быть: electronic, qr или paper"}` |
| 500 | не задан `TICKET_SECRET` | `{"error": "Не задана переменная окружения TICKET_SECRET"}` |

## Форматы билетов

| Тип | Пример данных | Назначение |
|-----|---------------|------------|
| electronic | `https://afisha.local/ticket/<UUID>?sig=<HMAC-SHA256>` | защищённая ссылка |
| qr | `AFISHA\|TX=<UUID>\|EV=1\|SIG=<16 символов>` | строка для отрисовки QR |
| paper | `0025-2503-3527` | серийный номер для печати |

## Контроль на стороне Django

- Билет создаётся в базе только после успешного ответа Flask.
- Если Flask недоступен (таймаут 5 с) или вернул ошибку, покупка отклоняется,
  в админке показывается сообщение, лишних записей в базе нет.
- Использовать можно только билет со статусом «Оплачен». Повторная отметка
  отклоняется.

## Сценарий демонстрации

1. Создать мероприятие.
2. Купить три билета разных типов (действие в списке мероприятий).
3. Сравнить поле «Данные билета» и показать уникальные ID транзакций.
4. Отметить билет использованным, затем повторить: будет отказ.
5. Остановить Flask и попробовать купить билет: будет сообщение об ошибке.

## Скриншоты

![Список билетов](screenshots/03_tickets_list.png)
![Покупка QR-билета](screenshots/02_buy_qr.png)
![Отказ при повторном использовании](screenshots/05_reuse_denied.png)
![Валидация во Flask](screenshots/07_validation.png)

![Диаграмма: покупка, генерация, сохранение](screenshots/diagram.png)
