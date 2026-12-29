import sys
from pathlib import Path
from typing import Any, Dict, Optional

# Ensure /backend is on sys.path whether run as `python app.py` or imported from outside
BACKEND_DIR = Path(__file__).resolve().parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from flask import Flask
from flask_cors import CORS
from api import export_bp, notes_bp, profile_bp, scan_bp
from config import Config
from models.db import init_db
from utils.responses import error_response, success_response


def create_app(test_config: Optional[Dict[str, Any]] = None) -> Flask:
    """Create and configure the Flask application."""
    app = Flask(__name__)
    app.config.from_object(Config)

    if test_config:
        app.config.update(test_config)

    CORS(app)
    init_db(app.config["DATABASE_PATH"])

    # Versioned API routes under /api/v1
    app.register_blueprint(scan_bp, url_prefix="/api/v1")
    app.register_blueprint(notes_bp, url_prefix="/api/v1")
    app.register_blueprint(export_bp, url_prefix="/api/v1")
    app.register_blueprint(profile_bp, url_prefix="/api/v1")

    @app.route("/api/v1/health", methods=["GET"])
    def health_check():
        return success_response({"status": "ok"})

    @app.errorhandler(404)
    def not_found(_exc):
        return error_response("Endpoint not found.", 404)

    @app.errorhandler(413)
    def payload_too_large(_exc):
        return error_response("Uploaded file exceeds maximum allowed size.", 413)

    @app.errorhandler(500)
    def internal_error(_exc):
        return error_response("An unexpected server error occurred.", 500)

    return app


if __name__ == "__main__":
    application = create_app()
    application.run(host="0.0.0.0", port=5000, debug=True)
