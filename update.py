from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from datetime import datetime, timezone, timedelta
import time
import re

def setup_driver():
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
    return webdriver.Chrome(options=options)

EVENT_NAMES = [
    "Hero Rally", "Kingdom of Power", "Alliance Championship", "Finder's Fortune",
    "Alliance Brawl", "Merchant Empire", "Swordland Showdown", "Armament Competition",
    "Sanctuary Battle", "Call of the Sovereign", "Mystic Divination", "Wavebound Voyage",
    "Champagne Fair", "Officer Project", "Hero Ascension Fund", "Flamedragon Tyrant",
    "Flamedragon Tyrant battle", "Swordland Summit League", "Viking Vengeance",
    "Cesares Fury", "Champion's Way", "Strongest Governor", "Eternity's Reach",
    "Golden Glaives", "All Out", "Castle Battle"
]

PACK_NAMES = [
    "Custom Pet Chest", "Enhance Gear", "Hall of Governors", "Master's Collection",
    "Wishful Emporium", "Hall of Heroes", "Treasure Cove", "Conqueror Pack",
    "Custom Selection", "Treasure Cove Pack", "Governor Stamina", "Custom Forging Set",
    "Lucky Chip Pack", "City Boost Pack", "Truegold Wonders", "Hope Market"
]

UNLOCKS = [
    {"name": "Generation 7 Heroes & Pets", "date": datetime(2026, 12, 7, tzinfo=timezone.utc).date()},
    {"name": "Advanced Truegold Research", "date": datetime(2027, 1, 18, tzinfo=timezone.utc).date()},
    {"name": "Generation 8 Heroes", "date": datetime(2027, 3, 1, tzinfo=timezone.utc).date()},
    {"name": "Generation 9 + Governor Gear Infusion", "date": datetime(2027, 5, 24, tzinfo=timezone.utc).date()},
    {"name": "Truegold 9 & 10", "date": datetime(2027, 7, 5, tzinfo=timezone.utc).date()},
]

def get_type(name):
    for p in PACK_NAMES:
        if p.lower() in name.lower():
            return "pack"
    return "event"

