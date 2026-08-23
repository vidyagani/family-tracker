# Family Live Tracker (consent-based)

A small Flask app that gives you a Zomato/Swiggy-style live map of your
family members' locations — **only for people who explicitly opt in** on
their own phone.

## How it works
1. Each family member opens their own tracking link on their phone and taps
   **"Start Sharing Location"**. Nothing is sent before that tap, and they
   can stop anytime.
2. Their phone's browser reads GPS via `navigator.geolocation.watchPosition`
   and posts it to your server every few seconds.
3. You open `/dashboard` to see everyone as live pins on a map, with a
   bottom sheet showing LIVE / IDLE / OFFLINE status per person — same
   pattern as a food-delivery tracking screen.

## Setup

```bash
pip install -r requirements.txt
python app.py
```

Edit the `FAMILY_MEMBERS` list at the top of `app.py` with real names and
short IDs, e.g.:

```python
FAMILY_MEMBERS = [
    {"id": "amma", "name": "Amma", "phone": "+91 90000 00001"},
    {"id": "appa", "name": "Appa", "phone": "+91 90000 00002"},
]
```

## Dashboard access key

The `/dashboard` page and its underlying data feed are protected by a secret
key, so a leaked link alone can't expose everyone's location. You open it as:

```
https://your-app-url/dashboard?key=YOUR-SECRET-KEY
```

**Locally**, it defaults to `family123` if you don't set anything — fine for
testing on your own machine, but change it before deploying.

**On Render** (or any host), set a real secret as an environment variable:

- Variable name: `DASHBOARD_KEY`
- Value: something long and hard to guess, e.g. `shivamogga-family-7x2k9`

Render → your service → **Environment** tab → **Add Environment Variable**.

Only share the dashboard link (with the key) with yourself / people you trust
to see everyone's location. Tracker links (`/tracker/<id>`) don't need a key
— each person only ever shares their own location, never sees anyone else's.

## Deploying to Render

1. Push this folder to a GitHub repo (private recommended).
2. On [render.com](https://render.com), click **New → Web Service** and
   connect your GitHub repo.
3. Settings:
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `python app.py`
4. Add the `DASHBOARD_KEY` environment variable as described above.
5. Deploy. Render gives you a permanent `https://your-app.onrender.com` URL —
   that's what replaces the `<your-ip>:5000` links from local testing.


When you run `python app.py`, it prints the tracking link for each person
and your dashboard link, e.g.:

```
Amma     -> http://192.168.1.5:5000/tracker/amma
Appa     -> http://192.168.1.5:5000/tracker/appa

Dashboard: http://192.168.1.5:5000/dashboard
```

- Send each person **their own link** (WhatsApp is fine) — not the
  dashboard link.
- For them to reach it, their phone needs to be on the same Wi-Fi as your
  server, or you expose the server publicly (see below).
- Open the dashboard link yourself on your phone or laptop.

### Making it reachable from outside your home Wi-Fi
For real use (family members out and about, not on your home network),
host `app.py` on a small always-on server (a ₹100/month VPS, Render,
Railway, PythonAnywhere, etc.) with HTTPS enabled, since browsers only
allow GPS access over `https://` (or `localhost`) for privacy reasons.
A quick way to test this today without deploying anywhere is a tunnel tool
like `ngrok http 5000`, which gives you a temporary HTTPS URL.

## Notes on this being consent-based
- Tracking only starts after the person taps the button on the tracker
  page — there is no way to trigger it remotely or silently.
- They can stop sharing at any time from the same page.
- Only whoever has the dashboard link can see anyone's location, so keep
  that link private within the family.

## Extending it
- Add authentication (a simple password) on `/dashboard` before deploying
  publicly, so a leaked link doesn't expose everyone's location.
- Add geofencing (e.g. alert when someone leaves/enters a saved place like
  "home" or "office") by comparing new coordinates to a saved lat/lng in
  `app.py`.
- Store location history (not just latest) if you want to replay a day's
  route — just insert into a new table instead of overwriting.
