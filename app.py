"""
Family Location Tracker — consent-based GPS sharing + live dashboard.

How it works
------------
1. Each family member opens /tracker/<person_id> on THEIR OWN phone browser.
   They see a clear consent screen and must tap "Start Sharing Location".
   Nothing is tracked before that explicit tap, and they can stop anytime.
2. Their browser uses the device GPS (via the Geolocation API) and posts
   coordinates to this server every few seconds.
3. You open /dashboard on your own phone/laptop to see everyone live on a
   map, Zomato/Swiggy style, with a moving pin + last-seen time per person.

Run:
    pip install flask
    python app.py

Then visit http://<your-ip>:5000/dashboard
"""

import sqlite3
import time
from pathlib import Path
from flask import Flask, request, jsonify, render_template, g, abort

APP_DIR = Path(__file__).parent
DB_PATH = APP_DIR / "tracker.db"

app = Flask(__name__)


# ---------- Dashboard access key ----------
# Anyone with this key (in the URL) can see everyone's live location, so
# keep it secret. Set it as an environment variable on your host (Render:
# Environment tab). Locally it falls back to "family123" for convenience —
# CHANGE THIS before sharing your deployed link with anyone.
import os
DASHBOARD_KEY = os.environ.get("DASHBOARD_KEY", "family123")


# ---------- People you're tracking (edit this list) ----------
# id: a short unique slug used in the tracking link, e.g. /tracker/amma
# name: display name shown on the dashboard
# phone: for your own reference only (not used to fetch location remotely —
#        the phone itself sends its GPS after consent)
FAMILY_MEMBERS = [
    {"id": "father", "name": "Ganesh B", "phone": "+91 99165 28687"},
    {"id": "wife", "name": "Vidya K", "phone": "+91 63624 74843"},
    {"id": "father2ndno", "name": "Ganesh", "phone": "+91 94808 32147"},
]


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS locations (
            person_id TEXT PRIMARY KEY,
            name TEXT,
            lat REAL,
            lng REAL,
            accuracy REAL,
            speed REAL,
            updated_at REAL,
            sharing INTEGER DEFAULT 1
        )
        """
    )
    conn.commit()
    conn.close()


def find_person(person_id):
    return next((p for p in FAMILY_MEMBERS if p["id"] == person_id), None)


# ---------------- Pages ----------------

@app.route("/tracker/<person_id>")
def tracker_page(person_id):
    person = find_person(person_id)
    if not person:
        abort(404)
    return render_template("tracker.html", person=person)


@app.route("/dashboard")
def dashboard_page():
    if request.args.get("key") != DASHBOARD_KEY:
        return "Missing or incorrect ?key= in the URL.", 403
    return render_template("dashboard.html", members=FAMILY_MEMBERS, key=DASHBOARD_KEY)


# ---------------- API ----------------

@app.route("/api/location/<person_id>", methods=["POST"])
def update_location(person_id):
    person = find_person(person_id)
    if not person:
        return jsonify({"error": "unknown person_id"}), 404

    data = request.get_json(force=True)
    lat = data.get("lat")
    lng = data.get("lng")
    accuracy = data.get("accuracy")
    speed = data.get("speed")

    if lat is None or lng is None:
        return jsonify({"error": "lat/lng required"}), 400

    db = get_db()
    db.execute(
        """
        INSERT INTO locations (person_id, name, lat, lng, accuracy, speed, updated_at, sharing)
        VALUES (?, ?, ?, ?, ?, ?, ?, 1)
        ON CONFLICT(person_id) DO UPDATE SET
            lat=excluded.lat, lng=excluded.lng, accuracy=excluded.accuracy,
            speed=excluded.speed, updated_at=excluded.updated_at, sharing=1
        """,
        (person_id, person["name"], lat, lng, accuracy, speed, time.time()),
    )
    db.commit()
    return jsonify({"status": "ok"})


@app.route("/api/stop/<person_id>", methods=["POST"])
def stop_sharing(person_id):
    db = get_db()
    db.execute("UPDATE locations SET sharing=0 WHERE person_id=?", (person_id,))
    db.commit()
    return jsonify({"status": "stopped"})


@app.route("/api/locations")
def all_locations():
    if request.args.get("key") != DASHBOARD_KEY:
        return jsonify({"error": "unauthorized"}), 403
    db = get_db()
    rows = db.execute("SELECT * FROM locations").fetchall()
    by_id = {r["person_id"]: dict(r) for r in rows}

    result = []
    for person in FAMILY_MEMBERS:
        row = by_id.get(person["id"])
        if row:
            result.append(
                {
                    "id": person["id"],
                    "name": person["name"],
                    "lat": row["lat"],
                    "lng": row["lng"],
                    "accuracy": row["accuracy"],
                    "speed": row["speed"],
                    "updated_at": row["updated_at"],
                    "sharing": bool(row["sharing"]),
                    "seconds_ago": time.time() - row["updated_at"],
                }
            )
        else:
            result.append(
                {
                    "id": person["id"],
                    "name": person["name"],
                    "lat": None,
                    "lng": None,
                    "sharing": False,
                    "seconds_ago": None,
                }
            )
    return jsonify(result)


init_db()  # always ensure the table exists, however the app is started

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    is_local = "PORT" not in os.environ  # Render/most hosts set PORT; local runs won't have it

    if is_local:
        print("\nTracking links to send your family members:")
        for p in FAMILY_MEMBERS:
            print(f"  {p['name']:8s} -> http://<your-ip>:{port}/tracker/{p['id']}")
        print("\nYour live dashboard:")
        print(f"  http://<your-ip>:{port}/dashboard\n")

    app.run(host="0.0.0.0", port=port, debug=is_local)
