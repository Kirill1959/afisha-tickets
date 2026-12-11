from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from tickets.models import Event, Ticket
from tickets.services import TicketServiceError, buy_ticket, use_ticket

EVENTS = [
    ("Концерт группы Кино", 10, "Дворец спорта"),
    ("Театр: Ревизор", 20, "Драматический театр"),
    ("Выставка современного искусства", 30, "Городская галерея"),
    ("Кинопоказ под открытым небом", 40, "Центральный парк"),
]


class Command(BaseCommand):
    help = "Заполняет базу тестовыми мероприятиями и билетами"

    def handle(self, *args, **options):
        if Event.objects.filter(title=EVENTS[0][0]).exists():
            self.stdout.write("Тестовые данные уже есть, пропускаем.")
            return

        now = timezone.now()
        events = []
        for title, days, place in EVENTS:
            date = (now + timedelta(days=days)).replace(hour=19, minute=0, second=0, microsecond=0)
            events.append(Event.objects.create(title=title, date=date, place=place))

        types = ["electronic", "qr", "paper"]
        created = []
        try:
            for event in events:
                for ticket_type in types:
                    created.append(buy_ticket(event, ticket_type))
        except TicketServiceError as e:
            self.stderr.write(f"Не удалось создать билеты: {e}")
            self.stderr.write("Запущен ли Flask с TICKET_SECRET?")
            return

        # Для наглядности: один билет использован, один отменён
        use_ticket(created[1])
        created[2].status = Ticket.STATUS_CANCELLED
        created[2].save()

        self.stdout.write(self.style.SUCCESS(
            f"Готово: мероприятий {len(events)}, билетов {len(created)}"
        ))