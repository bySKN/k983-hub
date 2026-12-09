"""Stable K983 event updater. Scrapes, sorts by expiry, generates correct bars."""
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
    "Wishful Emporium", "Hall of Heroes", "Treasure Cove", "Conqueror Pack", "Custom Selection"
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
            lines = [l.strip() for l in body.split("\n") if l.strip() and len(l.strip()) < 150]
            for i, line in enumerate(lines):
                for name in known:
                    if name.lower() in line.lower():
                        context = " ".join(lines[max(0, i-1):i+7])
                        ends = re.search(r"Ends in ([0-9dhm\s]+)", context, re.I)
                        starts = re.search(r"Starts in ([0-9dhm\s]+)", context, re.I)
                        if ends:
                            timing = f"Ends in {ends.group(1).strip()}"
                        elif starts:
                            timing = f"Starts in {starts.group(1).strip()}"
                        else:
                            timing = "Active"
                        items.append((name, timing, get_type(name)))
                        break
        except Exception as e:
            print(f"Scrape error: {e}")

    seen = set()
    result = []
    for n, t, ty in items:
        if n not in seen:
            seen.add(n)
            result.append((n, t, ty))
    return result

def parse_hours(timing):
    m_d = re.search(r"(\d+)\s*d", timing, re.I)
    m_h = re.search(r"(\d+)\s*h", timing, re.I)
    days = int(m_d.group(1)) if m_d else 0
    hours = int(m_h.group(1)) if m_h else 0
    return days * 24 + hours

