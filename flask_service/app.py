import uuid

from flask import Flask, jsonify, request

from tickets import TICKET_CLASSES, create_ticket

app = Flask(__name__)

def validate(data):
    """Проверяем входные данные. Возвращает текст ошибки или None."""
    if not isinstance(data, dict):
        return "Тело запроса должно быть JSON-объектом"

    if data.get("ticket_type") not in TICKET_CLASSES:
        return "ticket_type должен быть: electronic, qr или paper"

    try:
        uuid.UUID(str(data.get("transaction_id")))
    except ValueError:
        return "transaction_id должен быть в формате UUID"

    event_id = data.get("event_id")
    if not isinstance(event_id, int) or event_id <= 0:
        return "event_id должен быть положительным числом"

    title = data.get("event_title")
    if not isinstance(title, str) or not title.strip() or len(title) > 200:
        return "event_title должен быть непустой строкой (до 200 символов)"

    return None

@app.route("/api/tickets/generate", methods=["POST"])
def generate_ticket():
    data = request.get_json(silent=True)

    error = validate(data)
    if error:
        return jsonify({"error": error}), 400

    ticket = create_ticket(
        data["ticket_type"],
        data["transaction_id"],
        data["event_id"],
        data["event_title"],
    )

    try:
        ticket_data = ticket.generate()
    except RuntimeError as e:
        return jsonify({"error": str(e)}), 500

    return jsonify({
        "ticket_type": data["ticket_type"],
        "ticket_data": ticket_data,
    }), 200

if __name__ == "__main__":
    app.run(port=5000, debug=True)