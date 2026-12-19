from flask import Blueprint, request, jsonify, g
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import or_, and_
from .models import db, User, Profile, ContactRequest
from .auth import make_token, login_required
from .matching import rank_profiles, nearest
from .config import DISTRICTS, SPORTS, SKILL_LEVELS, ROLES

bp = Blueprint("api", __name__)
PAGE_SIZE = 20

def profile_public(p):
    return {
        "user_id": p.user_id, "sport": p.sport, "position": p.position, "age": p.age,
        "district": p.district, "skill_level": p.skill_level, "achievements": p.achievements,
        "organisation": p.organisation, "video_url": p.video_url,
    }

def user_card(u):
    return {"id": u.id, "name": u.name, "role": u.role, "verified": u.verified,
            "profile": profile_public(u.profile) if u.profile else None}

def contact_allowed(a_id, b_id):
    return ContactRequest.query.filter(
        ContactRequest.status == "accepted",
        or_(and_(ContactRequest.from_user_id == a_id, ContactRequest.to_user_id == b_id),
            and_(ContactRequest.from_user_id == b_id, ContactRequest.to_user_id == a_id)),
    ).first() is not None

@bp.get("/meta")
def meta():
    return jsonify(sports=SPORTS, districts=list(DISTRICTS), skill_levels=SKILL_LEVELS)

@bp.post("/auth/register")
def register():
    data = request.get_json(silent=True) or {}
    name, email, password, role = (data.get("name", "").strip(), data.get("email", "").strip().lower(),
                                   data.get("password", ""), data.get("role", ""))
    if not name or not email or len(password) < 8:
        return jsonify(error="Name, email and a password of at least 8 characters are required"), 400
    if role not in ROLES or role == "admin":
        return jsonify(error="Role must be player, coach or scout"), 400
    if User.query.filter_by(email=email).first():
        return jsonify(error="Email already registered"), 409
    user = User(name=name, email=email, role=role, password_hash=generate_password_hash(password))
    db.session.add(user)
    db.session.commit()
    return jsonify(token=make_token(user.id), user=user_card(user)), 201

@bp.post("/auth/login")
def login():
    data = request.get_json(silent=True) or {}
    user = User.query.filter_by(email=data.get("email", "").strip().lower()).first()
    if not user or not check_password_hash(user.password_hash, data.get("password", "")):
        return jsonify(error="Invalid email or password"), 401
    return jsonify(token=make_token(user.id), user=user_card(user))

@bp.get("/me")
@login_required()
def me():
    return jsonify(user_card(g.user))

@bp.put("/profile")
@login_required()
def save_profile():
    data = request.get_json(silent=True) or {}
    district = data.get("district")
    if district and district not in DISTRICTS:
        return jsonify(error="Unknown district"), 400
    if data.get("skill_level") and data["skill_level"] not in SKILL_LEVELS:
        return jsonify(error="Unknown skill level"), 400
    if data.get("sport") and data["sport"] not in SPORTS:
        return jsonify(error="Unknown sport"), 400
    try:
        age = int(data["age"]) if data.get("age") not in (None, "") else None
    except (TypeError, ValueError):
        return jsonify(error="Age must be a number"), 400
    profile = g.user.profile or Profile(user_id=g.user.id)
    profile.sport = data.get("sport") or None
    profile.position = (data.get("position") or "").strip() or None
    profile.age = age
    profile.district = district or None
    profile.skill_level = data.get("skill_level") or None
    profile.achievements = (data.get("achievements") or "").strip() or None
    profile.organisation = (data.get("organisation") or "").strip() or None
    profile.video_url = (data.get("video_url") or "").strip() or None
    if district:
        profile.lat, profile.lng = DISTRICTS[district]
    else:
        profile.lat = profile.lng = None
    # Editing a profile sends it back for verification.
    g.user.verified = False
    db.session.add(profile)
    db.session.commit()
    return jsonify(user_card(g.user))

