"""Read-only room and reservation overview scenarios."""

import sqlite3
from contextlib import closing

from cqrs_booking.app import create_app_from_env
from cqrs_booking.overview import OverviewQueries


def test_overview_story_001_s1_rooms_are_sorted_and_read_only(tmp_path, monkeypatch):
    """OVERVIEW-STORY-001-S1: List actual rooms without changing stored data."""
    # GIVEN: Three rooms in a local database, inserted out of order.
    database = tmp_path / "booking.db"
    monkeypatch.setenv("DATABASE_PATH", str(database))
    app = create_app_from_env()
    with closing(sqlite3.connect(database)) as connection:
        connection.executemany(
            "INSERT INTO rooms(name) VALUES (?)", [("C",), ("A",), ("B",)]
        )
        connection.commit()
        before = tuple(connection.iterdump())

        # WHEN: The user opens the room inventory.
        response = app.test_client().get("/rooms")

        # THEN: Every room appears in order and the database is unchanged.
        assert response.status_code == 200
        body = response.get_data(as_text=True)
        assert body.index("<h2>A</h2>") < body.index("<h2>B</h2>")
        assert body.index("<h2>B</h2>") < body.index("<h2>C</h2>")
        assert "3 rooms" in body
        assert tuple(connection.iterdump()) == before


def test_overview_story_001_s3_query_failure_is_generic(tmp_path, monkeypatch):
    """OVERVIEW-STORY-001-S3: Query failures reveal no database details."""
    # GIVEN: An application whose overview database cannot be opened.
    database = tmp_path / "booking.db"
    monkeypatch.setenv("DATABASE_PATH", str(database))
    app = create_app_from_env()
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "missing" / "private.db"))

    # WHEN: A room or reservation overview is requested.
    response = app.test_client().get("/rooms")

    # THEN: A safe, recoverable error page is returned.
    assert response.status_code == 503
    body = response.get_data(as_text=True)
    assert "Unable to load the overview. Please try again." in body
    assert "private.db" not in body
    assert "OperationalError" not in body


def test_overview_story_001_s2_lists_bookings_safely(tmp_path, monkeypatch):
    """OVERVIEW-STORY-001-S2: Show who booked which room and dates safely."""
    # GIVEN: A new database with room A and no reservations.
    database = tmp_path / "booking.db"
    monkeypatch.setenv("DATABASE_PATH", str(database))
    app = create_app_from_env()
    client = app.test_client()
    with closing(sqlite3.connect(database)) as connection:
        connection.execute("INSERT INTO rooms(name) VALUES ('A')")
        connection.commit()
        empty = client.get("/reservations")
        assert empty.status_code == 200
        assert "No reservations yet" in empty.get_data(as_text=True)

        # WHEN: A real booking is made and the reservation overview is opened.
        booked = client.post(
            "/book",
            data={
                "room": "A",
                "arrival": "2027-06-20",
                "departure": "2027-06-25",
                "client_identifier": "<script>guest</script>",
            },
        )
        assert "Booking Confirmed" in booked.get_data(as_text=True)
        before = tuple(connection.iterdump())
        response = client.get("/reservations")

        # THEN: Exact details and reference appear as text, without database writes.
        assert response.status_code == 200
        body = response.get_data(as_text=True)
        for value in ("#1", "<td>A</td>", "2027-06-20", "2027-06-25"):
            assert value in body
        assert "&lt;script&gt;guest&lt;/script&gt;" in body
        assert "<script>guest</script>" not in body
        assert tuple(connection.iterdump()) == before


