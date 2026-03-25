"""Persona360 - Main Flask application."""

import os
import sys

# Ensure project root is on path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask, render_template, redirect, url_for
from flask_login import current_user

import config
import db as appdb
from auth import auth_bp, login_manager
from blueprints.seg import seg_bp
from blueprints.ad_match import ad_match_bp


def create_app():
    app = Flask(__name__,
                template_folder=os.path.join(config.BASE_DIR, "templates"),
                static_folder=os.path.join(config.BASE_DIR, "static"))
    app.secret_key = config.SECRET_KEY

    # Initialize login
    login_manager.init_app(app)
    login_manager.login_view = "auth.auto_login"

    # Register blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(seg_bp)
    app.register_blueprint(ad_match_bp)

    # Initialize app DB
    with app.app_context():
        appdb.init_db()

    # Check if demo data exists, generate if not
    if not os.path.exists(config.DEMO_DB):
        print("Demo database not found. Generating seed data...")
        from seed_data import build_database
        build_database()

    @app.route("/")
    def landing():
        return render_template("landing.html")

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5020, debug=True)