@bp.get("/search")
@login_required()
def search():
    q = {
        "sport": request.args.get("sport") or None,
        "position": request.args.get("position") or None,
        "skill_level": request.args.get("skill_level") or None,
        "age_min": request.args.get("age_min", type=int),
        "age_max": request.args.get("age_max", type=int),
    }
    district = request.args.get("district") or None
    page = max(1, request.args.get("page", default=1, type=int))
    query = Profile.query.join(User).filter(User.verified.is_(True), User.id != g.user.id,
                                            User.role.in_(["player"] if g.user.role != "player" else ["coach", "scout"]))
    if q["sport"]:
        query = query.filter(Profile.sport == q["sport"])
    if district:
        query = query.filter(Profile.district == district)
    ranked = rank_profiles(query.all(), q)
    start = (page - 1) * PAGE_SIZE
    results = [{"score": s, "user": user_card(p.user)} for s, p in ranked[start:start + PAGE_SIZE]]
    return jsonify(results=results, page=page, total=len(ranked))

@bp.get("/nearby")
@login_required()
def nearby():
    me_profile = g.user.profile
    if not me_profile or me_profile.lat is None:
        return jsonify(error="Set your district in your profile first"), 400
    if not me_profile.sport:
        return jsonify(error="Set your sport in your profile first"), 400
    radius = request.args.get("radius", default=50.0, type=float)
    k = request.args.get("k", default=10, type=int)
    target_role = ["coach", "scout"] if g.user.role == "player" else ["player"]
    query = Profile.query.join(User).filter(
        User.verified.is_(True), User.id != g.user.id, User.role.in_(target_role),
        Profile.sport == me_profile.sport, Profile.lat.isnot(None))
    scored = [(p, s) for s, p in rank_profiles(query.all(), {"sport": me_profile.sport})]
    results = nearest(me_profile.lat, me_profile.lng, scored, radius_km=radius, k=k)
    return jsonify(results=[{"distance_km": d, "score": s, "user": user_card(p.user)} for d, p, s in results],
                   radius_km=radius)

@bp.post("/requests")
@login_required()
def create_request():
    to_id = (request.get_json(silent=True) or {}).get("to_user_id")
    target = db.session.get(User, to_id) if to_id else None
    if target is None or target.id == g.user.id:
        return jsonify(error="Choose another registered user"), 400
    existing = ContactRequest.query.filter(
        ContactRequest.status.in_(["pending", "accepted"]),
        or_(and_(ContactRequest.from_user_id == g.user.id, ContactRequest.to_user_id == target.id),
            and_(ContactRequest.from_user_id == target.id, ContactRequest.to_user_id == g.user.id))).first()
    if existing:
        return jsonify(error="A request already exists between you"), 409
    req = ContactRequest(from_user_id=g.user.id, to_user_id=target.id)
    db.session.add(req)
    db.session.commit()
    return jsonify(id=req.id, status=req.status), 201

@bp.get("/requests")
@login_required()
def list_requests():
    rows = ContactRequest.query.filter(or_(ContactRequest.from_user_id == g.user.id,
                                           ContactRequest.to_user_id == g.user.id)).order_by(ContactRequest.created_at.desc()).all()
    out = []
    for r in rows:
        other = r.to_user if r.from_user_id == g.user.id else r.from_user
        item = {"id": r.id, "status": r.status, "direction": "sent" if r.from_user_id == g.user.id else "received",
                "other": {"id": other.id, "name": other.name, "role": other.role}}
        if r.status == "accepted":  # contact details only after acceptance
            item["other"]["email"] = other.email
        out.append(item)
    return jsonify(results=out)

@bp.post("/requests/<int:req_id>/respond")
@login_required()
def respond(req_id):
    req = db.get_or_404(ContactRequest, req_id)
    if req.to_user_id != g.user.id:
        return jsonify(error="Only the recipient can respond"), 403
    if req.status != "pending":
        return jsonify(error="This request is already closed"), 409
    action = (request.get_json(silent=True) or {}).get("action")
    if action not in ("accept", "decline"):
        return jsonify(error="Action must be accept or decline"), 400
    req.status = "accepted" if action == "accept" else "declined"
    db.session.commit()
    return jsonify(id=req.id, status=req.status)

@bp.get("/profiles/<int:user_id>")
@login_required()
def view_profile(user_id):
    target = db.get_or_404(User, user_id)
    if not target.verified and target.id != g.user.id:
        return jsonify(error="Profile not available"), 404
    card = user_card(target)
    if contact_allowed(g.user.id, target.id):
        card["email"] = target.email
    return jsonify(card)

@bp.post("/admin/verify/<int:user_id>")
@login_required(role="admin")
def verify(user_id):
    target = db.get_or_404(User, user_id)
    target.verified = bool((request.get_json(silent=True) or {}).get("verified", True))
    db.session.commit()
    return jsonify(user_card(target))
