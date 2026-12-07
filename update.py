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

EVENT_NAMES = {
    "Hero Rally", "Kingdom of Power", "Alliance Championship", "Finder's Fortune",
    "Alliance Brawl", "Merchant Empire", "Swordland Showdown", "Armament Competition",
    "Sanctuary Battle", "Call of the Sovereign", "Mystic Divination", "Wavebound Voyage",
    "Champagne Fair", "Officer Project", "Hero Ascension Fund", "Flamedragon Tyrant",
    "Flamedragon", "Swordland Summit League", "Viking Vengeance"
}

PACK_NAMES = {
    "Custom Pet Chest", "Enhance Gear", "Hall of Governors", "Master's Collection",
    "Wishful Emporium", "Hall of Heroes", "Treasure Cove", "Conqueror Pack",
    "Custom Selection", "Treasure Cove Pack"
}

def get_type(name):
    for e in EVENT_NAMES:
        if e.lower() in name.lower():
            return "event"
    for p in PACK_NAMES:
        if p.lower() in name.lower():
            return "pack"
    return "event"

def parse_hours(text):
    if not text:
        return 999
    text = text.lower()
    hours = 0
    if "d" in text:
        m = re.search(r"(\d+)\s*d", text)
        if m:
            hours += int(m.group(1)) * 24
    if "h" in text:
        m = re.search(r"(\d+)\s*h", text)
        if m:
            hours += int(m.group(1))
    if "m" in text and hours == 0:
        hours = 1
    return hours if hours > 0 else 999

def get_status(timing):
    t = timing.lower()
    if "ends in" in t:
        h = parse_hours(t)
        if h <= 24:
            return "ending-soon", "red"
        elif h <= 48:
            return "ending", "orange"
        else:
            return "running", "blue"
    elif "starts in" in t:
        h = parse_hours(t)
        if h <= 24:
            return "starting-soon", "green"
        elif h <= 72:
            return "upcoming", "teal"
        else:
            return "later", "gray"
    return "running", "blue"

def extract_timing(context):
    ends = re.search(r"Ends in ([0-9dhm ]+)", context, re.I)
    starts = re.search(r"Starts in ([0-9dhm ]+)", context, re.I)
    if ends:
        return f"Ends in {ends.group(1).strip()}"
    if starts:
        return f"Starts in {starts.group(1).strip()}"
    return "Active"