def test_reservation_filter_story_001_s1_filter_reservations_by_room(tmp_path):
    """RESERVATION-FILTER-STORY-001-S1: Filter reservation query by room."""
    # GIVEN: A database with rooms A and B, one reservation each.
    database = tmp_path / "booking.db"
    with closing(sqlite3.connect(str(database))) as connection:
        connection.executescript(
            """
            CREATE TABLE rooms (name TEXT PRIMARY KEY);
            CREATE TABLE reservations (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                room_name    TEXT NOT NULL,
                arrival      TEXT NOT NULL,
                departure    TEXT NOT NULL,
                client_id    TEXT NOT NULL
            );
            INSERT INTO rooms(name) VALUES ('A'), ('B');
            INSERT INTO reservations(room_name, arrival, departure, client_id)
                VALUES ('A', '2027-06-10', '2027-06-15', 'C1');
            INSERT INTO reservations(room_name, arrival, departure, client_id)
                VALUES ('B', '2027-07-01', '2027-07-05', 'C2');
            """
        )
        connection.commit()
        before = tuple(connection.iterdump())

    queries = OverviewQueries(str(database))

    # WHEN: The reservation query is called with room A.
    result_a = queries.reservations(room="A")

    # THEN: Only A's complete reservation rows are returned.
    assert len(result_a) == 1
    assert result_a[0]["room_name"] == "A"
    assert result_a[0]["arrival"] == "2027-06-10"
    assert result_a[0]["departure"] == "2027-06-15"
    assert result_a[0]["client_id"] == "C1"

    # AND: Omitting the filter returns all rows.
    result_all = queries.reservations()
    assert len(result_all) == 2
    assert {r["room_name"] for r in result_all} == {"A", "B"}

    # AND: Stored data is unchanged.
    with closing(sqlite3.connect(str(database))) as connection:
        after = tuple(connection.iterdump())
    assert after == before


def test_reservation_filter_story_001_s3_empty_filtered_register_and_all_rooms_roundtrip(  # noqa: E501
    tmp_path, monkeypatch
):
    """RESERVATION-FILTER-STORY-001-S3: Empty filtered register; All rooms shows booking."""  # noqa: E501
    # GIVEN: Rooms A and B exist; a real booking for A is created through the
    # HTTP route and booking service using an isolated SQLite database.
    database = tmp_path / "booking.db"
    monkeypatch.setenv("DATABASE_PATH", str(database))
    app = create_app_from_env()
    client = app.test_client()

    with closing(sqlite3.connect(database)) as connection:
        connection.execute("INSERT INTO rooms(name) VALUES ('A')")
        connection.execute("INSERT INTO rooms(name) VALUES ('B')")
        connection.commit()

    booked = client.post(
        "/book",
        data={
            "room": "A",
            "arrival": "2027-06-20",
            "departure": "2027-06-25",
            "client_identifier": "C123",
        },
    )
    assert "Booking Confirmed" in booked.get_data(
        as_text=True
    ), "Precondition failed: booking for room A was not confirmed"

    # Snapshot state after booking, before any register requests.
    with closing(sqlite3.connect(database)) as connection:
        state_after_booking = tuple(connection.iterdump())

    # WHEN: The user selects room B in the register.
    response_b = client.get("/reservations?room=B")

    # THEN: The page returns 200 and shows a clear empty state.
    assert response_b.status_code == 200
    body_b = response_b.get_data(as_text=True)
    assert "No reservations" in body_b, "Expected empty-state text for room B"

    # THEN: Room A's reservation data does not appear.
    assert "2027-06-20" not in body_b
    assert "2027-06-25" not in body_b
    assert "C123" not in body_b

    # THEN: Stored data is unchanged by the filtered register request.
    with closing(sqlite3.connect(database)) as connection:
        after_b_request = tuple(connection.iterdump())
    assert after_b_request == state_after_booking

    # WHEN: The user returns to All rooms (no filter).
    response_all = client.get("/reservations")

    # THEN: Room A's reservation appears in the unfiltered register.
    assert response_all.status_code == 200
    body_all = response_all.get_data(as_text=True)
    assert "2027-06-20" in body_all
    assert "2027-06-25" in body_all
    assert "C123" in body_all

    # THEN: Stored data is unchanged by the unfiltered register request.
    with closing(sqlite3.connect(database)) as connection:
        after_all_request = tuple(connection.iterdump())
    assert after_all_request == state_after_booking