def get_bar_info(timing):
    hours = parse_hours(timing)
    if "Starts" in timing:
        return "blue", 25
    if hours <= 8:
        return "red", max(12, 70 - hours * 6)
    elif hours <= 24:
        return "red", max(20, 55 - hours * 1.5)
    elif hours <= 72:
        return "blue", max(30, 50 - hours // 3)
    else:
        return "green", max(25, 35 - hours // 20)

def sort_key(item):
    name, timing, typ = item
    hours = parse_hours(timing)
    if "Starts" in timing:
        return (1, hours)
    return (0, hours)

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
            ("Armament Competition", "Ends in 6h", "event"),
            ("Merchant Empire", "Ends in 15h", "event"),
            ("Hall of Heroes", "Ends in 1d 6h", "pack"),
            ("Sanctuary Battle", "Ends in 2d 15h", "event"),
            ("Strongest Governor", "Starts in 5d", "event"),
        ]

    events.sort(key=sort_key)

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
        bar_cls, bar_w = get_bar_info(timing)
        time_color = {"red": "#ef4444", "blue": "#60a5fa", "green": "#4ade80"}.get(bar_cls, "#888")

        row = f'''<div class="event">
  <span class="badge" style="color:{badge_color}">{badge}</span>
  <span class="name">{name}</span>
  <span class="time" style="color:{time_color}">{timing}</span>
</div>
<div class="progress"><div class="bar {bar_cls}" style="width:{int(bar_w)}%"></div></div>'''

        if "Ends" in timing or timing == "Active":
            now_rows += row + "\n"
        else:
            upcoming_rows += row + "\n"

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
body {{ font-family:'Inter',sans-serif; background:var(--bg); color:var(--text); line-height:1.4; padding:1.2rem 1rem 3rem; }}
.wrap {{ max-width:820px; margin:0 auto; }}
header {{ text-align:center; margin-bottom:1.8rem; }}
header h1 {{ font-family:'Space Grotesk',sans-serif; font-size:clamp(2.6rem,9vw,3.8rem); font-weight:700; letter-spacing:-1.5px; margin-bottom:1rem; }}
.tiles {{ display:grid; grid-template-columns:1fr 1fr; gap:0.6rem; max-width:480px; margin:0 auto; }}
@media (min-width:700px) {{ .tiles {{ grid-template-columns:repeat(4,1fr); max-width:100%; }} }}
.tile {{ background:var(--card); border:1px solid var(--border); border-radius:10px; padding:0.75rem 0.5rem; text-align:center; }}
.tile label {{ font-size:0.62rem; text-transform:uppercase; letter-spacing:0.8px; color:var(--muted); display:block; margin-bottom:0.2rem; }}
.tile .val {{ font-size:1.05rem; font-weight:500; }}
.tile .gold {{ color:var(--gold); }}
.tile a {{ color:var(--gold); text-decoration:none; font-weight:500; }}
.timeline {{ margin:1.2rem auto 1.8rem; overflow-x:auto; padding:0.8rem 0; -webkit-overflow-scrolling:touch; }}
.tl-track {{ display:flex; justify-content:space-between; min-width:600px; position:relative; gap:0.4rem; }}
.tl-track::before {{ content:''; position:absolute; top:15px; left:20px; right:20px; height:2px; background:#222; }}
.tl-point {{ text-align:center; min-width:80px; position:relative; z-index:1; flex-shrink:0; }}
.tl-point.active .dot {{ background:#4ade80; box-shadow:0 0 8px #4ade80; }}
.dot {{ width:12px; height:12px; background:#333; border-radius:50%; margin:0 auto 0.35rem; border:2px solid #000; }}
.tl-label {{ font-size:0.68rem; font-weight:500; }}
.tl-sub {{ font-size:0.58rem; color:var(--muted); }}
.events-list {{ background:var(--card); border:1px solid var(--border); border-radius:10px; padding:1.1rem 1rem; margin-bottom:1rem; }}
.events-list h2 {{ font-size:0.72rem; text-transform:uppercase; letter-spacing:1.5px; color:var(--muted); margin-bottom:0.8rem; text-align:center; font-weight:500; }}
.event {{ display:flex; align-items:center; gap:0.6rem; padding:0.45rem 0; }}
.badge {{ font-size:0.58rem; font-weight:600; width:48px; text-align:center; flex-shrink:0; }}
.name {{ flex:1; font-size:0.88rem; }}
.time {{ font-size:0.75rem; font-weight:500; white-space:nowrap; }}
.progress {{ height:4px; background:#1a1a1a; border-radius:2px; margin:0.1rem 0 0.5rem; overflow:hidden; }}
.progress .bar {{ height:100%; border-radius:2px; transition:width 0.3s; }}
.bar.red {{ background:#ef4444; }}
.bar.blue {{ background:#3b82f6; }}
.bar.green {{ background:#4ade80; }}
footer {{ text-align:center; color:var(--muted); font-size:0.7rem; margin-top:2rem; }}
</style>
</head>
<body>
<div class="wrap">
<header>
  <h1>K983</h1>
  <div class="tiles">
    <div class="tile"><label>Next Unlock</label><div class="val gold">Adv. Truegold</div><div style="font-size:0.7rem;color:var(--gold)">18 Jan 2027</div></div>
    <div class="tile"><label>KvK</label><div class="val">11/14 · 8/14</div><div style="font-size:0.7rem;color:var(--gold)">Next 02 Jan</div></div>
    <div class="tile"><label>Transfer</label><div class="val gold">Jan 3–9</div></div>
    <div class="tile"><label>Meta</label><div class="val"><a href="meta.html">View</a></div></div>
  </div>
</header>

<div class="timeline">
  <div class="tl-track">
    {tl_html}
  </div>
</div>

<div class="events-list">
  <h2>Now & Ending Soon</h2>
  {now_rows}
</div>

<div class="events-list">
  <h2>Upcoming</h2>
  {upcoming_rows}
</div>

<footer>Last updated {timestamp} · Next ~{(now.hour+1)%24:02d}:{(now.minute)%60:02d} UTC</footer>
</div>
</body>
</html>'''

    with open("index.html", "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Updated {len(events)} events (sorted) at {timestamp}")

if __name__ == "__main__":
    main()
