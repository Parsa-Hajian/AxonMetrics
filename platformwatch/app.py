"""PlatformWatch - Platform Health & User Journey Monitoring.

Main Flask application entry point.
"""

from flask import Flask, render_template, redirect, url_for
from flask_login import login_required

import config
import db as appdb
from auth import auth_bp, login_manager, bcrypt, auto_login_guest, ensure_admin_exists
from blueprints.health import health_bp
from blueprints.monitor import monitor_bp


def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = config.SECRET_KEY
    app.config["APP_NAME"] = config.APP_NAME

    # Init extensions
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    bcrypt.init_app(app)

    # Init application database
    appdb.init_db()
    with app.app_context():
        ensure_admin_exists()

    # Register blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(health_bp)
    app.register_blueprint(monitor_bp)

    # Auto-login before every request
    @app.before_request
    def before_request():
        auto_login_guest()

    # Home route
    @app.route("/")
    def home():
        return render_template("landing.html")

    # Context processor for templates
    @app.context_processor
    def inject_globals():
        return {
            "app_name": config.APP_NAME,
            "company": config.COMPANY,
        }

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(host="0.0.0.0", port=5010, debug=True)
