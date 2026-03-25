"""Persona360 configuration."""

import os

APP_NAME = "Persona360"
COMPANY = "Axon Metrics"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
CACHE_DIR = os.path.join(BASE_DIR, "cache")
DEMO_DB = os.path.join(DATA_DIR, "demo.db")
APP_DB = os.path.join(DATA_DIR, "app.db")

CACHE_TTL = 3600  # seconds

SECRET_KEY = os.environ.get("SECRET_KEY", "persona360-dev-key-change-in-production")

# Ensure directories exist
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(CACHE_DIR, exist_ok=True)
