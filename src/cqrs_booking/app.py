"""Flask application factory for CQRS Booking."""

import logging
import os
import sqlite3

from flask import Flask, render_template, render_template_string, request

from cqrs_booking.availability import QueryService, ReadRegistry, ValidationError
from cqrs_booking.booking import (
    create_command_service,
)
from cqrs_booking.overview import OverviewQueries

_logger = logging.getLogger(__name__)

_SCHEMA = """
CREATE TABLE IF NOT EXISTS rooms (name TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS availability (
    room_name TEXT NOT NULL,
    arrival   TEXT NOT NULL,
    departure TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS reservations (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    room_name    TEXT NOT NULL,
    arrival      TEXT NOT NULL,
    departure    TEXT NOT NULL,
    client_id    TEXT NOT NULL,
    FOREIGN KEY (room_name) REFERENCES rooms(name)
);
"""

_AVAILABILITY_TEMPLATE = """\
<!doctype html>
<html>
<head><title>Room Availability</title></head>
<body>
  <h1>Search Available Rooms</h1>
  <form method="get" action="/availability">
    <label>Arrival:
      <input type="date" name="arrival"
             value="{{ arrival or '' }}">
    </label>
    <label>Departure:
      <input type="date" name="departure"
             value="{{ departure or '' }}">
    </label>
    <button type="submit">Search</button>
  </form>

  {% if error %}
    <p class="error">{{ error }}</p>
  {% endif %}

  {% if rooms is not none %}
    {% if rooms %}
      <ul>
        {% for room in rooms %}
          <li>{{ room }}</li>
        {% endfor %}
      </ul>
    {% else %}
      <p>No rooms available for the selected dates.</p>
    {% endif %}
  {% endif %}
</body>
</html>
"""

_BOOKING_TEMPLATE = """\
<!doctype html>
<html>
<head><title>Book a Room</title></head>
<body>
  <h1>Book a Room</h1>
  <form method="post" action="/book">
    <label>Room:
      <input type="text" name="room" required>
    </label>
    <label>Arrival:
      <input type="date" name="arrival" required>
    </label>
    <label>Departure:
      <input type="date" name="departure" required>
    </label>
    <label>Client Identifier:
      <input type="text" name="client_identifier" required>
    </label>
    <button type="submit">Book</button>
  </form>
</body>
</html>
"""


def create_app(query_service: QueryService) -> Flask:
    """Create and return the Flask application.

    *query_service* is injected so tests can supply a mock registry
    without touching SQLite.
    """
    app = Flask(__name__)

    def overview_page(name):
        queries = OverviewQueries(os.environ.get("DATABASE_PATH", "booking.db"))
        try:
            values = getattr(queries, name)()
        except sqlite3.Error:
            _logger.error("overview query failure", exc_info=False)
            return render_template("overview_error.html"), 503
        return render_template(f"{name}.html", **{name: values})

    @app.route("/rooms")
    def rooms():
        return overview_page("rooms")

    @app.route("/reservations")
    def reservations():
        return overview_page("reservations")

    @app.route("/availability")
    def availability():
        arrival = request.args.get("arrival")
        departure = request.args.get("departure")

        rooms = None
        error = None

        if arrival is not None or departure is not None:
            try:
                rooms = query_service.find_available_rooms(arrival, departure)
            except ValidationError as exc:
                error = exc.message
            except Exception:
                # Log component + outcome only; no dates, no SQL internals
                # (AVAILABILITY-INFRA-001.3-S1).
                _logger.error(
                    "availability search failure",
                    exc_info=False,
                )
                error = "Unable to complete the request; please try again."

        return render_template_string(
            _AVAILABILITY_TEMPLATE,
            arrival=arrival,
            departure=departure,
            rooms=rooms,
            error=error,
        )

    @app.route("/booking", methods=["GET"])
    def booking():
        return render_template_string(_BOOKING_TEMPLATE)

    @app.route("/book", methods=["POST"])
    def book():
        """Process a booking request."""
        room = request.form.get("room")
        arrival = request.form.get("arrival")
        departure = request.form.get("departure")
        client_id = request.form.get("client_identifier")

        # Log the booking attempt (without dates, client_id, or other sensitive data)
        _logger.info("booking attempt")

        # Create a fresh command service for this request
        db_path = os.environ.get("DATABASE_PATH", "booking.db")
        conn = sqlite3.connect(db_path, check_same_thread=False)
        command_service = create_command_service(conn)

        try:
            result = command_service.book_room(room, arrival, departure, client_id)
            if result["success"]:
                # Log booking success (exclude dates, client_id, other sensitive data)
                _logger.info("booking success")
                # Render confirmation page
                return render_template_string(
                    """\
<!doctype html>
<html>
<head><title>Booking Confirmation</title></head>
<body>
  <h1>Booking Confirmed</h1>
  <p>Your room has been booked successfully.</p>
  <ul>
    <li>Room: {{ room }}</li>
    <li>Arrival: {{ arrival }}</li>
    <li>Departure: {{ departure }}</li>
    <li>Client ID: {{ client_id }}</li>
  </ul>
  <a href="/booking">Make another booking</a>
  <br>
  <a href="/availability">Search availability</a>
</body>
</html>
""",
                    room=result["room"],
                    arrival=result["arrival"],
                    departure=result["departure"],
                    client_id=result["client_id"],
                )
            else:
                # Log booking failure (exclude dates, client_id, other sensitive data)
                _logger.error("booking failure")
                # Render error page
                return render_template_string(
                    """\
<!doctype html>
<html>
<head><title>Booking Failed</title></head>
<body>
  <h1>Booking Failed</h1>
  <p class="error">{{ error }}</p>
  <a href="/booking">Try again</a>
</body>
</html>
""",
                    error=result.get("error", "Unknown error"),
                )
        finally:
            conn.close()

    return app


def create_app_from_env() -> Flask:
    """Create the application wired to the SQLite database at DATABASE_PATH.

    The schema is created on startup using ``CREATE TABLE IF NOT EXISTS``,
    so existing rooms and reservations on a mounted volume are preserved
    when the container is replaced (AVAILABILITY-INFRA-001.2-S1).
    Configuration is read from the ``DATABASE_PATH`` environment variable
    (default: ``booking.db``).
    """
    db_path = os.environ.get("DATABASE_PATH", "booking.db")
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(name)s %(levelname)s %(message)s",
    )
    # Suppress Werkzeug access log entries (INFO level) so request query
    # parameters are not written to the log.  Werkzeug WARNING/ERROR entries
    # (e.g. connection errors) still propagate.
    logging.getLogger("werkzeug").setLevel(logging.WARNING)
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.executescript(_SCHEMA)
    conn.commit()
    registry = ReadRegistry(conn)
    service = QueryService(registry)
    return create_app(query_service=service)
