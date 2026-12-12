from app.room_photo_import import (
    GreenMark,
    _is_handwriting_pixel,
    match_marks_to_events,
    normalize_room_token,
    parse_header_columns,
    square_orig_initials,
    y_to_minutes,
)


def test_square_orig_initials():
    assert square_orig_initials("Hongxia Shaw") == "HS"
    assert square_orig_initials("Jenny L") == "JL"
    assert square_orig_initials("Cassey T") == "CT"
    assert square_orig_initials("Ruby Rz") == "RR"
    assert square_orig_initials("May L") == "ML"
    assert square_orig_initials("Ellen M") == "EM"


def test_handwriting_pixel_accepts_colored_pens_not_pastels():
    assert _is_handwriting_pixel(40, 110, 50)  # green pen
    assert _is_handwriting_pixel(40, 70, 160)  # blue pen
    assert _is_handwriting_pixel(170, 40, 40)  # red pen
    assert not _is_handwriting_pixel(250, 245, 210)  # pale yellow block
    assert not _is_handwriting_pixel(40, 40, 40)  # printed gray text


def test_normalize_room_token_couple_combo():
    assert normalize_room_token("0+2") == "02D"
    assert normalize_room_token("02C") == "02D"
    assert normalize_room_token("02D") == "02D"
    assert normalize_room_token("5") == "5"
    assert normalize_room_token("?") is None


def test_header_fills_missing_jl_gap():
    words = [
        {"text": "HS", "x": 79, "y": 163, "w": 21, "h": 13},
        {"text": "EM", "x": 157, "y": 163, "w": 23, "h": 13},
        {"text": "LI", "x": 202, "y": 163, "w": 12, "h": 13},
        {"text": "ML", "x": 237, "y": 163, "w": 23, "h": 13},
        {"text": "CT", "x": 438, "y": 163, "w": 21, "h": 13},
    ]
    cols = parse_header_columns(words, ["HS", "JL", "EM", "LI", "ML", "CT"], [])
    labels = [c[0] for c in cols]
    assert "JL" in labels
    assert labels.index("JL") == labels.index("HS") + 1


def test_y_to_minutes_interpolates():
    axis = [(9 * 60, 228.0), (10 * 60, 342.0), (11 * 60, 456.0)]
    assert y_to_minutes(228.0, axis) == 540
    assert y_to_minutes(342.0, axis) == 600
    mid = y_to_minutes(285.0, axis)
    assert mid is not None and 560 <= mid <= 580


def _ev(bid, ori, start_h, start_m, room, typ="single", customer="Pat"):
    return {
        "booking_id": bid,
        "original_therapist": ori,
        "start_at": f"2026-10-24T{start_h:02d}:{start_m:02d}:00",
        "end_at": f"2026-10-24T{start_h + 1:02d}:{start_m:02d}:00",
        "room": room,
        "type": typ,
        "customer": customer,
        "service": "Swedish Massage",
    }


def test_match_applies_0plus2_to_couple_and_skips_empty_column():
    events = [
        _ev("c1", "Jenny L", 10, 0, "5", typ="couple", customer="Jennifer"),
        _ev("s1", "Cassey T", 9, 0, "1", customer="Mike"),
    ]
    columns = [("JL", 118.0, 22.0), ("CT", 438.0, 22.0), ("HS", 79.0, 22.0)]
    axis = [(540, 228.0), (600, 342.0), (660, 456.0)]
    marks = [
        GreenMark(100, 370, 140, 420, 118, 385, "0", 0.7),
        GreenMark(150, 380, 175, 410, 162, 395, "+", 0.6),
        GreenMark(180, 375, 220, 425, 200, 395, "2", 0.7),
        GreenMark(430, 260, 480, 340, 450, 290, "3", 0.8),
        GreenMark(70, 560, 110, 610, 85, 580, "5", 0.7),  # HS empty 12pm
    ]
    result = match_marks_to_events(events, columns, marks, axis)
    rooms = {a.booking_id: a.room for a in result.applied}
    assert rooms.get("c1") == "02D"
    assert rooms.get("s1") == "3"
    overlay_rooms = {o.get("booking_id"): o.get("room") for o in result.overlays if o.get("booking_id")}
    assert overlay_rooms.get("c1") == "02D"
    assert overlay_rooms.get("s1") == "3"
    kinds = {r.kind for r in result.review}
    assert "open_slot" in kinds or "couple_add" in kinds
    assert all(a.booking_id != "ghost" for a in result.applied)


def test_match_conflict_listed_but_still_applied():
    events = [
        _ev("a", "Ellen M", 10, 0, "4", customer="Carolyn"),
        _ev("b", "Tina R", 10, 0, "6", typ="couple", customer="Reginald"),
    ]
    columns = [("EM", 157.0, 22.0), ("TR", 398.0, 22.0)]
    axis = [(540, 228.0), (600, 342.0), (660, 456.0)]
    marks = [
        GreenMark(140, 350, 180, 420, 157, 380, "6", 0.8),
        GreenMark(380, 350, 430, 420, 398, 380, "6", 0.8),
    ]
    result = match_marks_to_events(events, columns, marks, axis)
    assert {a.room for a in result.applied} == {"6"} or (
        any(a.room == "6" for a in result.applied) and any(a.booking_id == "b" for a in result.unchanged)
    )
    assert any(r.kind == "conflict" for r in result.review)


def test_adjacent_digits_do_not_glue_into_511():
    events = [
        _ev("a", "Ellen M", 10, 0, "4", customer="Jennifer"),
        _ev("b", "May L", 10, 0, "2", customer="Lena"),
        _ev("c", "Cassey T", 10, 0, "3", customer="Mike"),
    ]
    columns = [("EM", 157.0, 22.0), ("ML", 237.0, 22.0), ("CT", 438.0, 22.0)]
    axis = [(540, 228.0), (600, 342.0), (660, 456.0)]
    marks = [
        GreenMark(140, 350, 175, 420, 157, 380, "5", 0.8),
        GreenMark(220, 350, 250, 410, 237, 380, "1", 0.8),
        GreenMark(420, 350, 455, 415, 438, 380, "1", 0.8),
    ]
    result = match_marks_to_events(events, columns, marks, axis)
    rooms = {a.booking_id: a.room for a in result.applied + result.unchanged}
    assert rooms.get("a") == "5"
    assert rooms.get("b") == "1"
    assert rooms.get("c") == "1"
    glued = [o for o in result.overlays if "511" in str(o.get("room") or "") + str(o.get("raw") or "")]
    assert glued == []
