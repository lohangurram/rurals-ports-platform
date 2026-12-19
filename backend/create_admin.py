import sys
import getpass
from werkzeug.security import generate_password_hash
from app import create_app
from app.models import db, User

email = input("Admin email: ").strip().lower()
name = input("Name: ").strip() or "Admin"
password = getpass.getpass("Password (min 8 characters): ")
if len(password) < 8:
    sys.exit("Password is too short.")

app = create_app()
with app.app_context():
    user = User.query.filter_by(email=email).first()
    if user:
        user.role = "admin"
        user.verified = True
        print("Existing account promoted to admin.")
    else:
        db.session.add(User(name=name, email=email, role="admin", verified=True,
                            password_hash=generate_password_hash(password)))
        print("Admin account created.")
    db.session.commit()
