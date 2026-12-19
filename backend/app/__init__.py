from flask import Flask
from flask_cors import CORS
from .config import Config
from .models import db

def create_app(config_overrides=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if config_overrides:
        app.config.update(config_overrides)
    CORS(app, resources={r"/api/*": {"origins": "*"}})
    db.init_app(app)
    from .routes import bp
    app.register_blueprint(bp, url_prefix="/api")
    with app.app_context():
        db.create_all()
    return app
