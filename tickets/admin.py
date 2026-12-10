from django.contrib import admin, messages

from .models import Event, Ticket
from .services import (
    TicketAlreadyUsedError, TicketServiceError, buy_ticket, use_ticket,
)


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ("title", "date", "place")
    search_fields = ("title", "place")
    actions = ["buy_electronic", "buy_qr", "buy_paper"]

    def _buy(self, request, queryset, ticket_type):
        for event in queryset:
            try:
                ticket = buy_ticket(event, ticket_type)
                self.message_user(
                    request, f"Куплен билет: {ticket.ticket_data}", messages.SUCCESS
                )
            except TicketServiceError as e:
                self.message_user(request, f"Ошибка покупки: {e}", messages.ERROR)

    @admin.action(description="Купить электронный билет")
    def buy_electronic(self, request, queryset):
        self._buy(request, queryset, "electronic")

    @admin.action(description="Купить QR-билет")
    def buy_qr(self, request, queryset):
        self._buy(request, queryset, "qr")

    @admin.action(description="Купить бумажный билет")
    def buy_paper(self, request, queryset):
        self._buy(request, queryset, "paper")


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ("transaction_id", "event", "ticket_type", "status", "created_at")
    list_filter = ("status", "ticket_type", "event")
    readonly_fields = ("transaction_id", "ticket_data", "created_at")
    actions = ["mark_used"]

    @admin.action(description="Отметить использованными")
    def mark_used(self, request, queryset):
        for ticket in queryset:
            try:
                use_ticket(ticket)
                self.message_user(request, f"Билет {ticket.transaction_id} использован", messages.SUCCESS)
            except TicketAlreadyUsedError as e:
                self.message_user(request, f"Отказ: {e}", messages.ERROR)