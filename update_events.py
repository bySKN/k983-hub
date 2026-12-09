"""Full event updater that preserves the original K983 hub design."""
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
    "Strongest Governor", "Castle Battle", "Alliance Mobilization"
]

PACK_NAMES = [
    "Custom Pet Chest", "Enhance Gear", "Hall of Governors", "Master's Collection",
    "Wishful Emporium", "Hall of Heroes", "Treasure Cove", "Conqueror Pack"
]

UNLOCKS = [
    {"name": "Gen 7", "date": datetime(2026, 12, 7, tzinfo=timezone.utc).date()},
    {"name": "Adv. Truegold", "date": datetime(2027, 1, 18, tzinfo=timezone.utc).date()},
    {"name": "Gen 8", "date": datetime(2027, 3, 1, tzinfo=timezone.utc).date()},
]

def get_type(name):
    for p in PACK_NAMES:
        if p.lower() in name.lower():
            return "pack"
    return "event"

def scrape_events(driver):
    urls = [
        "https://kingshot.net/calendar?kingdom=983",
        "https://kingshot.net/calendar?kingdom=983&week=2026-12-14",
        "https://kingshot.net/calendar?kingdom=983&week=2026-12-07"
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
                if not line or len(line) > 140:
                    continue
                for name in known:
                    if name.lower() in line.lower():
                        context = " ".join(lines[max(0, i-1):i+8])
                        ends = re.search(r"Ends in ([0-9dhm ]+)", context, re.I)
                        starts = re.search(r"Starts in ([0-9dhm ]+)", context, re.I)
                        timing = f"Ends in {ends.group(1).strip()}" if ends else (f"Starts in {starts.group(1).strip()}" if starts else "Active")
                        items.append((name, timing, get_type(name)))
                        break
        except Exception as e:
            print(f"Scrape error: {e}")

    seen = set()
    return [(n, t, ty) for n, t, ty in items if not (n in seen or seen.add(n))][:25]

def get_next_unlock(today):
    for u in UNLOCKS:
        if u["date"] > today:
            days = (u["date"] - today).days
            return u["name"], u["date"].strftime("%d %b"), days
    return "Gen 8", "1 Mar 2027", 0

def main():
    now = datetime.now(timezone.utc)
    timestamp = now.strftime("%d %B %Y, %H:%M UTC")
    today = now.date()
    
    driver = setup_driver()
    try:
        events = scrape_events(driver)
    finally:
        driver.quit()

    if len(events) < 3:
        events = [
            ("Kingdom of Power", "Ends in 6h", "event"),
            ("Armament Competition", "Ends in 1d 6h", "event"),
            ("Hall of Heroes", "Ends in 1d 6h", "pack"),
            ("Call of the Sovereign", "Starts in 6h", "event"),
        ]

    unlock_name, unlock_date, unlock_days = get_next_unlock(today)
    
    timeline = [
        ("Alliance Brawl", "7 Dec", True),
        ("Strongest Gov", "14 Dec", False),
        ("Castle Battle", "19 Dec", False),
        ("Flamedragon", "20 Dec", False),
    ]
    tl_html = ""
    for name, date, active in timeline:
        cls = "tl-item active" if active else "tl-item"
        tl_html += f'<div class="{cls}"><div class="dot"></div><div class="name">{name}</div><div class="date">{date}</div></div>'

    rows = ""
    for name, timing, typ in events:
        badge = "PACK" if typ == "pack" else "EVENT"
        color = "#c9a227" if typ == "pack" else "#4ade80"
        rows += f'<div class="event"><span class="badge" style="color:{color}">{badge}</span><span class="name">{name}</span><span class="time">{timing}</span></div>\n'

    html = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>K983</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap" rel="stylesheet">
<style>
:root {{ --bg:#000; --card:#0f0f0f; --border:#1f1f1f; --text:#fff; --muted:#888; --gold:#c9a227; }}
* {{ box-sizing:border-box; margin:0; padding:0; }}
body {{ font-family:'Inter',sans-serif; background:var(--bg); color:var(--text); line-height:1.45; padding:1.2rem 1rem 3rem; }}
.wrap {{ max-width:820px; margin:0 auto; }}
header {{ text-align:center; margin-bottom:2rem; }}
header h1 {{ font-family:'Space Grotesk',sans-serif; font-size:clamp(2.8rem,10vw,4.2rem); font-weight:700; letter-spacing:-2px; line-height:0.9; margin-bottom:1rem; }}
.tiles {{ display:grid; grid-template-columns:1fr 1fr; gap:0.65rem; max-width:480px; margin:0 auto; }}
@media (min-width:700px) {{ .tiles {{ grid-template-columns:repeat(4,1fr); max-width:100%; }} }}
.tile {{ background:var(--card); border:1px solid var(--border); border-radius:8px; padding:0.75rem 0.5rem; text-align:center; }}
.tile label {{ font-size:0.65rem; text-transform:uppercase; letter-spacing:1px; color:var(--muted); display:block; margin-bottom:0.25rem; }}
.tile .val {{ font-size:1.05rem; font-weight:500; }}
.tile .val.gold {{ color:var(--gold); }}
.tile .sub {{ font-size:0.75rem; color:var(--gold); font-weight:500; margin-top:0.2rem; }}
.timeline {{ margin:1rem auto 1.5rem; max-width:720px; overflow-x:auto; padding-bottom:0.5rem; }}
.tl-line {{ display:flex; justify-content:space-between; align-items:flex-start; gap:0.8rem; min-width:max-content; padding:0.5rem 0; }}
.tl-item {{ text-align:center; min-width:90px; }}
.tl-item .dot {{ width:10px; height:10px; background:#333; border-radius:50%; margin:0 auto 0.4rem; }}
.tl-item.active .dot {{ background:#4ade80; }}
.tl-item .name {{ font-size:0.8rem; font-weight:500; }}
.tl-item .date {{ font-size:0.7rem; color:var(--muted); }}
.section {{ margin:1.5rem 0; }}
.section h2 {{ font-family:'Space Grotesk',sans-serif; font-size:1.1rem; margin-bottom:0.8rem; color:var(--gold); }}
.event {{ display:flex; align-items:center; gap:0.75rem; padding:0.55rem 0; border-bottom:1px solid var(--border); }}
.event .badge {{ font-size:0.65rem; font-weight:600; width:50px; text-align:center; }}
.event .name {{ flex:1; }}
.event .time {{ color:var(--muted); font-size:0.8rem; }}
footer {{ text-align:center; color:var(--muted); font-size:0.75rem; margin-top:2.5rem; }}
a {{ color:var(--gold); text-decoration:none; }}
</style>
</head>
<body>
<div class="wrap">
<header>
<h1>K983</h1>
<div class="tiles">
<div class="tile"><label>Next Unlock</label><div class="val gold">{unlock_name}</div><div class="sub">{unlock_date}</div></div>
<div class="tile"><label>KvK</label><div class="val">Prep</div><div class="sub">19 Dec</div></div>
<div class="tile"><label>Transfer</label><div class="val">Closed</div><div class="sub">Next: TBD</div></div>
<div class="tile"><label>Server</label><div class="val">983</div><div class="sub">Active</div></div>
</div>
</header>
<div class="timeline"><div class="tl-line">{tl_html}</div></div>
<div class="section"><h2>Events</h2>{rows}</div>
<footer>Last updated {timestamp}<br><a href="meta.html">Meta</a></footer>
</div>
</body>
</html>'''

    with open("index.html", "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Updated {len(events)} events at {timestamp}")

if __name__ == "__main__":
    main()
