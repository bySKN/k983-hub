"""Event updater with progress bars and colored timers."""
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
            return u["name"], u["date"].strftime("%d %b %Y")
    return "Gen 8", "1 Mar 2027"

def parse_timing(timing):
    """Extract hours from timing string for progress bar."""
    m = re.search(r"(\d+)d", timing)
    days = int(m.group(1)) if m else 0
    m = re.search(r"(\d+)h", timing)
    hours = int(m.group(1)) if m else 0
    total = days * 24 + hours
    if total < 12:
        return "red", min(90, 100 - total * 5)
    elif total < 48:
        return "blue", min(70, 50 + total)
    else:
        return "green", min(40, 20 + total // 2)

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
            ("Armament Competition", "Ends in 6h", "event"),
            ("Merchant Empire", "Ends in 15h", "event"),
            ("Hall of Heroes", "Ends in 15h", "pack"),
        ]

    unlock_name, unlock_date = get_next_unlock(today)
    
    timeline = [
        ("Alliance Brawl", "07 Dec", True),
        ("Strongest Gov", "14 Dec", False),
        ("Castle Battle", "19 Dec", False),
        ("Flamedragon", "20 Dec", False),
        ("KvK", "02 Jan", False),
        ("Transfer", "Jan 3\u20139", False),
        ("Adv. Truegold", "18 Jan", False),
    ]
    tl_html = ""
    for name, date, active in timeline:
        cls = "tl-point active" if active else "tl-point"
        tl_html += f'<div class="{cls}"><div class="dot"></div><div class="tl-label">{name}</div><div class="tl-sub">{date}</div></div>'

    now_rows = ""
    upcoming_rows = ""
    for name, timing, typ in events:
        badge = "PACK" if typ == "pack" else "EVENT"
        badge_color = "#c9a227" if typ == "pack" else "#4ade80"
        bar_color, bar_width = parse_timing(timing)
        time_color = "#ef4444" if bar_color == "red" else ("#3b82f6" if bar_color == "blue" else "#4ade80")
        
        row = f'''<div class="event">
<span class="badge" style="color:{badge_color}">{badge}</span>
<span class="name">{name}</span>
<span class="time" style="color:{time_color}">{timing}</span>
</div>
<div class="progress"><div class="bar {bar_color}" style="width:{bar_width}%"></div></div>'''
        
        if "Ends" in timing or "Active" in timing:
            now_rows += row + '\n'
        else:
            upcoming_rows += row + '\n'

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
body {{ font-family:Inter,sans-serif; background:var(--bg); color:var(--text); padding:1rem; }}
.wrap {{ max-width:800px; margin:0 auto; }}
h1 {{ font-family:'Space Grotesk',sans-serif; font-size:clamp(2.5rem,8vw,3.5rem); text-align:center; margin-bottom:1rem; }}
.tiles {{ display:grid; grid-template-columns:repeat(4,1fr); gap:0.5rem; margin-bottom:1.5rem; }}
@media(max-width:600px) {{ .tiles {{ grid-template-columns:1fr 1fr; }} }}
.tile {{ background:var(--card); border:1px solid var(--border); border-radius:8px; padding:0.6rem; text-align:center; }}
.tile label {{ font-size:0.6rem; text-transform:uppercase; color:var(--muted); display:block; }}
.tile .val {{ font-size:1rem; font-weight:500; }}
.tile .gold {{ color:var(--gold); }}
.tile a {{ color:var(--gold); text-decoration:none; }}
.timeline {{ position:relative; margin:1.5rem 0; overflow-x:auto; }}
.tl-track {{ display:flex; justify-content:space-between; min-width:500px; position:relative; padding-top:8px; }}
.tl-track::before {{ content:''; position:absolute; top:14px; left:30px; right:30px; height:2px; background:#2a2a2a; }}
.tl-point {{ text-align:center; position:relative; z-index:1; min-width:60px; }}
.tl-point.active .dot {{ background:#4ade80; box-shadow:0 0 6px #4ade80; }}
.dot {{ width:12px; height:12px; background:#444; border-radius:50%; margin:0 auto 4px; border:2px solid #000; }}
.tl-label {{ font-size:0.65rem; font-weight:500; }}
.tl-sub {{ font-size:0.55rem; color:var(--muted); }}
.events {{ margin:1rem 0; }}
.events h2 {{ font-family:'Space Grotesk',sans-serif; font-size:1rem; color:var(--gold); margin-bottom:0.5rem; }}
.event {{ display:flex; align-items:center; gap:0.5rem; padding:0.35rem 0; }}
.badge {{ font-size:0.55rem; font-weight:600; width:42px; }}
.name {{ flex:1; font-size:0.85rem; }}
.time {{ font-size:0.75rem; font-weight:500; }}
.progress {{ height:3px; background:#1a1a1a; border-radius:2px; margin:0 0 0.4rem; overflow:hidden; }}
.progress .bar {{ height:100%; border-radius:2px; }}
.bar.red {{ background:#ef4444; }}
.bar.blue {{ background:#3b82f6; }}
.bar.green {{ background:#4ade80; }}
footer {{ text-align:center; color:var(--muted); font-size:0.65rem; margin-top:1.5rem; }}
</style>
</head>
<body>
<div class="wrap">
<h1>K983</h1>
<div class="tiles">
<div class="tile"><label>Next Unlock</label><div class="val gold">{unlock_name}</div><div style="font-size:0.7rem;color:var(--gold)">{unlock_date}</div></div>
<div class="tile"><label>KvK</label><div class="val">11/14 · 8/14</div><div style="font-size:0.7rem;color:var(--gold)">Next 02 Jan</div></div>
<div class="tile"><label>Transfer</label><div class="val gold">Jan 3–9</div></div>
<div class="tile"><label>Meta</label><div class="val"><a href="meta.html">View</a></div></div>
</div>

<div class="timeline">
<div class="tl-track">
{tl_html}
</div>
</div>

<div class="events">
<h2>Now & Ending Soon</h2>
{now_rows}
</div>

<div class="events">
<h2>Upcoming</h2>
{upcoming_rows}
</div>

<footer>Last updated {timestamp} · Next ~{(now.hour+1)%24:02d}:{(now.minute)%60:02d} UTC</footer>
</div>
</body>
</html>'''

    with open("index.html", "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Updated {len(events)} events at {timestamp}")

if __name__ == "__main__":
    main()