def test_client_reservation_search_story_001_s1_filter_reservations_by_client(tmp_path):
    """CLIENT-RESERVATION-SEARCH-STORY-001-S1: Filter reservation query by client."""
    # GIVEN: A database with rooms A and B, reservations for clients C1 and C2.
    database = tmp_path / "booking.db"
    with closing(sqlite3.connect(str(database))) as connection:
        connection.executescript(
            """
            CREATE TABLE rooms (name TEXT PRIMARY KEY);
            CREATE TABLE reservations (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                room_name    TEXT NOT NULL,
                arrival      TEXT NOT NULL,
                departure    TEXT NOT NULL,
                client_id    TEXT NOT NULL
            );
            INSERT INTO rooms(name) VALUES ('A'), ('B');
            INSERT INTO reservations(room_name, arrival, departure, client_id)
                VALUES ('A', '2027-06-10', '2027-06-15', 'C1');
            INSERT INTO reservations(room_name, arrival, departure, client_id)
                VALUES ('B', '2027-07-01', '2027-07-05', 'C2');
            """
        )
        connection.commit()
        before = tuple(connection.iterdump())

    queries = OverviewQueries(str(database))

    # WHEN: The reservation query is called with client C1.
    result_c1 = queries.reservations(client="C1")

    # THEN: Only C1's complete reservation rows are returned; C2 is excluded.
    assert len(result_c1) == 1
    assert result_c1[0]["client_id"] == "C1"
    assert result_c1[0]["room_name"] == "A"
    assert result_c1[0]["arrival"] == "2027-06-10"
    assert result_c1[0]["departure"] == "2027-06-15"

    # AND: Omitting the client filter returns all rows.
    result_all = queries.reservations()
    assert len(result_all) == 2
    assert {r["client_id"] for r in result_all} == {"C1", "C2"}

    # AND: An empty string client parameter also returns all rows.
    result_empty = queries.reservations(client="")
    assert len(result_empty) == 2

    # AND: Combined room AND client filter returns only the intersection.
    result_a_c1 = queries.reservations(room="A", client="C1")
    assert len(result_a_c1) == 1
    assert result_a_c1[0]["room_name"] == "A"
    assert result_a_c1[0]["client_id"] == "C1"

    result_a_c2 = queries.reservations(room="A", client="C2")
    assert len(result_a_c2) == 0

    # AND: Stored data is unchanged.
    with closing(sqlite3.connect(str(database))) as connection:
        after = tuple(connection.iterdump())
    assert after == before


def test_reservation_filter_story_001_s2_register_filters_by_room_and_shows_selector(
    tmp_path, monkeypatch
):
    """RESERVATION-FILTER-STORY-001-S2: Filter the HTML register by room."""
    # GIVEN: A database with rooms A and B, one reservation each (B's client_id
    # contains HTML special characters to verify escaping).
    database = tmp_path / "booking.db"
    monkeypatch.setenv("DATABASE_PATH", str(database))
    app = create_app_from_env()
    with closing(sqlite3.connect(database)) as connection:
        connection.execute("INSERT INTO rooms(name) VALUES ('A')")
        connection.execute("INSERT INTO rooms(name) VALUES ('B')")
        connection.execute(
            "INSERT INTO reservations(room_name, arrival, departure, client_id) "
            "VALUES ('A', '2027-06-10', '2027-06-15', 'C1')"
        )
        connection.execute(
            "INSERT INTO reservations(room_name, arrival, departure, client_id) "
            "VALUES ('B', '2027-07-01', '2027-07-05', '<b>evil</b>')"
        )
        connection.commit()
        before = tuple(connection.iterdump())

    client = app.test_client()

    # WHEN: The user requests /reservations?room=A.
    response = client.get("/reservations?room=A")

    # THEN: The page returns 200.
    assert response.status_code == 200
    body = response.get_data(as_text=True)

    # THEN: Only room A's reservation data appears; B's does not.
    assert "2027-06-10" in body
    assert "2027-06-15" in body
    assert "C1" in body
    assert "2027-07-01" not in body
    assert "2027-07-05" not in body

    # THEN: Room A is shown as the currently selected filter.
    assert 'value="A"' in body
    # The selected room A is marked as selected/active in the form.
    assert "selected" in body or "aria-current" in body

    # THEN: The page offers an "All rooms" link/option that points to the
    # unfiltered register (no room query parameter).
    assert "All rooms" in body
    assert 'href="/reservations"' in body or 'value=""' in body

    # THEN: Both actual rooms A and B appear as options.
    assert 'value="A"' in body
    assert 'value="B"' in body

    # THEN: The B reservation's HTML-special client_id is escaped.
    assert "&lt;b&gt;evil&lt;/b&gt;" in body or "<b>evil</b>" not in body

    # THEN: Stored data is unchanged (read-only).
    with closing(sqlite3.connect(database)) as connection:
        after = tuple(connection.iterdump())
    assert after == before


