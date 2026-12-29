from flask import Blueprint
from utils.responses import error_response

profile_bp = Blueprint("profile", __name__)


@profile_bp.route("/profile", methods=["GET", "POST"])
def handle_profile():
    """Placeholder for user profile role and reading_level endpoints."""
    return error_response("Profile endpoint is not implemented yet.", 501)
