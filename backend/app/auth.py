from functools import wraps
from flask import request, jsonify, g
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from flask import current_app
from .models import db, User

def make_token(user_id):
    s = URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="auth")
    return s.dumps({"uid": user_id})

def read_token(token):
    s = URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="auth")
    try:
        data = s.loads(token, max_age=current_app.config["TOKEN_MAX_AGE"])
    except (BadSignature, SignatureExpired):
        return None
    return data.get("uid")

def login_required(role=None):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            header = request.headers.get("Authorization", "")
            token = header[7:] if header.startswith("Bearer ") else ""
            uid = read_token(token) if token else None
            user = db.session.get(User, uid) if uid else None
            if user is None:
                return jsonify(error="Login required"), 401
            if role and user.role != role:
                return jsonify(error="Not allowed for your role"), 403
            g.user = user
            return fn(*args, **kwargs)
        return wrapper
    return decorator
