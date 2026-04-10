#!/usr/bin/env python3
"""
Tarmac SL8 Price Tracker
Monitors online listings and sends an email alert when the price drops below
the configured threshold.

Usage:
    python price_tracker.py              # Run once
    python price_tracker.py --check-only # Print current prices, no email
"""

import argparse
import json
import smtplib
import sys
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

import requests
from bs4 import BeautifulSoup

import config


# ---------------------------------------------------------------------------
# Price fetching
# ---------------------------------------------------------------------------

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
    )
}


def fetch_price(url: str) -> float | None:
    """Return the price (float) scraped from *url*, or None on failure.

    The scraper looks for common price patterns used by cycling retailers.
    Extend the selectors list below if a particular site is not found.
    """
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        resp.raise_for_status()
    except requests.RequestException as exc:
        print(f"  [WARN] Could not fetch {url}: {exc}")
        return None

    soup = BeautifulSoup(resp.text, "html.parser")

    # Try common CSS selectors for price elements
    selectors = [
        "[data-price]",
        "[itemprop='price']",
        ".product-price",
        ".price",
        ".js-price",
        ".sale-price",
        "#priceblock_ourprice",
        ".a-price .a-offscreen",
    ]

    for sel in selectors:
        el = soup.select_one(sel)
        if el:
            raw = el.get("data-price") or el.get("content") or el.get_text()
            price = _parse_price(raw)
            if price is not None:
                return price

    print(f"  [WARN] No price element found on {url}")
    return None


def _parse_price(raw: str) -> float | None:
    """Strip currency symbols/commas and convert to float."""
    cleaned = "".join(c for c in str(raw) if c.isdigit() or c == ".")
    try:
        return float(cleaned) if cleaned else None
    except ValueError:
        return None


# ---------------------------------------------------------------------------
# Price history
# ---------------------------------------------------------------------------

def load_history() -> dict:
    path = Path(config.PRICE_HISTORY_FILE)
    if path.exists():
        with open(path) as f:
            return json.load(f)
    return {}


def save_history(history: dict) -> None:
    with open(config.PRICE_HISTORY_FILE, "w") as f:
        json.dump(history, f, indent=2)


def record_price(history: dict, url: str, price: float) -> None:
    if url not in history:
        history[url] = []
    history[url].append({"price": price, "timestamp": datetime.utcnow().isoformat()})


# ---------------------------------------------------------------------------
# Email notification
# ---------------------------------------------------------------------------

def send_alert(url: str, price: float, threshold: float) -> None:
    """Send an email alert for a price drop below threshold."""
    if not config.EMAIL_PASSWORD:
        print("  [WARN] EMAIL_PASSWORD not set — skipping email notification.")
        return

    subject = f"Price Alert: {config.PRODUCT_NAME} dropped to ${price:,.2f}"

    body_text = (
        f"{config.PRODUCT_NAME} is now ${price:,.2f} — "
        f"below your ${threshold:,.2f} threshold!\n\n"
        f"Listing: {url}\n\n"
        f"Checked at: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}"
    )

    body_html = f"""\
<html><body>
  <h2>Price Drop Alert — {config.PRODUCT_NAME}</h2>
  <p>
    <strong>Current price:</strong>
    <span style="color:#d63031;font-size:1.4em;">${price:,.2f}</span>
  </p>
  <p>Your threshold: <strong>${threshold:,.2f}</strong></p>
  <p><a href="{url}">View listing</a></p>
  <hr>
  <small>Checked at {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}</small>
</body></html>"""

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = config.EMAIL_SENDER
    msg["To"] = config.EMAIL_RECIPIENT
    msg.attach(MIMEText(body_text, "plain"))
    msg.attach(MIMEText(body_html, "html"))

    try:
        with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT) as server:
            server.ehlo()
            server.starttls()
            server.login(config.EMAIL_SENDER, config.EMAIL_PASSWORD)
            server.sendmail(config.EMAIL_SENDER, config.EMAIL_RECIPIENT, msg.as_string())
        print(f"  [OK] Alert email sent to {config.EMAIL_RECIPIENT}")
    except smtplib.SMTPException as exc:
        print(f"  [ERROR] Failed to send email: {exc}", file=sys.stderr)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def run(check_only: bool = False) -> None:
    if not config.TRACKED_URLS:
        print(
            "No URLs configured. Add listing URLs to TRACKED_URLS in config.py and re-run."
        )
        return

    history = load_history()
    threshold = config.PRICE_THRESHOLD
    alerts_sent = 0

    print(f"Checking prices for {config.PRODUCT_NAME} (threshold: ${threshold:,.2f})\n")

    for url in config.TRACKED_URLS:
        print(f"Checking: {url}")
        price = fetch_price(url)

        if price is None:
            print("  -> Price unavailable\n")
            continue

        print(f"  -> ${price:,.2f}", end="")

        if price < threshold:
            print(f"  *** BELOW THRESHOLD ***")
            if not check_only:
                send_alert(url, price, threshold)
                alerts_sent += 1
        else:
            print()

        record_price(history, url, price)
        print()

    if not check_only:
        save_history(history)
        print(f"Price history saved to {config.PRICE_HISTORY_FILE}")

    if alerts_sent:
        print(f"\n{alerts_sent} alert(s) sent.")
    else:
        print("No prices below threshold." if not check_only else "Check complete.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Tarmac SL8 price tracker")
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="Print prices without sending emails or saving history",
    )
    args = parser.parse_args()
    run(check_only=args.check_only)
