# Configuration for the Tarmac SL8 Price Tracker

# --- Price Alert ---
PRICE_THRESHOLD = 3500.00  # Send alert when price drops below this value (USD)

# --- Email Settings ---
# Set these via environment variables or edit directly for local use
import os

EMAIL_SENDER = os.environ.get("TRACKER_EMAIL_SENDER", "your_email@gmail.com")
EMAIL_PASSWORD = os.environ.get("TRACKER_EMAIL_PASSWORD", "")  # App password recommended
EMAIL_RECIPIENT = os.environ.get("TRACKER_EMAIL_RECIPIENT", "your_email@gmail.com")
SMTP_HOST = os.environ.get("TRACKER_SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.environ.get("TRACKER_SMTP_PORT", "587"))

# --- Tracker Settings ---
PRICE_HISTORY_FILE = "price_history.json"

# URLs to check (add/remove as needed)
TRACKED_URLS = [
    # Example retailers — replace with actual listing URLs
    # "https://www.specialized.com/us/en/tarmac-sl8/...",
    # "https://www.competitivecyclist.com/...",
]

PRODUCT_NAME = "Specialized Tarmac SL8"
