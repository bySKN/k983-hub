"""Minimal event updater for Kingdom 983. Generates index.html."""
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from datetime import datetime, timezone
import time
import re

def setup_driver():
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,1080")
    return webdriver.Chrome(options=options)

EVENT_NAMES = [
    "Hero Rally", "Kingdom of Power", "Alliance Championship", "Finder's Fortune",
    "Alliance Brawl", "Merchant Empire", "Swordland Showdown", "Armament Competition",
    "Sanctuary Battle", "Call of the Sovereign", "Mystic Divination", "Wavebound Voyage",
    "Champagne Fair", "Officer Project", "Hero Ascension Fund", "Flamedragon Tyrant",
    "Strongest Governor", "Castle Battle"
]

PACK_NAMES = [
    "Custom Pet Chest", "Enhance Gear", "Hall of Governors", "Master's Collection",
    "Wishful Emporium", "Hall of Heroes", "Treasure Cove", "Conqueror Pack"
]

def get_type(name):
    for p in PACK_NAMES:
        if p.lower() in name.lower():
            return "pack"
    return "event"

def scrape_events(driver):
    urls = [
        "https://kingshot.net/calendar?kingdom=983",
        "https://kingshot.net/calendar?kingdom=983&week=2026-12-14"
    ]
    items = []
    known = EVENT_NAMES + PACK_NAMES

    for url in urls:
        try:
            driver.get(url)
            time.sleep(6)
            body = driver.find_element(By.TAG_NAME, "body").text
            lines = body.split("\n")
            for i, line in enumerate(lines):
                line = line.strip()
                if not line or len(line) > 120:
                    continue
                for name in known:
                    if name.lower() in line.lower():
                        context = " ".join(lines[max(0, i-1):i+6])
                        ends = re.search(r"Ends in ([0-9dhm ]+)", context, re.I)
                        starts = re.search(r"Starts in ([0-9dhm ]+)", context, re.I)
                        timing = f"Ends in {ends.group(1).strip()}" if ends else (f"Starts in {starts.group(1).strip()}" if starts else "Active")
                        items.append((name, timing, get_type(name)))
                        break
        except Exception as e:
            print(f"Error: {e}")

    seen = set()
    return [(n, t, ty) for n, t, ty in items if not (n in seen or seen.add(n))][:20]

def main():
    now = datetime.now(timezone.utc)
    timestamp = now.strftime("%d %B %Y, %H:%M UTC")
    
    driver = setup_driver()
    try:
        events = scrape_events(driver)
    finally:
        driver.quit()

    if len(events) < 3:
        events = [
            ("Kingdom of Power", "Active", "event"),
            ("Armament Competition", "Active", "event"),
            ("Hall of Heroes", "Active", "pack"),
        ]

    rows = ""
    for name, timing, typ in events:
        badge = "PACK" if typ == "pack" else "EVENT"
        color = "#c9a227" if typ == "pack" else "#4ade80"
        rows += f'<div class="row"><span class="badge" style="color:{color}">{badge}</span><span class="name">{name}</span><span class="time">{timing}</span></div>\n'

    html = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>K983</title>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Space+Grotesk:wght@600;700&display=swap" rel="stylesheet">
<style>
:root {{ --bg:#000; --card:#0f0f0f; --border:#1f1f1f; --text:#fff; --muted:#888; --gold:#c9a227; }}
* {{ box-sizing:border-box; margin:0; padding:0; }}
body {{ font-family:'Inter',sans-serif; background:var(--bg); color:var(--text); padding:1.5rem 1rem; }}
.wrap {{ max-width:720px; margin:0 auto; }}
h1 {{ font-family:'Space Grotesk',sans-serif; font-size:2rem; text-align:center; margin-bottom:1.5rem; }}
.row {{ display:flex; align-items:center; gap:0.75rem; padding:0.6rem 0.8rem; border-bottom:1px solid var(--border); }}
.badge {{ font-size:0.65rem; font-weight:600; width:48px; }}
.name {{ flex:1; }}
.time {{ color:var(--muted); font-size:0.85rem; }}
footer {{ text-align:center; color:var(--muted); font-size:0.75rem; margin-top:2rem; }}
a {{ color:var(--gold); text-decoration:none; }}
</style>
</head>
<body>
<div class="wrap">
<h1>K983</h1>
<div style="text-align:center;margin-bottom:1.5rem;"><a href="meta.html">Meta</a></div>
{rows}
<footer>Last updated {timestamp}</footer>
</div>
</body>
</html>'''

    with open("index.html", "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Updated {len(events)} events at {timestamp}")

if __name__ == "__main__":
    main()
