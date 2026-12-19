import math
from types import SimpleNamespace as NS
from datetime import datetime, timezone
from app.matching import haversine_km, score_profile, nearest, age_fit

def prof(**kw):
    base = dict(sport="Football", position="Striker", age=17, district="Mysuru", skill_level="intermediate",
                achievements="District trophy", video_url="https://example.com/v", lat=12.2958, lng=76.6394,
                updated_at=datetime(2026, 1, 1, tzinfo=timezone.utc))
    base.update(kw)
    return NS(**base)

def test_haversine_bengaluru_to_mysuru_is_about_125_km():
    d = haversine_km(12.9716, 77.5946, 12.2958, 76.6394)
    assert 120 < d < 135

def test_haversine_zero_for_same_point():
    assert haversine_km(12.0, 77.0, 12.0, 77.0) == 0

def test_age_fit_inside_range_is_full():
    assert age_fit(17, 15, 18) == 1.0

def test_age_fit_outside_range_decreases_and_floors_at_zero():
    assert 0 < age_fit(20, 15, 18) < 1
    assert age_fit(40, 15, 18) == 0.0

def test_full_match_scores_one():
    q = {"sport": "Football", "age_min": 15, "age_max": 18, "position": "Striker", "skill_level": "intermediate"}
    assert score_profile(prof(), q) == 1.0

def test_wrong_sport_loses_the_heaviest_weight():
    q = {"sport": "Cricket"}
    assert score_profile(prof(), q) == round(1.0 - 0.40, 4)

def test_nearest_respects_radius_and_orders_by_distance():
    close = prof(lat=12.30, lng=76.64)
    far = prof(lat=13.30, lng=77.60)   # about 120 km away
    out = nearest(12.2958, 76.6394, [(close, 0.9), (far, 0.99)], radius_km=50, k=10)
    assert len(out) == 1 and out[0][1] is close

def test_nearest_limits_results_to_k():
    cands = [(prof(lat=12.2958 + i * 0.001, lng=76.6394), 0.5) for i in range(15)]
    assert len(nearest(12.2958, 76.6394, cands, radius_km=50, k=10)) == 10
