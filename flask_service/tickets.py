import hashlib
import hmac
import os
from abc import ABC, abstractmethod

def get_secret():
    """Берём секретный ключ из переменной окружения (не из кода!)."""
    secret = os.environ.get("TICKET_SECRET")
    if not secret:
        raise RuntimeError("Не задана переменная окружения TICKET_SECRET")
    return secret.encode("utf-8")

def make_signature(text):
    """HMAC-подпись: хэш от текста, перемешанный с секретом.
    Без секрета такую подпись подделать нельзя."""
    return hmac.new(get_secret(), text.encode("utf-8"), hashlib.sha256).hexdigest()

class BaseTicket(ABC):
    """Базовый класс: общий интерфейс для всех типов билетов."""

    def __init__(self, transaction_id, event_id, event_title):
        self.transaction_id = transaction_id
        self.event_id = event_id
        self.event_title = event_title

    @abstractmethod
    def generate(self):
        """Каждый наследник обязан сам реализовать этот метод."""

class ElectronicTicket(BaseTicket):
    """Электронный билет: ссылка с защищённой подписью."""

    def generate(self):
        message = f"{self.transaction_id}:{self.event_id}"
        signature = make_signature(message)
        return f"https://afisha.local/ticket/{self.transaction_id}?sig={signature}"

class QRTicket(BaseTicket):
    """QR-билет: строка, которую потом можно превратить в картинку QR."""

    def generate(self):
        message = f"{self.transaction_id}:{self.event_id}"
        signature = make_signature(message)[:16]
        return f"AFISHA|TX={self.transaction_id}|EV={self.event_id}|SIG={signature}"

class PaperTicket(BaseTicket):
    """Бумажный билет: цифровой серийный номер для печати."""

    def generate(self):
        message = f"{self.transaction_id}:{self.event_id}"
        number = int(make_signature(message), 16) % (10 ** 12)
        digits = f"{number:012d}"
        return f"{digits[:4]}-{digits[4:8]}-{digits[8:]}"

# Фабрика: по типу из запроса выбираем нужный класс
TICKET_CLASSES = {
    "electronic": ElectronicTicket,
    "qr": QRTicket,
    "paper": PaperTicket,
}

def create_ticket(ticket_type, transaction_id, event_id, event_title):
    ticket_class = TICKET_CLASSES[ticket_type]
    return ticket_class(transaction_id, event_id, event_title)