import requests
from django.conf import settings

from .models import Ticket


class TicketServiceError(Exception):
    """Ошибка при обращении к Flask-сервису."""


class TicketAlreadyUsedError(Exception):
    """Билет уже использован или отменён."""


def request_ticket_data(ticket):
    """Отправляет данные во Flask и возвращает строку билета."""
    payload = {
        "ticket_type": ticket.ticket_type,
        "transaction_id": str(ticket.transaction_id),
        "event_id": ticket.event.id,
        "event_title": ticket.event.title,
    }
    try:
        response = requests.post(
            settings.FLASK_SERVICE_URL,
            json=payload,
            timeout=settings.FLASK_TIMEOUT,
        )
    except requests.RequestException:
        raise TicketServiceError("Сервис генерации билетов недоступен")

    if response.status_code != 200:
        raise TicketServiceError(f"Сервис билетов вернул ошибку {response.status_code}")

    try:
        return response.json()["ticket_data"]
    except (ValueError, KeyError):
        raise TicketServiceError("Сервис билетов вернул некорректный ответ")


def buy_ticket(event, ticket_type):
    """Покупка: создаём билет, получаем данные от Flask, сохраняем."""
    ticket = Ticket(event=event, ticket_type=ticket_type)
    ticket.ticket_data = request_ticket_data(ticket)
    ticket.status = Ticket.STATUS_PAID
    ticket.save()
    return ticket


def use_ticket(ticket):
    """Отметить билет использованным. Повторно нельзя."""
    if ticket.status != Ticket.STATUS_PAID:
        raise TicketAlreadyUsedError(
            f"Билет нельзя использовать, статус: {ticket.get_status_display()}"
        )
    ticket.status = Ticket.STATUS_USED
    ticket.save()
    return ticket