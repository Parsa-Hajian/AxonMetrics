"""Authentication for Persona360 -- auto-login as guest."""

from flask import Blueprint, redirect, url_for, session
from flask_login import LoginManager, UserMixin, login_user, current_user

import db as appdb

auth_bp = Blueprint("auth", __name__)
login_manager = LoginManager()

GUEST_USERNAME = "guest"
GUEST_EMAIL = "guest@axonmetrics.com"
GUEST_PASSWORD_HASH = "not-a-real-hash"


class User(UserMixin):
    def __init__(self, row):
        self.id = row["id"]
        self.username = row["username"]
        self.email = row["email"]
        self.is_admin = bool(row["is_admin"])


@login_manager.user_loader
def load_user(user_id):
    row = appdb.get_user_by_id(int(user_id))
    if row:
        return User(row)
    return None


def ensure_guest():
    """Create guest user if not exists and auto-login."""
    row = appdb.get_user_by_email(GUEST_EMAIL)
    if not row:
        row = appdb.create_user(GUEST_USERNAME, GUEST_EMAIL, GUEST_PASSWORD_HASH, is_admin=False)
    return User(row)


@auth_bp.before_app_request
def auto_login():
    if not current_user.is_authenticated:
        user = ensure_guest()
        login_user(user, remember=True)


@auth_bp.route("/logout")
def logout():
    return redirect(url_for("landing"))
