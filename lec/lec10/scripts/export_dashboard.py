"""Capture the provisioned Grafana dashboard after checking its live data."""
import argparse
import getpass
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("--url", default="http://127.0.0.1:3000")
parser.add_argument("--channel", help="e.g. msedge on Windows")
parser.add_argument("--prompt-password", action="store_true", help="Use the password from the remote VM")
parser.add_argument("--out", type=Path, default=ROOT / "evidence/dashboard-red.png")
args = parser.parse_args()
password = getpass.getpass("Grafana admin password: ") if args.prompt_password else os.environ.get("GRAFANA_PASSWORD")
if not password:
    settings = dict(line.split("=", 1) for line in (ROOT / ".env").read_text().splitlines() if "=" in line)
    password = settings["GRAFANA_PASSWORD"]

with sync_playwright() as p:
    browser = p.chromium.launch(channel=args.channel)
    page = browser.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
    auth = page.request.post(args.url + "/login", data={"user": "admin", "password": password})
    if not auth.ok:
        raise RuntimeError(f"Grafana login returned {auth.status}")
    query = 'sum(increase(flask_http_request_total{job="flask-api"}[5m]))'
    data = page.request.get(args.url + "/api/datasources/proxy/uid/lec10-prom/api/v1/query",
                            params={"query": query}).json()["data"]["result"]
    if not data or float(data[0]["value"][1]) < 1:
        raise RuntimeError("Run scripts/traffic.sh and allow at least two Prometheus scrapes")
    page.goto(args.url + "/d/lec10-red/flask-api-red?from=now-5m&to=now&kiosk")
    for label in ("Request rate", "HTTP 5xx", "Latency p50", "Latency p95"):
        page.get_by_text(label, exact=True).first.wait_for(timeout=60000)
    page.wait_for_function("document.querySelectorAll('canvas.u-over, .uplot canvas').length >= 4",
                           timeout=60000)
    page.evaluate("document.fonts.ready")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(args.out))
    browser.close()
    print(args.out)
