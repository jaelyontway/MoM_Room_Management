from datetime import datetime, timedelta

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.database import Base
from app.models import RoomAssignment
from app.room_assigner import RoomAssigner


def test_room_assignment_joins_two_half_hour_gaps():
    tomorrow = datetime.now() + timedelta(days=1)
    day = tomorrow.replace(hour=0, minute=0, second=0, microsecond=0)
    date = day.date().isoformat()
    bookings = []

    def booking(bid, start, end, kind="single"):
        bookings.append({
            "booking_id": bid,
            "start_at": (day + timedelta(minutes=start)).isoformat(),
            "end_at": (day + timedelta(minutes=end)).isoformat(),
            "type": kind,
            "service": "Couples Massage" if kind == "couple" else "Deep Tissue Massage",
        })

    booking("before", 600, 690)
    booking("midday", 720, 810)
    booking("after", 840, 1260)
    booking("room3_before", 600, 720)
    booking("room3_after", 840, 1260)
    for room in ("0", "2", "4"):
        booking("block_" + room, 600, 1260)

    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine, autoflush=False) as db:
        pinned = {
            "before": "1", "after": "1", "room3_before": "3", "room3_after": "3",
            "block_0": "0", "block_2": "2", "block_4": "4",
        }
        db.add_all([
            RoomAssignment(booking_id=bid, room=room, assigned_by="manager", date=date)
            for bid, room in pinned.items()
        ])
        db.commit()

        assigner = RoomAssigner(db)
        result = {b["booking_id"]: b["room"] for b in assigner.assign_rooms(bookings, date)}
        assert result == {**pinned, "midday": "3"}
        assert db.get(RoomAssignment, "midday").room == "3"

        db.get(RoomAssignment, "midday").room = "1"
        db.commit()
        result = {
            b["booking_id"]: b["room"]
            for b in assigner.assign_rooms(bookings, date, freeze_room_booking_ids={"midday"})
        }
        assert result == {**pinned, "midday": "1"}
        assert db.get(RoomAssignment, "midday").room == "1"


def test_couple_capacity_preserves_original_start_times():
    assigner = RoomAssigner(None)
    empty = {str(room): [] for room in range(7)}
    window = (0, 10800)
    assert not assigner._keeps_couple_capacity(empty, {**empty, "2": [(3600, 5400)]}, window)
    assert assigner._keeps_couple_capacity(
        {**empty, "5": [(3600, 5400)]}, {**empty, "6": [(3600, 5400)]}, window,
    )


def test_couple_rebalance_keeps_back_walking_single_in_bar_room(monkeypatch):
    date = "2026-12-12"

    def booking(bid, start, end, room, **fields):
        return {
            "booking_id": bid,
            "start_at": f"{date}T{start}",
            "end_at": f"{date}T{end}",
            "room": room,
            "type": "single",
            **fields,
        }

    back_walking = booking("back_walking", "11:00", "12:00", "1", customer_note="Back walking")
    single = booking("single", "11:30", "13:00", "5")
    couple = booking("couple", "12:00", "13:00", "UNASSIGNED", type="couple")
    pinned = [booking(room, "11:00", "13:00", room) for room in ("0", "2", "3", "4", "6")]
    bookings = [back_walking, single, couple, *pinned]
    locked_ids = {b["booking_id"] for b in pinned}
    assigner = RoomAssigner(None)
    monkeypatch.setattr(assigner, "_persist_auto_assignment", lambda *_: None)

    assert not assigner._rebalance_one_unassigned_couple(bookings, locked_ids, set(), {}, date)
    assert (back_walking["room"], single["room"], couple["room"]) == ("1", "5", "UNASSIGNED")

    # Rm3 now fits the bar appointment, but is still unavailable to the longer single.
    pinned[2]["start_at"] = f"{date}T12:00"
    assert assigner._rebalance_one_unassigned_couple(bookings, locked_ids, set(), {}, date)
    assert (back_walking["room"], single["room"], couple["room"]) == ("3", "1", "5")


