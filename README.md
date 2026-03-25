# Axon Metrics

Two standalone analytics applications built for product and marketing teams.

## Products

### PlatformWatch
Platform health monitoring + user journey analysis.
- 16 KPIs with statistical anomaly detection
- Automated root cause investigation
- User journey trees and funnel analysis
- Suspicious pattern detection

**Run:** `cd platformwatch && python seed_data.py && python app.py`
**Port:** 5001 (dev) / 10000 (Docker)

### Persona360
User segmentation engine + ad-to-segment matching.
- 10 segmentation dimensions with progressive filtering
- Predictive models (churn, LTV, interest affinity)
- Ad-to-segment matching with scored recommendations
- CSV/Excel export

**Run:** `cd persona360 && python seed_data.py && python app.py`
**Port:** 5002 (dev) / 10001 (Docker)

## Quick Start

```bash
# Run both with Docker
docker-compose up --build

# Or run individually
cd platformwatch
pip install -r requirements.txt
python seed_data.py
python app.py

# In another terminal
cd persona360
pip install -r requirements.txt
python seed_data.py
python app.py
```

## Project Structure

```
AxonMetrics/
├── platformwatch/          # App 1: Health + Journey
├── persona360/             # App 2: Segmentation + Ad Matching
├── docs/                   # Technical documentation (HTML)
├── catalogue/              # Sales catalogue (HTML)
├── axon-logo.svg           # Company logo (light bg)
├── axon-logo-dark.svg      # Company logo (dark bg)
├── axon-logo-icon.svg      # Icon-only logo
├── docker-compose.yml      # Run both apps
└── README.md
```

## Documentation

- `docs/platformwatch_documentation.html` — PlatformWatch technical paper
- `docs/persona360_documentation.html` — Persona360 technical paper
- `catalogue/index.html` — Product catalogue for sales

## Tech Stack

- Python 3.12, Flask 3.0, Bootstrap 5.3
- SQLite (demo data) — extensible to PostgreSQL
- Chart.js for visualizations
- Gradient Boosting for predictive models
- Docker for deployment
