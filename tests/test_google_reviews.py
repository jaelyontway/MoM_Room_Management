import csv
import io
import json
import zipfile
from pathlib import Path

from app.google_reviews import (
    lookup_for_customer,
    merge_records,
    name_key,
    parse_csv_bytes,
    parse_json_bytes,
    parse_upload,
    parse_zip_bytes,
    public_index,
)


def test_name_key_matches_square_initial():
    assert name_key("Paul Thompson") == "paul|t"
    assert name_key("Paul T.") == "paul|t"
    assert name_key("Paul T") == "paul|t"


def test_skip_anonymous_google_user():
    raw = json.dumps(
        {
            "reviews": [
                {
                    "reviewer": {"displayName": "A Google User"},
                    "starRating": "FIVE",
                    "comment": "Great",
                }
            ]
        }
    ).encode("utf-8")
    assert parse_json_bytes(raw) == []


def test_parse_gbp_json_and_lookup():
    raw = json.dumps(
        {
            "reviews": [
                {
                    "reviewer": {"displayName": "Paul Thompson"},
                    "starRating": "FIVE",
                    "comment": "Best massage in town",
                    "createTime": "2024-05-01T12:00:00Z",
                    "reviewReply": {"comment": "Thank you Paul!"},
                },
                {
                    "reviewer": {"displayName": "Jane Doe"},
                    "starRating": "FOUR",
                    "comment": "Nice",
                    "createTime": "2023-01-01T12:00:00Z",
                },
            ]
        }
    ).encode("utf-8")
    recs = parse_json_bytes(raw)
    merged = merge_records(recs)
    idx = public_index({"reviews": merged, "count": len(merged)})
    hit = lookup_for_customer("Paul T.", idx)
    assert hit is not None
    assert hit["stars"] == 5
    assert hit["comment"] == "Best massage in town"
    assert hit["reply"] == "Thank you Paul!"
    couple = lookup_for_customer("Jane Doe & John Smith", idx)
    assert couple is not None
    assert couple["stars"] == 4


def test_parse_csv_headers():
    buf = io.StringIO()
    w = csv.DictWriter(
        buf,
        fieldnames=["Reviewer name", "Star rating", "Review comment", "Review reply", "Review date"],
    )
    w.writeheader()
    w.writerow(
        {
            "Reviewer name": "Sam Lee",
            "Star rating": "5",
            "Review comment": "Loved it",
            "Review reply": "Thanks Sam",
            "Review date": "2024-06-02",
        }
    )
    recs = parse_csv_bytes(buf.getvalue().encode("utf-8"))
    assert len(recs) == 1
    assert recs[0]["stars"] == 5
    assert recs[0]["reply"] == "Thanks Sam"
    assert recs[0]["key"] == "sam|l"


def test_merge_keeps_newest_per_name_key():
    recs = merge_records(
        [
            {
                "name": "Paul T",
                "key": "paul|t",
                "stars": 3,
                "comment": "old",
                "reply": "",
                "date": "2020-01-01",
            },
            {
                "name": "Paul Thompson",
                "key": "paul|t",
                "stars": 5,
                "comment": "new",
                "reply": "Thanks",
                "date": "2024-01-01",
            },
        ]
    )
    assert len(recs) == 1
    assert recs[0]["stars"] == 5
    assert recs[0]["comment"] == "new"


def test_zip_reads_reviews_json_not_unrelated_json():
    mem = io.BytesIO()
    with zipfile.ZipFile(mem, "w") as zf:
        zf.writestr("Takeout/Chrome/History.json", json.dumps({"visits": [1, 2, 3]}))
        zf.writestr(
            "Takeout/Google Business Profile/reviews.json",
            json.dumps(
                [
                    {
                        "reviewer": {"displayName": "Mia Chen"},
                        "starRating": "FIVE",
                        "comment": "Wonderful",
                        "reviewReply": {"comment": "See you soon"},
                    }
                ]
            ),
        )
    recs = parse_zip_bytes(mem.getvalue())
    assert len(recs) == 1
    assert recs[0]["name"] == "Mia Chen"
    assert recs[0]["reply"] == "See you soon"
    uploaded = parse_upload("takeout.zip", mem.getvalue())
    assert len(uploaded) == 1


XLSX = Path(r"c:\Users\berns\OneDrive\Spa\Massage_on_Main_Google_Reviews.xlsx")


def test_parse_massage_on_main_xlsx():
    if not XLSX.is_file():
        return
    recs = parse_upload(XLSX.name, XLSX.read_bytes())
    assert len(recs) > 2000
    merged = merge_records(recs)
    idx = public_index({"reviews": merged, "count": len(merged)})
    hit = lookup_for_customer("Gladys Cabanas", idx)
    assert hit is not None
    assert hit["stars"] == 1
    assert "disappointed" in (hit.get("reply") or "").lower()
    assert (hit.get("date") or "").startswith("20")


def test_last_name_collision_does_not_match():
    idx = public_index(
        {
            "reviews": [
                {
                    "key": "russell|h",
                    "name": "Russell Houser",
                    "stars": 5,
                    "comment": "Great",
                    "reply": "",
                    "date": "2024-01-01",
                }
            ],
            "count": 1,
        }
    )
    assert lookup_for_customer("Russell Harris", idx) is None
    assert lookup_for_customer("Russell H.", idx) is not None
    assert lookup_for_customer("Paul T.", public_index({"reviews": [{"key": "paul|t", "name": "Paul Thompson", "stars": 5, "comment": "", "reply": "", "date": ""}], "count": 1})) is not None