def parse_hours(text):
    if not text:
        return 9999
    text = text.lower()
    hours = 0
    m = re.search(r"(\d+)\s*d", text)
    if m:
        hours += int(m.group(1)) * 24
    m = re.search(r"(\d+)\s*h", text)
    if m:
        hours += int(m.group(1))
    m = re.search(r"(\d+)\s*m", text)
    if m and hours == 0:
        hours = max(1, int(m.group(1)) // 60)
    return hours if hours > 0 else 9999

def classify(timing):
    t = timing.lower()
    hours = parse_hours(timing)
    if "ends in" in t:
        if hours <= 24:
            return "ending", "red", min(95, 70 + (24 - hours) * 1)
        else:
            return "running", "blue", max(40, 70 - hours)
    elif "starts in" in t:
        return "coming", "green", max(15, 40 - hours // 2)
    return "running", "blue", 50

def extract_timing(context):
    ends = re.search(r"Ends in ([0-9dhm ]+)", context, re.I)
    starts = re.search(r"Starts in ([0-9dhm ]+)", context, re.I)
    if ends:
        return f"Ends in {ends.group(1).strip()}"
    if starts:
        return f"Starts in {starts.group(1).strip()}"
    return "Active"

def get_current_unlock(today):
    for unlock in UNLOCKS:
        if unlock["date"] > today:
            days = (unlock["date"] - today).days
            return unlock, days
    return UNLOCKS[-1], 0

def scrape_events(driver):
    driver.get("https://kingshot.net/calendar?kingdom=983")
    time.sleep(7)

    items = []
    try:
        body = driver.find_element(By.TAG_NAME, "body").text
        lines = body.split("\n")
        known = EVENT_NAMES + PACK_NAMES

        for i, line in enumerate(lines):
            line = line.strip()
            if not line or len(line) > 120:
                continue
            for name in known:
                if name.lower() in line.lower():
                    context = " ".join(lines[max(0, i-1):i+6])
                    typ = get_type(name)
                    timing = extract_timing(context)
                    status, color, width = classify(timing)
                    clean_name = name.replace(" battle", "").strip()
                    items.append((clean_name, timing, typ, status, color, width))
                    break

        seen = set()
        unique_items = []
        for item in items:
            if item[0] not in seen:
                seen.add(item[0])
                unique_items.append(item)

        def sort_key(item):
            timing = item[1].lower()
            h = parse_hours(timing)
            if "ends in" in timing:
                return (0, h)
            if "starts in" in timing:
                return (1, h)
            return (2, 9999)

        unique_items.sort(key=sort_key)
        return unique_items[:25]

    except Exception as e:
        print("Scraping error:", e)
        return []

def main():
    now = datetime.now(timezone.utc)
    timestamp = now.strftime("%d %B %Y, %H:%M UTC")

    open_date = datetime(2025, 9, 11, tzinfo=timezone.utc)
    day_count = (now.date() - open_date.date()).days + 1
    today = now.date()

    driver = setup_driver()
    try:
        all_events = scrape_events(driver)
        print(f"Found {len(all_events)} events")
    finally:
        driver.quit()

    if len(all_events) < 5:
        all_events = [
            ("Kingdom of Power", "Ends in 14h", "event", "ending", "red", 90),
            ("Armament Competition", "Ends in 1d 14h", "event", "running", "blue", 55),
            ("Finder's Fortune", "Ends in 1d 14h", "event", "running", "blue", 55),
            ("Hall of Heroes", "Ends in 1d 14h", "pack", "running", "blue", 55),
            ("Call of the Sovereign", "Starts in 14h", "event", "coming", "green", 25),
            ("Sanctuary Battle", "Starts in 14h", "event", "coming", "green", 25),
            ("Officer Project", "Starts in 1d 14h", "event", "coming", "green", 20),
            ("Flamedragon Tyrant", "Starts in 12d", "event", "coming", "green", 15),
        ]

    current = [e for e in all_events if e[3] in ("running", "ending")]
    future = [e for e in all_events if e[3] == "coming"]

    next_unlock, days_left = get_current_unlock(today)
    if days_left <= 0:
        unlock_text = "Available"
        unlock_small = next_unlock["name"]
    elif days_left == 1:
        unlock_text = "Tomorrow"
        unlock_small = next_unlock["name"]
    else:
        unlock_text = f"In {days_left}d"
        unlock_small = next_unlock["name"]

    gen7_date = datetime(2026, 12, 7, tzinfo=timezone.utc).date()
    current_gen = "7" if today >= gen7_date else "6"
    next_gen_text = "Live" if current_gen == "7" else "Next: Gen 7"

    def render_events(events):
        html = ""
        for e in events:
            name, timing, typ, status, color, width = e
            badge = '<span class="badge event">Event</span>' if typ == "event" else '<span class="badge pack">Pack</span>'
            html += f'''<div class="event {status}">
              <div class="event-left">{badge}<strong>{name}</strong></div>
              <div class="event-right">
                <div class="timing {color}">{timing}</div>
                <div class="progress"><div class="bar {color}" style="width:{width}%"></div></div>
              </div>
            </div>\n'''
        return html

    def render_unlocks(today):
        html = ""
        for unlock in UNLOCKS:
            days = (unlock["date"] - today).days
            if days < 0:
                continue
            highlight = " highlight" if unlock == next_unlock else ""
            days_label = "Now" if days <= 0 else (f"{days}d" if days < 60 else unlock["date"].strftime("%d %b"))
            html += f'''<div class="tl-item{highlight}">
              <div><strong>{unlock["name"]}</strong></div>
              <div class="date">{days_label}</div>
            </div>\n'''
        return html

    has_future = len(future) > 0

    html = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Kingdom 983</title>
<style>
  :root {{
    --bg: #000000;
    --card: #0f0f0f;
    --border: #1f1f1f;
    --text: #ffffff;
    --muted: #888888;
    --gold: #c9a227;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    background: var(--bg);
    color: var(--text);
    line-height: 1.4;
    padding: 1.5rem 1rem 3rem;
    font-weight: 300;
  }}
  .wrap {{ max-width: 900px; margin: 0 auto; }}
  header {{
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
    margin-bottom: 1.5rem;
    flex-wrap: wrap;
    gap: 1rem;
  }}
  header h1 {{
    font-size: clamp(2.4rem, 6vw, 4.2rem);
    font-weight: 500;
    letter-spacing: -1.5px;
    line-height: 0.95;
  }}
  header .meta {{ color: var(--muted); font-size: 0.95rem; }}
  .timeline-bar {{
    display: flex;
    gap: 0.6rem;
    overflow-x: auto;
    padding-bottom: 0.5rem;
    margin-bottom: 1.8rem;
  }}
  .tl-card {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 0.7rem 0.9rem;
    min-width: 140px;
    flex-shrink: 0;
  }}
  .tl-card.active {{
    border-color: var(--gold);
    background: #111;
  }}
  .tl-card label {{
    font-size: 0.65rem;
    text-transform: uppercase;
    letter-spacing: 1px;
    color: var(--muted);
  }}
  .tl-card .val {{
    font-size: 1.1rem;
    margin-top: 0.2rem;
  }}
  .tl-card .sub {{
    font-size: 0.75rem;
    color: var(--muted);
  }}
  .events-list {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 1.4rem 1.3rem;
    margin-bottom: 1rem;
  }}
  .events-list h2 {{
    font-size: 0.8rem;
    text-transform: uppercase;
    letter-spacing: 2px;
    color: var(--muted);
    margin-bottom: 1rem;
  }}
  .event {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 0.75rem 0;
    border-bottom: 1px solid #1a1a1a;
    font-size: 0.95rem;
  }}
  .event:last-child {{ border-bottom: none; }}
  .event-left {{ display: flex; align-items: center; gap: 0.4rem; }}
  .event-right {{ text-align: right; min-width: 150px; }}
  .timing {{
    font-size: 0.82rem;
    margin-bottom: 4px;
    font-weight: 500;
  }}
  .timing.red {{ color: #f87171; }}
  .timing.blue {{ color: #60a5fa; }}
  .timing.green {{ color: #4ade80; }}
  .progress {{
    height: 3px;
    background: #222;
    border-radius: 2px;
    overflow: hidden;
  }}
  .bar {{
    height: 100%;
    border-radius: 2px;
  }}
  .bar.red {{ background: #ef4444; }}
  .bar.blue {{ background: #3b82f6; }}
  .bar.green {{ background: #22c55e; }}
  .badge {{
    display: inline-block;
    font-size: 0.62rem;
    font-weight: 600;
    letter-spacing: 0.5px;
    padding: 0.15rem 0.4rem;
    border-radius: 4px;
    text-transform: uppercase;
  }}
  .badge.event {{
    background: #1e3a5f;
    color: #93c5fd;
  }}
  .badge.pack {{
    background: #3f2e1e;
    color: #fbbf24;
  }}
  .more-events {{
    display: none;
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 1.4rem 1.3rem;
    margin-bottom: 2rem;
  }}
  .more-events.show {{ display: block; }}
  .toggle-btn {{
    display: {'block' if has_future else 'none'};
    margin: 0.5rem auto 2rem;
    background: transparent;
    border: 1px solid var(--border);
    color: var(--muted);
    padding: 0.6rem 1.4rem;
    border-radius: 6px;
    cursor: pointer;
    font-size: 0.85rem;
    letter-spacing: 0.5px;
  }}
  .toggle-btn:hover {{ color: var(--text); border-color: #444; }}
  .stats-row {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 1rem;
    margin-bottom: 2rem;
  }}
  @media (max-width: 600px) {{
    .stats-row {{ grid-template-columns: 1fr; }}
  }}
  .stat-box {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 1rem 1.1rem;
  }}
  .stat-box h3 {{
    font-size: 0.7rem;
    text-transform: uppercase;
    letter-spacing: 1.5px;
    color: var(--muted);
    margin-bottom: 0.6rem;
  }}
  .stat-box .big {{
    font-size: 1.4rem;
    margin-bottom: 0.2rem;
  }}
  .stat-box .small {{
    font-size: 0.8rem;
    color: var(--muted);
  }}
  .timeline {{ margin-top: 1rem; }}
  .timeline h2 {{
    font-size: 0.8rem;
    text-transform: uppercase;
    letter-spacing: 2px;
    color: var(--muted);
    margin-bottom: 1rem;
  }}
  .tl-item {{
    display: flex;
    justify-content: space-between;
    padding: 0.7rem 0;
    border-bottom: 1px solid #1a1a1a;
  }}
  .tl-item:last-child {{ border-bottom: none; }}
  .tl-item.highlight strong {{ color: var(--gold); }}
  .update-note {{
    margin-top: 2rem;
    text-align: center;
    color: var(--muted);
    font-size: 0.8rem;
  }}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <h1>Kingdom 983</h1>
    <div class="meta">Day {day_count} \u00b7 Opened 11 Sep 2025</div>
  </header>

  <div class="timeline-bar">
    <div class="tl-card">
      <label>Generation</label>
      <div class="val">{current_gen}</div>
      <div class="sub">{next_gen_text}</div>
    </div>
    <div class="tl-card active">
      <label>Next Unlock</label>
      <div class="val">{unlock_text}</div>
      <div class="sub">{unlock_small}</div>
    </div>
    <div class="tl-card">
      <label>Truegold</label>
      <div class="val">TG8</div>
      <div class="sub">War Academy</div>
    </div>
    <div class="tl-card">
      <label>KvK</label>
      <div class="val">11/14 \u00b7 8/14</div>
      <div class="sub">Prep \u00b7 Castle</div>
    </div>
    <div class="tl-card">
      <label>Transfer</label>
      <div class="val">Jan 3\u20139</div>
      <div class="sub">Next window</div>
    </div>
  </div>

  <div class="events-list">
    <h2>Now & Ending Soon</h2>
    {render_events(current)}
  </div>

  <button class="toggle-btn" onclick="toggleMore()">Show upcoming events</button>

  <div class="more-events" id="moreEvents">
    <h2 style="font-size:0.8rem; text-transform:uppercase; letter-spacing:2px; color:#888; margin-bottom:1rem;">Upcoming (sorted by start)</h2>
    {render_events(future)}
  </div>

  <div class="timeline">
    <h2>Upcoming Unlocks</h2>
    {render_unlocks(today)}
  </div>

  <div class="update-note">
    Data last updated: {timestamp} (all times UTC)
  </div>
</div>

<script>
function toggleMore() {{
  const el = document.getElementById('moreEvents');
  const btn = document.querySelector('.toggle-btn');
  el.classList.toggle('show');
  if (el.classList.contains('show')) {{
    btn.textContent = 'Hide upcoming events';
  }} else {{
    btn.textContent = 'Show upcoming events';
  }}
}}
</script>
</body>
</html>'''

    with open("index.html", "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Updated at {timestamp} | Day {day_count}")

if __name__ == "__main__":
    main()
