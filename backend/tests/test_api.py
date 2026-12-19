from app.models import db, User

def register(client, name, email, role, password="password123"):
    r = client.post("/api/auth/register", json={"name": name, "email": email, "password": password, "role": role})
    assert r.status_code == 201, r.get_json()
    return r.get_json()["token"], r.get_json()["user"]["id"]

def auth(token):
    return {"Authorization": f"Bearer {token}"}

def set_profile(client, token, **kw):
    data = {"sport": "Football", "position": "Striker", "age": 17, "district": "Mysuru",
            "skill_level": "intermediate", "achievements": "District trophy"}
    data.update(kw)
    r = client.put("/api/profile", json=data, headers=auth(token))
    assert r.status_code == 200, r.get_json()

def verify(app, user_id):
    with app.app_context():
        u = db.session.get(User, user_id)
        u.verified = True
        db.session.commit()

def test_register_rejects_admin_role_and_short_password(client):
    r = client.post("/api/auth/register", json={"name": "A", "email": "a@x.com", "password": "short", "role": "player"})
    assert r.status_code == 400
    r = client.post("/api/auth/register", json={"name": "A", "email": "a@x.com", "password": "password123", "role": "admin"})
    assert r.status_code == 400

def test_login_and_protected_route(client):
    register(client, "Ravi", "ravi@x.com", "player")
    assert client.get("/api/me").status_code == 401
    r = client.post("/api/auth/login", json={"email": "ravi@x.com", "password": "password123"})
    assert r.status_code == 200
    assert client.get("/api/me", headers=auth(r.get_json()["token"])).status_code == 200

def test_unverified_profiles_hidden_from_search(app, client):
    coach_t, _ = register(client, "Coach", "c@x.com", "coach")
    p_t, p_id = register(client, "Player", "p@x.com", "player")
    set_profile(client, p_t)
    r = client.get("/api/search?sport=Football", headers=auth(coach_t))
    assert r.get_json()["total"] == 0
    verify(app, p_id)
    r = client.get("/api/search?sport=Football", headers=auth(coach_t))
    assert r.get_json()["total"] == 1

def test_nearby_returns_closest_verified_player(app, client):
    coach_t, coach_id = register(client, "Coach", "c@x.com", "coach")
    set_profile(client, coach_t, sport="Football", district="Mysuru", position=None, age=None)
    verify(app, coach_id)
    near_t, near_id = register(client, "Near", "n@x.com", "player")
    set_profile(client, near_t, district="Mysuru")
    verify(app, near_id)
    far_t, far_id = register(client, "Far", "f@x.com", "player")
    set_profile(client, far_t, district="Bengaluru Urban")
    verify(app, far_id)
    r = client.get("/api/nearby?radius=50", headers=auth(coach_t))
    names = [x["user"]["name"] for x in r.get_json()["results"]]
    assert names == ["Near"]

def test_contact_details_hidden_until_accepted(app, client):
    coach_t, coach_id = register(client, "Coach", "c@x.com", "coach")
    p_t, p_id = register(client, "Player", "p@x.com", "player")
    set_profile(client, p_t)
    verify(app, p_id)
    r = client.get(f"/api/profiles/{p_id}", headers=auth(coach_t))
    assert "email" not in r.get_json()
    req = client.post("/api/requests", json={"to_user_id": p_id}, headers=auth(coach_t)).get_json()
    assert client.get(f"/api/profiles/{p_id}", headers=auth(coach_t)).get_json().get("email") is None
    client.post(f"/api/requests/{req['id']}/respond", json={"action": "accept"}, headers=auth(p_t))
    assert client.get(f"/api/profiles/{p_id}", headers=auth(coach_t)).get_json()["email"] == "p@x.com"

def test_only_recipient_can_respond_and_no_duplicate_requests(client):
    coach_t, _ = register(client, "Coach", "c@x.com", "coach")
    p_t, p_id = register(client, "Player", "p@x.com", "player")
    req = client.post("/api/requests", json={"to_user_id": p_id}, headers=auth(coach_t)).get_json()
    assert client.post("/api/requests", json={"to_user_id": p_id}, headers=auth(coach_t)).status_code == 409
    assert client.post(f"/api/requests/{req['id']}/respond", json={"action": "accept"}, headers=auth(coach_t)).status_code == 403

def test_profile_edit_sends_back_for_verification(app, client):
    t, uid = register(client, "Player", "p@x.com", "player")
    set_profile(client, t)
    verify(app, uid)
    set_profile(client, t, position="Midfielder")
    with app.app_context():
        assert db.session.get(User, uid).verified is False

def test_unknown_district_rejected(client):
    t, _ = register(client, "Player", "p@x.com", "player")
    r = client.put("/api/profile", json={"district": "Atlantis"}, headers=auth(t))
    assert r.status_code == 400