def scrape_events(driver):
    driver.get("https://kingshot.net/calendar?kingdom=983")
    time.sleep(6)

    items = []

    try:
        body = driver.find_element(By.TAG_NAME, "body").text
        lines = body.split("\n")
        known = list(EVENT_NAMES | PACK_NAMES)

        for i, line in enumerate(lines):
            line = line.strip()
            if not line:
                continue
            for name in known:
                if name.lower() in line.lower() and len(line) < 100:
                    context = " ".join(lines[max(0, i-1):i+5])
                    typ = get_type(name)
                    timing = extract_timing(context)
                    status, color = get_status(timing)
                    items.append((name, timing, typ, status, color))
                    break

        seen = set()
        unique_items = []
        for item in items:
            if item[0] not in seen:
                seen.add(item[0])
                unique_items.append(item)

        def sort_key(item):
            timing = item[1].lower()
            if "ends in" in timing:
                return (0, parse_hours(timing))
            if "starts in" in timing:
                return (1, parse_hours(timing))
            return (2, 999)

        unique_items.sort(key=sort_key)
        return unique_items[:12]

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
        events = scrape_events(driver)
        print(f"Found {len(events)} events")
    finally:
        driver.quit()

    if len(events) < 4:
        events = [
            ("Alliance Championship", "Ends in 2h", "event", "ending-soon", "red"),
            ("Hero Rally", "Ends in 2h", "event", "ending-soon", "red"),
            ("Kingdom of Power", "Ends in 1d 2h", "event", "ending", "orange"),
            ("Finder's Fortune", "Ends in 2d 2h", "event", "running", "blue"),
            ("Alliance Brawl", "Starts in 2h", "event", "starting-soon", "green"),
            ("Merchant Empire", "Starts in 2h", "event", "starting-soon", "green"),
            ("Sanctuary Battle", "Starts in 1d", "event", "upcoming", "teal"),
            ("Flamedragon Tyrant", "Phase active", "event", "running", "blue"),
        ]

    next_unlock_date = datetime(2026, 12, 7, tzinfo=timezone.utc).date()
    days_to_gen7 = (next_unlock_date - today).days

    if days_to_gen7 <= 0:
        current_gen = "7"
        next_gen_text = "Live"
        next_unlock_text = "Available"
        next_unlock_small = "Gen 7 is live"
    else:
        current_gen = "6"
        next_gen_text = "Next: Gen 7"
        next_unlock_text = f"In {days_to_gen7} days" if days_to_gen7 > 1 else "Tomorrow"
        next_unlock_small = "Gen 7 Heroes & Pets"

    def render_events(events):
        html = ""
        for e in events:
            name, timing, typ, status, color = e
            badge = '<span class="badge event">Event</span>' if typ == "event" else '<span class="badge pack">Pack</span>'
            html += f'''<div class="event {status}">
              <div class="event-left">{badge}<strong>{name}</strong></div>
              <div class="event-right">
                <div class="timing {color}">{timing}</div>
                <div class="progress"><div class="bar {color}"></div></div>
              </div>
            </div>\n'''
        return html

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
    margin-bottom: 2rem;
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
  .top-stats {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
    gap: 0.75rem;
    margin-bottom: 2rem;
  }}
  .stat {{
    background: var(--card);
    border: 1px solid var(--border);
    padding: 1rem 1.1rem;
    border-radius: 8px;
  }}
  .stat label {{
    font-size: 0.7rem;
    text-transform: uppercase;
    letter-spacing: 1.5px;
    color: var(--muted);
  }}
  .stat .big {{ font-size: 1.6rem; font-weight: 400; margin: 0.3rem 0 0.2rem; }}
  .stat .small {{ font-size: 0.8rem; color: var(--muted); }}
  .events-list {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 1.4rem 1.3rem;
    margin-bottom: 2rem;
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
  .timing.orange {{ color: #fb923c; }}
  .timing.blue {{ color: #60a5fa; }}
  .timing.green {{ color: #4ade80; }}
  .timing.teal {{ color: #2dd4bf; }}
  .timing.gray {{ color: #9ca3af; }}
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
  .bar.red {{ background: #ef4444; width: 90%; }}
  .bar.orange {{ background: #f97316; width: 65%; }}
  .bar.blue {{ background: #3b82f6; width: 50%; }}
  .bar.green {{ background: #22c55e; width: 30%; }}
  .bar.teal {{ background: #14b8a6; width: 20%; }}
  .bar.gray {{ background: #6b7280; width: 15%; }}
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
  .legend {{
    display: flex;
    gap: 1.2rem;
    flex-wrap: wrap;
    font-size: 0.75rem;
    color: var(--muted);
    margin-bottom: 1.5rem;
    justify-content: center;
  }}
  .legend span {{
    display: flex;
    align-items: center;
    gap: 0.4rem;
  }}
  .dot {{
    width: 8px;
    height: 8px;
    border-radius: 50%;
  }}
  .dot.red {{ background: #ef4444; }}
  .dot.orange {{ background: #f97316; }}
  .dot.blue {{ background: #3b82f6; }}
  .dot.green {{ background: #22c55e; }}
  .dot.teal {{ background: #14b8a6; }}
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

  <div class="top-stats">
    <div class="stat">
      <label>Generation</label>
      <div class="big">{current_gen}</div>
      <div class="small">{next_gen_text}</div>
    </div>
    <div class="stat">
      <label>Truegold</label>
      <div class="big">TG8</div>
      <div class="small">War Academy open</div>
    </div>
    <div class="stat">
      <label>Next Big Unlock</label>
      <div class="big">{next_unlock_text}</div>
      <div class="small">{next_unlock_small}</div>
    </div>
    <div class="stat">
      <label>Unlocks</label>
      <div class="big">37/44</div>
      <div class="small">Major milestones</div>
    </div>
  </div>

  <div class="legend">
    <span><div class="dot red"></div> Ending soon (<24h)</span>
    <span><div class="dot orange"></div> Ending (1\u20132d)</span>
    <span><div class="dot blue"></div> Running</span>
    <span><div class="dot green"></div> Starting soon (<24h)</span>
    <span><div class="dot teal"></div> Upcoming</span>
  </div>

  <div class="events-list">
    <h2>Events & Packs</h2>
    {render_events(events)}
  </div>

  <div class="timeline">
    <h2>Key Upcoming Unlocks</h2>
    <div class="tl-item highlight">
      <div><strong>Generation 7 Heroes & Pets</strong></div>
      <div class="date">7 Dec 2026</div>
    </div>
    <div class="tl-item">
      <div>Advanced Truegold Research</div>
      <div class="date">18 Jan 2027</div>
    </div>
    <div class="tl-item">
      <div>Generation 8 Heroes</div>
      <div class="date">1 Mar 2027</div>
    </div>
    <div class="tl-item">
      <div>Generation 9 + Governor Gear Infusion</div>
      <div class="date">24 May 2027</div>
    </div>
    <div class="tl-item">
      <div>Truegold 9 & 10</div>
      <div class="date">5 Jul 2027</div>
    </div>
  </div>

  <div class="update-note">
    Data last updated: {timestamp} (all times UTC)
  </div>
</div>
</body>
</html>'''

    with open("index.html", "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Updated at {timestamp} | Day {day_count}")

if __name__ == "__main__":
    main()
