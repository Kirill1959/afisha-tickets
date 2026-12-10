import uuid

from django.db import models


class Event(models.Model):
    title = models.CharField("Название", max_length=200)
    date = models.DateTimeField("Дата и время")
    place = models.CharField("Место", max_length=200)

    class Meta:
        verbose_name = "Мероприятие"
        verbose_name_plural = "Мероприятия"
        ordering = ["date"]

    def __str__(self):
        return f"{self.title} ({self.date:%d.%m.%Y})"


class Ticket(models.Model):
    STATUS_PAID = "paid"
    STATUS_USED = "used"
    STATUS_CANCELLED = "cancelled"
    STATUS_CHOICES = [
        (STATUS_PAID, "Оплачен"),
        (STATUS_USED, "Использован"),
        (STATUS_CANCELLED, "Отменён"),
    ]

    TYPE_CHOICES = [
        ("electronic", "Электронный"),
        ("qr", "QR"),
        ("paper", "Бумажный"),
    ]

    event = models.ForeignKey(
        Event, on_delete=models.CASCADE,
        related_name="tickets", verbose_name="Мероприятие",
    )
    status = models.CharField(
        "Статус", max_length=20,
        choices=STATUS_CHOICES, default=STATUS_PAID,
    )
    ticket_type = models.CharField("Тип", max_length=20, choices=TYPE_CHOICES)
    transaction_id = models.UUIDField(
        "ID транзакции", default=uuid.uuid4,
        unique=True, editable=False,
    )
    ticket_data = models.TextField("Данные билета (от Flask)", blank=True)
    created_at = models.DateTimeField("Создан", auto_now_add=True)

    class Meta:
        verbose_name = "Билет"
        verbose_name_plural = "Билеты"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Билет {self.transaction_id} ({self.get_status_display()})"