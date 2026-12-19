"""Matching logic: weighted ranking for regular search and Haversine nearby matching."""
import math

EARTH_RADIUS_KM = 6371.0
WEIGHTS = {"sport": 0.40, "age": 0.20, "position": 0.15, "skill": 0.15, "completeness": 0.10}
SKILL_ORDER = {"beginner": 1, "intermediate": 2, "advanced": 3, "elite": 4}
PROFILE_FIELDS = ["sport", "position", "age", "district", "skill_level", "achievements", "video_url"]

def haversine_km(lat1, lng1, lat2, lng2):
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = phi2 - phi1
    dlmb = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlmb / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(a))

def completeness(profile):
    filled = sum(1 for f in PROFILE_FIELDS if getattr(profile, f, None) not in (None, ""))
    return filled / len(PROFILE_FIELDS)

def age_fit(age, age_min, age_max):
    if age_min is None and age_max is None:
        return 1.0
    if age is None:
        return 0.0
    lo = age_min if age_min is not None else age
    hi = age_max if age_max is not None else age
    if lo <= age <= hi:
        return 1.0
    outside = lo - age if age < lo else age - hi
    return max(0.0, 1.0 - outside / 3.0)

def position_fit(profile_position, wanted):
    if not wanted:
        return 1.0
    return 1.0 if (profile_position or "").lower() == wanted.lower() else 0.0

def skill_fit(profile_skill, wanted):
    if not wanted or wanted not in SKILL_ORDER or profile_skill not in SKILL_ORDER:
        return 1.0
    return max(0.0, 1.0 - abs(SKILL_ORDER[profile_skill] - SKILL_ORDER[wanted]) / 3.0)

def score_profile(profile, query):
    """query: dict with optional sport, age_min, age_max, position, skill_level."""
    sport_ok = 1.0 if not query.get("sport") or (profile.sport == query["sport"]) else 0.0
    parts = {
        "sport": sport_ok,
        "age": age_fit(profile.age, query.get("age_min"), query.get("age_max")),
        "position": position_fit(profile.position, query.get("position")),
        "skill": skill_fit(profile.skill_level, query.get("skill_level")),
        "completeness": completeness(profile),
    }
    return round(sum(WEIGHTS[k] * v for k, v in parts.items()), 4)

def rank_profiles(profiles, query):
    """Return profiles sorted by score (highest first), then most recently updated."""
    scored = [(score_profile(p, query), p) for p in profiles]
    scored.sort(key=lambda sp: (-sp[0], -(sp[1].updated_at.timestamp() if sp[1].updated_at else 0)))
    return scored

def nearest(origin_lat, origin_lng, candidates, radius_km=50.0, k=10):
    """candidates: iterable of (profile, score). Returns up to k (distance_km, profile, score) within radius."""
    found = []
    for profile, score in candidates:
        if profile.lat is None or profile.lng is None:
            continue
        d = haversine_km(origin_lat, origin_lng, profile.lat, profile.lng)
        if d <= radius_km:
            found.append((round(d, 2), profile, score))
    found.sort(key=lambda t: (t[0], -t[2]))
    return found[:k]
