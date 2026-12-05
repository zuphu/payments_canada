import json
import os
import smtplib
import sys
from email.message import EmailMessage

import requests

API_URL = os.environ["API_URL"]
SMTP_USER = os.environ["SMTP_USER"]
SMTP_PASS = os.environ["SMTP_PASS"]
EMAIL_TO = os.environ["EMAIL_TO"]
STATE_FILE = "seen.json"


def load_seen():
    try:
        with open(STATE_FILE) as f:
            return set(json.load(f))
    except FileNotFoundError:
        return set()


def save_seen(seen):
    with open(STATE_FILE, "w") as f:
        json.dump(sorted(seen), f)


def fetch_listings():
    resp = requests.get(API_URL, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
    if resp.status_code == 429:
        print("Rate limited, skipping this run")
        sys.exit(0)
    resp.raise_for_status()
    data = resp.json()
    # ADJUST THIS to match the real response shape.
    # It should return a list of dicts with an id and a url.
    return [
        {"id": str(item["id"]), "url": item["url"], "title": item.get("title", "MacBook Pro")}
        for item in data.get("products", [])
    ]


def send_email(new_items):
    body = "New refurbished listings found:\n\n"
    for item in new_items:
        body += f"{item['title']}\n{item['url']}\n\n"
    msg = EmailMessage()
    msg["Subject"] = "Refurb M5 Pro MacBook is in stock"
    msg["From"] = SMTP_USER
    msg["To"] = EMAIL_TO
    msg.set_content(body)
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(SMTP_USER, SMTP_PASS)
        server.send_message(msg)


def main():
    listings = fetch_listings()
    seen = load_seen()
    new_items = [item for item in listings if item["id"] not in seen]
    if new_items:
        send_email(new_items)
        seen.update(item["id"] for item in new_items)
        save_seen(seen)
        print(f"Emailed {len(new_items)} new listing(s)")
    else:
        print("No new listings")


if __name__ == "__main__":
    main()
