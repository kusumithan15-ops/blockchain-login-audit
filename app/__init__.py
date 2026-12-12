import os
from flask import Flask
from .db import init_db


def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-only-change-me")
    init_db()

    from .routes import bp
    app.register_blueprint(bp)
    from .passkeys import pk
    app.register_blueprint(pk)
    return app
