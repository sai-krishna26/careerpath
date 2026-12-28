"""
CareerPath Flask application factory.
"""
import logging
import os
from logging.handlers import RotatingFileHandler

from flask import Flask, jsonify
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def create_app(config_override: dict | None = None) -> Flask:
    """Create and configure the Flask application.

    Parameters
    ----------
    config_override:
        Optional dictionary of config values to override defaults.
        Primarily used in testing.
    """
    app = Flask(__name__)

    # ------------------------------------------------------------------ #
    # Configuration                                                        #
    # ------------------------------------------------------------------ #
    app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "")
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-key-change-me")
    app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024  # 5 MB
    app.config["UPLOAD_DIR"] = os.environ.get("UPLOAD_DIR", "uploads")

    if config_override:
        app.config.update(config_override)

    # ------------------------------------------------------------------ #
    # Extensions                                                           #
    # ------------------------------------------------------------------ #
    db.init_app(app)
    CORS(app, origins=["http://localhost:3000"])

    # ------------------------------------------------------------------ #
    # Blueprints                                                           #
    # ------------------------------------------------------------------ #
    from backend.app.blueprints.resume import resume_bp
    from backend.app.blueprints.profile import profile_bp
    from backend.app.blueprints.career import career_bp
    from backend.app.blueprints.match import match_bp
    from backend.app.blueprints.jobs import jobs_bp
    from backend.app.blueprints.evidence import evidence_bp
    from backend.app.blueprints.pulse import pulse_bp
    from backend.app.blueprints.roadmap import roadmap_bp
    from backend.app.blueprints.guidance import guidance_bp
    from backend.app.blueprints.data import data_bp

    app.register_blueprint(resume_bp)
    app.register_blueprint(profile_bp)
    app.register_blueprint(career_bp)
    app.register_blueprint(match_bp)
    app.register_blueprint(jobs_bp)
    app.register_blueprint(evidence_bp)
    app.register_blueprint(pulse_bp)
    app.register_blueprint(roadmap_bp)
    app.register_blueprint(guidance_bp)
    app.register_blueprint(data_bp)

    # ------------------------------------------------------------------ #
    # Global error handlers                                                #
    # ------------------------------------------------------------------ #
    @app.errorhandler(413)
    def request_entity_too_large(exc):
        return jsonify({"error": "File exceeds the 5 MB limit."}), 413

    @app.errorhandler(500)
    def internal_server_error(exc):
        app.logger.exception("Unhandled server error: %s", exc)
        return jsonify({"error": "An unexpected error occurred"}), 500

    @app.errorhandler(Exception)
    def unhandled_exception(exc):
        from werkzeug.exceptions import HTTPException
        if isinstance(exc, HTTPException):
            # Let Werkzeug HTTP exceptions (like 413) propagate through their own handlers
            return exc
        app.logger.exception("Unhandled exception: %s", exc)
        return jsonify({"error": "An unexpected error occurred"}), 500

    # ------------------------------------------------------------------ #
    # Rotating file log                                                    #
    # ------------------------------------------------------------------ #
    _configure_logging(app)

    return app


def _configure_logging(app: Flask) -> None:
    """Attach a rotating file handler to the app logger."""
    log_dir = os.path.join(os.path.dirname(__file__), "..", "logs")
    os.makedirs(log_dir, exist_ok=True)
    log_path = os.path.join(log_dir, "careerpath.log")

    handler = RotatingFileHandler(
        log_path,
        maxBytes=5 * 1024 * 1024,  # 5 MB per file
        backupCount=5,
        encoding="utf-8",
    )
    handler.setLevel(logging.ERROR)
    formatter = logging.Formatter(
        "%(asctime)s %(levelname)s [%(name)s] %(message)s"
    )
    handler.setFormatter(formatter)

    app.logger.addHandler(handler)
    app.logger.setLevel(logging.DEBUG)
