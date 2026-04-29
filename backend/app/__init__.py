from flask import Flask
from flask_cors import CORS

from .config import Config
from .routes.search import search_bp


def create_app() -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)

    CORS(
        app,
        resources={r"/api/*": {"origins": app.config["FRONTEND_ORIGIN"]}},
    )

    app.register_blueprint(search_bp, url_prefix="/api")

    @app.get("/health")
    def health_check():
        return {"status": "ok", "service": "edudiscover-api"}

    return app
