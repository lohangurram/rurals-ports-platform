import os

class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-change-me")
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "sqlite:///rural_sports.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    TOKEN_MAX_AGE = 60 * 60 * 24 * 7  # seven days

# Approximate district centres (latitude, longitude). Verify before real use.
DISTRICTS = {
    "Bengaluru Urban": (12.9716, 77.5946),
    "Mysuru": (12.2958, 76.6394),
    "Mangaluru": (12.9141, 74.8560),
    "Hubballi-Dharwad": (15.3647, 75.1240),
    "Belagavi": (15.8497, 74.4977),
    "Kalaburagi": (17.3297, 76.8343),
    "Tumakuru": (13.3392, 77.1140),
    "Shivamogga": (13.9299, 75.5681),
}

SPORTS = ["Football", "Cricket", "Kabaddi", "Volleyball", "Athletics", "Basketball", "Hockey", "Badminton"]
SKILL_LEVELS = ["beginner", "intermediate", "advanced", "elite"]
ROLES = ["player", "coach", "scout", "admin"]