def test_gap_optimizer_moves_back_to_back_pair_for_earlier_90_minute_slot(monkeypatch):
    date = (datetime.now() + timedelta(days=1)).date().isoformat()

    def booking(bid, room, start, end):
        return {
            "booking_id": bid,
            "start_at": f"{date}T{start}",
            "end_at": f"{date}T{end}",
            "room": room,
            "type": "single",
        }

    fixed = [
        booking("early_1", "1", "10:00", "15:30"),
        booking("early_3", "3", "10:00", "16:30"),
        *[booking(room, room, "10:00", "21:00") for room in ("0", "2", "4", "5", "6")],
    ]
    first = booking("first", "1", "16:30", "17:30")
    second = booking("second", "1", "17:30", "19:00")
    bookings = [*fixed, first, second]
    locked_ids = {b["booking_id"] for b in fixed}
    engine = create_engine("sqlite:///:memory:")
    with Session(engine) as db:
        assigner = RoomAssigner(db)
        monkeypatch.setattr(assigner, "_persist_auto_assignment", lambda *_: None)
        for locked in (first, second):
            assigner._optimize_room_gaps(bookings, locked_ids | {locked["booking_id"]}, {}, date)
            assert locked["room"] == "1"
            first["room"] = second["room"] = "1"

        assigner._optimize_room_gaps(bookings, locked_ids, {}, date)
        assert (first["room"], second["room"]) == ("3", "3")


def test_gap_optimizer_can_split_facial_and_preserves_explicit_same_room():
    from types import SimpleNamespace

    from app.room_occupancy import physical_busy_segments_ts

    date = (datetime.now() + timedelta(days=1)).date().isoformat()

    def booking(bid, room, start, end, service=""):
        return {"booking_id": bid, "room": room, "start_at": f"{date}T{start}",
                "end_at": f"{date}T{end}", "type": "single", "service": service}

    fixed = [
        booking("early_4", "4", "10:00", "16:00"),
        booking("late_4", "4", "20:00", "21:00"),
        booking("early_3", "3", "10:00", "17:05"),
        booking("late_3", "3", "18:00", "21:00"),
        *[booking(room, room, "10:00", "21:00") for room in ("0", "1", "2", "5", "6")],
    ]
    package = booking("package", "4", "16:00", "18:00", "Deep Tissue Massage, Basic Facial")
    locked = {b["booking_id"] for b in fixed}
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        saved = RoomAssignment(booking_id="package", date=date, room="4", assigned_by="auto")
        db.add(saved)
        db.commit()
        assigner = RoomAssigner(db)
        assigner._optimize_room_gaps([*fixed, package], locked, {}, date)
        assert saved.auto_facial_room == "3"
        segments = physical_busy_segments_ts(package, None)
        start = datetime.fromisoformat(f"{date}T16:00").timestamp()
        assert segments == [("4", start, start + 65 * 60), ("3", start + 65 * 60, start + 7200)]

        package.pop("auto_facial_room")
        override = SimpleNamespace(facial_portion_room="SAME")
        assigner._optimize_room_gaps([*fixed, package], locked, {"package": override}, date)
        assert "auto_facial_room" not in package
        assert physical_busy_segments_ts({**package, "auto_facial_room": "3"}, override) == [
            ("4", start, start + 7200)
        ]


def test_standard_facial_packages_reserve_each_room_for_its_service_minutes():
    from types import SimpleNamespace

    from app.room_occupancy import physical_busy_segments_ts

    start = datetime(2026, 12, 12, 17)
    cases = [
        ("Deep Tissue Massage, Basic Facial", 90, 55),
        ("Relax Package - Basic Facial w 60 min Massage", 60, 55),
        ("Deep Tissue Massage, Custom Facial", 60, 85),
    ]
    for service, massage, facial in cases:
        finish = start + timedelta(minutes=massage + facial)
        booking = {
            "room": "4",
            "start_at": start.isoformat(),
            "end_at": finish.isoformat(),
            "type": "single",
            "service": service,
        }
        for order, first_room, second_room, first_minutes in (
            ("end", "4", "2", massage),
            ("start", "2", "4", facial),
        ):
            override = SimpleNamespace(facial_portion_room="2", facial_at=order)
            split = (start + timedelta(minutes=first_minutes)).timestamp()
            assert physical_busy_segments_ts(booking, override) == [
                (first_room, start.timestamp(), split),
                (second_room, split, finish.timestamp()),
            ]