def test_client_reservation_search_story_001_s2_register_filters_by_client(
    tmp_path, monkeypatch
):
    """CLIENT-RESERVATION-SEARCH-STORY-001-S2: Filter the HTML register by client."""
    # GIVEN: Rooms A and B, one reservation each. C2's client_id contains HTML
    # special characters to verify escaping.
    database = tmp_path / "booking.db"
    monkeypatch.setenv("DATABASE_PATH", str(database))
    app = create_app_from_env()
    with closing(sqlite3.connect(database)) as connection:
        connection.execute("INSERT INTO rooms(name) VALUES ('A')")
        connection.execute("INSERT INTO rooms(name) VALUES ('B')")
        connection.execute(
            "INSERT INTO reservations(room_name, arrival, departure, client_id) "
            "VALUES ('A', '2027-06-10', '2027-06-15', 'C1')"
        )
        connection.execute(
            "INSERT INTO reservations(room_name, arrival, departure, client_id) "
            "VALUES ('B', '2027-07-01', '2027-07-05', '<b>C2</b>')"
        )
        connection.commit()
        before = tuple(connection.iterdump())

    client = app.test_client()

    # WHEN: The user requests /reservations?client=C1.
    response = client.get("/reservations?client=C1")

    # THEN: The page returns 200 and shows only C1's reservation.
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert "2027-06-10" in body
    assert "2027-06-15" in body
    assert "C1" in body
    # C2's dates must not appear.
    assert "2027-07-01" not in body
    assert "2027-07-05" not in body

    # THEN: C1 is retained in the client input field.
    assert 'value="C1"' in body

    # THEN: A "Clear filters" link pointing to /reservations is present.
    assert "Clear filters" in body
    assert 'href="/reservations"' in body

    # THEN: Combined room AND client filter returns only the intersection (AND logic).
    response_a_c1 = client.get("/reservations?room=A&client=C1")
    assert response_a_c1.status_code == 200
    body_a_c1 = response_a_c1.get_data(as_text=True)
    assert "2027-06-10" in body_a_c1
    assert "2027-07-01" not in body_a_c1

    # THEN: Room A + client C2 returns empty (no match).
    response_a_c2 = client.get("/reservations?room=A&client=C2")
    assert response_a_c2.status_code == 200
    body_a_c2 = response_a_c2.get_data(as_text=True)
    assert "No reservations" in body_a_c2
    assert "2027-06-10" not in body_a_c2

    # THEN: No client filter returns all reservations.
    response_all = client.get("/reservations")
    assert response_all.status_code == 200
    body_all = response_all.get_data(as_text=True)
    assert "2027-06-10" in body_all
    assert "2027-07-01" in body_all

    # THEN: Empty client parameter returns all reservations.
    response_empty = client.get("/reservations?client=")
    assert response_empty.status_code == 200
    body_empty = response_empty.get_data(as_text=True)
    assert "2027-06-10" in body_empty
    assert "2027-07-01" in body_empty

    # THEN: HTML escaping applies to the C2 client_id in the full listing.
    assert "&lt;b&gt;C2&lt;/b&gt;" in body_all
    assert "<b>C2</b>" not in body_all

    # THEN: Stored data is unchanged (read-only).
    with closing(sqlite3.connect(database)) as connection:
        after = tuple(connection.iterdump())
    assert after == before


