"""Authentication with auto-login guest pattern."""

from flask import Blueprint, redirect, url_for
from flask_login import LoginManager, UserMixin, login_user, current_user
from flask_bcrypt import Bcrypt

import db as appdb

auth_bp = Blueprint("auth", __name__)
login_manager = LoginManager()
bcrypt = Bcrypt()

GUEST_USERNAME = "guest"
GUEST_EMAIL = "guest@axonmetrics.com"
GUEST_PASSWORD = "guest"
ADMIN_USERNAME = "admin"
ADMIN_EMAIL = "admin@axonmetrics.com"
ADMIN_PASSWORD = "admin"


class User(UserMixin):
    """Flask-Login user wrapper."""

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


def ensure_admin_exists():
    """Create admin account if it does not exist."""
    if not appdb.get_user_by_username(ADMIN_USERNAME):
        pw = bcrypt.generate_password_hash(ADMIN_PASSWORD).decode("utf-8")
        appdb.create_user(ADMIN_USERNAME, ADMIN_EMAIL, pw, is_admin=True)


def ensure_guest_exists():
    """Create guest account if it does not exist."""
    if not appdb.get_user_by_username(GUEST_USERNAME):
        pw = bcrypt.generate_password_hash(GUEST_PASSWORD).decode("utf-8")
        appdb.create_user(GUEST_USERNAME, GUEST_EMAIL, pw, is_admin=False)


def auto_login_guest():
    """Automatically log in the guest user if no one is authenticated."""
    if current_user.is_authenticated:
        return
    ensure_guest_exists()
    row = appdb.get_user_by_username(GUEST_USERNAME)
    if row:
        user = User(row)
        login_user(user, remember=True)


@auth_bp.route("/login")
def login():
    auto_login_guest()
    return redirect(url_for("home"))


@auth_bp.route("/logout")
def logout():
    from flask_login import logout_user
    logout_user()
    return redirect(url_for("home"))
