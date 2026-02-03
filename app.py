import os
import time
from flask import Flask, request, jsonify, redirect

app = Flask(__name__)

# Optional: send leads to a webhook (Zapier/n8n/Make/Discord/Slack)
LEAD_WEBHOOK_URL = os.environ.get("LEAD_WEBHOOK_URL", "").strip()

def post_webhook(payload: dict) -> bool:
    if not LEAD_WEBHOOK_URL:
        return False
    try:
        import requests
        r = requests.post(LEAD_WEBHOOK_URL, json=payload, timeout=8)
        return 200 <= r.status_code < 300
    except Exception:
        return False

@app.get("/")
def home():
    return "OK"

@app.post("/api/lead")
def lead():
    # Works for HTML <form> posts (application/x-www-form-urlencoded) and JSON
    data = {}
    if request.is_json:
        data = request.get_json(silent=True) or {}
    else:
        data = request.form.to_dict()

    # Honeypot: if "website" is filled, it's probably a bot
    if (data.get("website") or "").strip():
        return ("", 204)

    name = (data.get("name") or "").strip()
    phone = (data.get("phone") or "").strip()
    email = (data.get("email") or "").strip()
    address = (data.get("address") or "").strip()
    message = (data.get("message") or "").strip()
    niche = (data.get("niche") or "Water Damage Restoration").strip()
    city = (data.get("city") or "Phoenix, AZ").strip()

    if len(name) < 2 or len(phone) < 7 or len(message) < 5:
        # If it's coming from a browser form, send them back with an error flag
        ref = request.headers.get("Referer")
        if ref:
            return redirect(ref.split("#")[0] + "?sent=0", code=302)
        return jsonify({"ok": False, "error": "Missing required fields"}), 400

    payload = {
        "ts": int(time.time()),
        "niche": niche,
        "city": city,
        "name": name,
        "phone": phone,
        "email": email or None,
        "address": address or None,
        "message": message,
        "ip": request.headers.get("X-Forwarded-For", request.remote_addr),
        "ua": request.headers.get("User-Agent", ""),
    }

    delivered = post_webhook(payload)

    # If user submitted from your GitHub Pages site, bounce them back to the site with success
    ref = request.headers.get("Referer")
    if ref:
        base = ref.split("#")[0]
        return redirect(base + "?sent=1", code=302)

    return jsonify({"ok": True, "delivered": delivered})