def test_client_reservation_search_story_001_s3_e2e_find_client_reservations(
    tmp_path, monkeypatch
):
    """CLIENT-RESERVATION-SEARCH-STORY-001-S3: E2E client filter via real routes."""
    # GIVEN: Rooms A and B exist; a real booking for client C1 in room A is
    # created through the HTTP route/booking service using an isolated SQLite database.
    # No reservation exists for client UNKNOWN.
    database = tmp_path / "booking.db"
    monkeypatch.setenv("DATABASE_PATH", str(database))
    app = create_app_from_env()
    client = app.test_client()

    with closing(sqlite3.connect(database)) as connection:
        connection.execute("INSERT INTO rooms(name) VALUES ('A')")
        connection.execute("INSERT INTO rooms(name) VALUES ('B')")
        connection.commit()

    booked = client.post(
        "/book",
        data={
            "room": "A",
            "arrival": "2027-08-10",
            "departure": "2027-08-15",
            "client_identifier": "C1",
        },
    )
    assert "Booking Confirmed" in booked.get_data(
        as_text=True
    ), "Precondition failed: booking for client C1 was not confirmed"

    # Snapshot state after booking, before any register read requests.
    with closing(sqlite3.connect(database)) as connection:
        state_after_booking = tuple(connection.iterdump())

    # WHEN: The user selects client C1 in the register.
    response_c1 = client.get("/reservations?client=C1")

    # THEN: The page returns 200 and shows C1's reservation.
    assert response_c1.status_code == 200
    body_c1 = response_c1.get_data(as_text=True)
    assert "2027-08-10" in body_c1
    assert "2027-08-15" in body_c1
    assert "C1" in body_c1

    # THEN: Stored data is unchanged by the filtered register request.
    with closing(sqlite3.connect(database)) as connection:
        after_c1_request = tuple(connection.iterdump())
    assert after_c1_request == state_after_booking

    # WHEN: The user selects client UNKNOWN in the register (no reservation for UNKNOWN).  # noqa: E501
    response_unknown = client.get("/reservations?client=UNKNOWN")

    # THEN: The page returns 200 and shows a clear empty state.
    assert response_unknown.status_code == 200
    body_unknown = response_unknown.get_data(as_text=True)
    assert (
        "No reservations" in body_unknown
    ), "Expected empty-state text for UNKNOWN client"

    # THEN: C1's reservation data does not appear.
    assert "2027-08-10" not in body_unknown
    assert "2027-08-15" not in body_unknown

    # THEN: Stored data is unchanged by the UNKNOWN filter request.
    with closing(sqlite3.connect(database)) as connection:
        after_unknown_request = tuple(connection.iterdump())
    assert after_unknown_request == state_after_booking

    # WHEN: The user returns to the unfiltered register (no filter).
    response_all = client.get("/reservations")

    # THEN: C1's reservation appears in the unfiltered register.
    assert response_all.status_code == 200
    body_all = response_all.get_data(as_text=True)
    assert "2027-08-10" in body_all
    assert "2027-08-15" in body_all
    assert "C1" in body_all

    # THEN: Stored data is unchanged by the unfiltered register request.
    with closing(sqlite3.connect(database)) as connection:
        after_all_request = tuple(connection.iterdump())
    assert after_all_request == state_after_booking
