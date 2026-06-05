# Audiomack Chart Tracker — Setup Guide

Search all Audiomack geo-chart territories at once and see every chart placement for a song. No API registration required.

---

## Step 1 — Run Locally (to test before deploying)

Make sure Python is installed. Open Terminal and run:

```bash
# Navigate into the project folder
cd path/to/audiomack-tracker

# Install dependencies
pip install -r requirements.txt

# Start the server
python app.py
```

Then open **http://localhost:5000** in your browser and search for any song.

---

## Step 2 — Deploy to Railway (shareable URL for your team)

1. Go to **https://railway.app** and sign up for a free account
2. Push the `audiomack-tracker` folder to a GitHub repo
3. In Railway: **New Project → Deploy from GitHub repo** → select your repo
4. Once deployed, go to **Settings → Networking → Generate Domain**
5. Share that URL with your team — works in any browser, no install needed

No environment variables required. The app works out of the box.

---

## How to Use

- Type a song and/or artist in the search box (e.g. `Victony FRE$H`)
- Click **Search All Charts**
- Results stream in live as each territory is scanned
- Color-coded positions: 🥇 #1 · 🥈 #2 · 🥉 #3 · orange = top 10
- Click **View Chart** to open the full territory chart on Audiomack
- Click **Song ↗** to open the song's Audiomack page

---

## Notes

- First search may take 15–30 seconds as all territories are scanned concurrently
- Territory list is cached for 12 hours and auto-refreshes
- Search is fuzzy — `FRE$H`, `Victony`, or both all work
