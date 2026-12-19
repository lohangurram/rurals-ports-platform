"""Fill the database with demo users for testing.

Usage (from the backend folder, with the virtual environment active):
    python seed_demo.py            add demo users (skips if they already exist)
    python seed_demo.py --reset    delete all demo users first, then add them again

Every demo account uses the password:  Demo@12345
Demo emails all end with @demo.test
"""
import random
import sys
from werkzeug.security import generate_password_hash
from app import create_app
from app.models import db, User, Profile, ContactRequest
from app.config import DISTRICTS, SPORTS

PASSWORD = "Demo@12345"
DOMAIN = "@demo.test"

FIRST = ["Aarav", "Rohan", "Kiran", "Manjunath", "Suresh", "Anil", "Vikram", "Harish", "Naveen", "Prakash",
         "Ananya", "Divya", "Meghana", "Pooja", "Lakshmi", "Shruthi", "Kavya", "Nisha", "Rekha", "Sneha",
         "Arjun", "Deepak", "Mahesh", "Ravi", "Santosh", "Yashwanth", "Chetan", "Bharath", "Girish", "Imran"]
LAST = ["Gowda", "Naik", "Hegde", "Patil", "Shetty", "Kulkarni", "Reddy", "Rao", "Bhat", "Desai",
        "Kumar", "Nayak", "Joshi", "Pai", "Swamy"]

POSITIONS = {
    "Football": ["Striker", "Midfielder", "Defender", "Goalkeeper", "Winger"],
    "Cricket": ["Batter", "Fast bowler", "Spinner", "All-rounder", "Wicketkeeper"],
    "Kabaddi": ["Raider", "Defender", "All-rounder"],
    "Volleyball": ["Setter", "Spiker", "Libero", "Blocker"],
    "Athletics": ["Sprinter", "Long distance", "Long jump", "High jump", "Javelin"],
    "Basketball": ["Point guard", "Shooting guard", "Forward", "Centre"],
    "Hockey": ["Forward", "Midfielder", "Defender", "Goalkeeper"],
    "Badminton": ["Singles", "Doubles"],
}
ACHIEVEMENTS = [
    "Won the taluk-level school championship.", "District team selection, two years running.",
    "Runner-up at the inter-school tournament.", "Captain of the college team.",
    "Player of the tournament at the local league.", "State-level trials participant.",
    "Top scorer for the village club this season.", "Gold at the district athletics meet.",
]
SKILLS = ["beginner", "intermediate", "intermediate", "advanced", "advanced", "elite"]
ORGS = ["Rural Sports Academy", "District Sports Club", "Youth Athletic Association",
        "Government Sports School", "Community Coaching Centre"]


def make_user(name, email, role, verified=True):
    u = User(name=name, email=email, role=role, verified=verified,
             password_hash=generate_password_hash(PASSWORD))
    db.session.add(u)
    db.session.flush()
    return u


def make_profile(user, rng, sport, district, **extra):
    lat, lng = DISTRICTS[district]
    p = Profile(user_id=user.id, sport=sport, district=district, lat=lat, lng=lng, **extra)
    db.session.add(p)
    return p


def reset():
    ids = [u.id for u in User.query.filter(User.email.like(f"%{DOMAIN}")).all()]
    if ids:
        ContactRequest.query.filter(
            (ContactRequest.from_user_id.in_(ids)) | (ContactRequest.to_user_id.in_(ids))
        ).delete(synchronize_session=False)
        Profile.query.filter(Profile.user_id.in_(ids)).delete(synchronize_session=False)
        User.query.filter(User.id.in_(ids)).delete(synchronize_session=False)
        db.session.commit()
    print(f"Removed {len(ids)} demo users.")


def seed():
    rng = random.Random(42)  # fixed seed so everyone gets the same demo data
    districts = list(DISTRICTS)

    make_user("Demo Admin", f"admin{DOMAIN}", "admin")

    # Coaches: every sport gets coverage in at least two districts.
    coaches = 0
    for sport in SPORTS:
        for district in rng.sample(districts, 2):
            coaches += 1
            u = make_user(f"Coach {rng.choice(FIRST)} {rng.choice(LAST)}", f"coach{coaches:02d}{DOMAIN}", "coach")
            make_profile(u, rng, sport, district, organisation=rng.choice(ORGS),
                         achievements="Certified coach with several years of grassroots experience.")

    # Scouts
    scouts = 6
    for i in range(1, scouts + 1):
        u = make_user(f"Scout {rng.choice(FIRST)} {rng.choice(LAST)}", f"scout{i:02d}{DOMAIN}", "scout")
        make_profile(u, rng, rng.choice(SPORTS), rng.choice(districts), organisation="State Talent Scouting Cell")

    # Players: 80, with a mix of complete and incomplete profiles.
    players = []
    for i in range(1, 81):
        sport = rng.choice(SPORTS)
        district = rng.choice(districts)
        u = make_user(f"{rng.choice(FIRST)} {rng.choice(LAST)}", f"player{i:02d}{DOMAIN}", "player",
                      verified=(i > 4))  # the first four stay unverified to demo the admin step
        full = rng.random() < 0.7
        make_profile(
            u, rng, sport, district,
            position=rng.choice(POSITIONS[sport]),
            age=rng.randint(14, 24),
            skill_level=rng.choice(SKILLS),
            achievements=rng.choice(ACHIEVEMENTS) if full else None,
            video_url=f"https://example.com/video/{i}" if full and rng.random() < 0.5 else None,
        )
        players.append(u)

    db.session.flush()

    # A few sample contact requests in different states.
    coach_users = User.query.filter(User.role == "coach", User.email.like(f"%{DOMAIN}")).all()
    verified_players = [p for p in players if p.verified]
    samples = [("pending", 0), ("accepted", 1), ("declined", 2), ("pending", 3)]
    for status, k in samples:
        db.session.add(ContactRequest(from_user_id=coach_users[k].id, to_user_id=verified_players[k].id, status=status))

    db.session.commit()
    print(f"Created 1 admin, {coaches} coaches, {scouts} scouts, {len(players)} players.")
    print(f"Password for every demo account: {PASSWORD}")
    print(f"Admin login:  admin{DOMAIN}")
    print(f"Examples:     player05{DOMAIN}, coach01{DOMAIN}, scout01{DOMAIN}")
    print(f"Unverified (to test the admin step): player01{DOMAIN} to player04{DOMAIN}")


if __name__ == "__main__":
    app = create_app()
    with app.app_context():
        if "--reset" in sys.argv:
            reset()
        elif User.query.filter_by(email=f"admin{DOMAIN}").first():
            sys.exit("Demo users already exist. Run with --reset to recreate them.")
        seed()
