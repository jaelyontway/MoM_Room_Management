from app.square_service import catalog_display_when_variation_generic


def test_columbus_day_description_beats_regular():
    assert catalog_display_when_variation_generic(
        "Regular",
        "Columbus Day $92 special",
        "Columbus Day $92 special for 90 minutes",
    ) == "Columbus Day $92 special for 90 minutes"


def test_parent_name_when_no_description():
    assert catalog_display_when_variation_generic(
        "Regular", "Luxury $199", ""
    ) == "Luxury $199"


def test_keeps_named_variation():
    assert catalog_display_when_variation_generic(
        "Deep Tissue", "Massage", "Deep tissue work"
    ) == "Deep Tissue"


def test_eye_spa_parent():
    assert catalog_display_when_variation_generic("Regular", "Eye Spa", "") == "Eye Spa"
