from app import create_app
from app.models import db, User

app = create_app()
with app.app_context():
    count = User.query.filter(User.verified.is_(False), User.role != "admin").update({"verified": True})
    db.session.commit()
    print(f"Verified {count} users.")

