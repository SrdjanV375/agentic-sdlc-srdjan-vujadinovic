"""Flask application factory for CQRS Booking."""

import logging
import os
import sqlite3
from contextlib import closing

from flask import Flask, render_template, request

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


def create_app(
    query_service: QueryService | None, database_path: str | None = None
) -> Flask:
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
        room_filter = request.args.get("room") or None
        client_filter = request.args.get("client") or None
        queries = OverviewQueries(os.environ.get("DATABASE_PATH", "booking.db"))
        try:
            all_rooms = queries.rooms()
            reservation_list = queries.reservations(
                room=room_filter, client=client_filter
            )
        except sqlite3.Error:
            _logger.error("overview query failure", exc_info=False)
            return render_template("overview_error.html"), 503
        return render_template(
            "reservations.html",
            reservations=reservation_list,
            rooms=all_rooms,
            selected_room=room_filter,
            selected_client=client_filter,
        )

    @app.route("/availability")
    def availability():
        arrival = request.args.get("arrival")
        departure = request.args.get("departure")

        rooms = None
        error = None

        if arrival is not None or departure is not None:
            try:
                if query_service is not None:
                    rooms = query_service.find_available_rooms(arrival, departure)
                else:
                    with closing(sqlite3.connect(database_path)) as connection:
                        service = QueryService(ReadRegistry(connection))
                        rooms = service.find_available_rooms(arrival, departure)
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

        return render_template(
            "availability.html",
            arrival=arrival,
            departure=departure,
            rooms=rooms,
            error=error,
        )

    @app.route("/booking", methods=["GET"])
    def booking():
        return render_template("booking.html")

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
        conn = None
        try:
            conn = sqlite3.connect(db_path)
            command_service = create_command_service(conn)
            result = command_service.book_room(room, arrival, departure, client_id)
            if result["success"]:
                # Log booking success (exclude dates, client_id, other sensitive data)
                _logger.info("booking success")
                # Render confirmation page
                return render_template(
                    "confirmation.html",
                    room=result["room"],
                    arrival=result["arrival"],
                    departure=result["departure"],
                    client_id=result["client_id"],
                )
            else:
                # Log booking failure (exclude dates, client_id, other sensitive data)
                _logger.error("booking failure")
                # Render error page
                return render_template(
                    "booking_error.html",
                    error=result.get("error", "Unknown error"),
                )
        except sqlite3.Error:
            _logger.error("booking database failure", exc_info=False)
            return (
                render_template(
                    "booking_error.html", error="Booking failed. Please try again."
                ),
                503,
            )
        finally:
            if conn is not None:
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
    with closing(sqlite3.connect(db_path)) as connection:
        connection.executescript(_SCHEMA)
        connection.commit()
    return create_app(query_service=None, database_path=db_path)
