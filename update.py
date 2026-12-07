from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from datetime import datetime, timezone, timedelta
import time
import re

def get_week_range(start_date):
    end_date = start_date + timedelta(days=6)
    return f"{start_date.strftime('%d %b')} \u2013 {end_date.strftime('%d %b')}"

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

def extract_timing(context):
    ends = re.search(r"Ends in ([0-9dhm ]+)", context, re.I)
    starts = re.search(r"Starts in ([0-9dhm ]+)", context, re.I)
    end_date = re.search(r"Ends ([A-Za-z]+, [A-Za-z]+ \d+)", context)
    if ends:
        return f"Ends in {ends.group(1).strip()}"
    if starts:
        return f"Starts in {starts.group(1).strip()}"
    if end_date:
        return end_date.group(1)
    return "Active"

def get_status_class(status):
    if "Ends in" in status and any(x in status for x in ["m", "h"]) and "d" not in status:
        return "ending"
    if "Starts in" in status:
        return "upcoming"
    return "running"

def scrape_events(driver):
    driver.get("https://kingshot.net/calendar?kingdom=983")
    time.sleep(6)

    running = []
    upcoming = []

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
                    status_class = get_status_class(timing)
                    item = (name, timing, typ, status_class)
                    if "Ends in" in context or "Endet" in context:
                        if item not in running:
                            running.append(item)
                    elif "Starts in" in context:
                        if item not in upcoming:
                            upcoming.append(item)
                    break

        def unique(lst):
            seen = set()
            out = []
            for item in lst:
                key = item[0]
                if key not in seen:
                    seen.add(key)
                    out.append(item)
            return out

        running = unique(running)[:10]
        upcoming = unique(upcoming)[:10]

    except Exception as e:
        print("Scraping error:", e)

    return running, upcoming

def main():
    now = datetime.now(timezone.utc)
    timestamp = now.strftime("%d %B %Y, %H:%M UTC")

    open_date = datetime(2025, 9, 11, tzinfo=timezone.utc)
    day_count = (now.date() - open_date.date()).days + 1

    today = now.date()
    monday = today - timedelta(days=today.weekday())

    week1 = get_week_range(monday)
    week2 = get_week_range(monday + timedelta(days=7))
    week3 = get_week_range(monday + timedelta(days=14))
    week4 = get_week_range(monday + timedelta(days=21))

    driver = setup_driver()
    try:
        running, upcoming = scrape_events(driver)
        print(f"Running: {len(running)} | Upcoming: {len(upcoming)}")
    finally:
        driver.quit()

    if len(running) < 3:
        running = [
            ("Hero Rally \u00b7 Gen 6", "Ends in 2h", "event", "ending"),
            ("Kingdom of Power", "Ends in 1d 2h", "event", "running"),
            ("Alliance Championship", "Ends in 2h", "event", "ending"),
            ("Finder's Fortune", "Ends in 2d 2h", "event", "running"),
            ("Flamedragon Tyrant", "Phase active", "event", "running"),
            ("Custom Pet Chest", "Ends in 2h", "pack", "ending"),
        ]
    if len(upcoming) < 3:
        upcoming = [
            ("Alliance Brawl", "Starts in 2h", "event", "upcoming"),
            ("Merchant Empire", "Starts in 2h", "event", "upcoming"),
            ("Swordland Showdown", "Starts in 2h", "event", "upcoming"),
            ("Sanctuary Battle", "Starts in 1d 2h", "event", "upcoming"),
            ("Mystic Divination", "Starts in 4d", "event", "upcoming"),
            ("Conqueror Pack", "Starts soon", "pack", "upcoming"),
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
        if days_to_gen7 == 1:
            next_unlock_text = "Tomorrow"
            next_unlock_small = "Gen 7 Heroes & Pets"
        else:
            next_unlock_text = f"In {days_to_gen7} days"
            next_unlock_small = "Gen 7 Heroes & Pets"

    def render_events(events):
        html = ""
        for e in events:
            name = e[0]
            timing = e[1] if len(e) > 1 else ""
            typ = e[2] if len(e) > 2 else "event"
            status_class = e[3] if len(e) > 3 else "running"
            badge = '<span class="badge event">Event</span>' if typ == "event" else '<span class="badge pack">Pack</span>'
            html += f'''<div class="event {status_class}">
              <div class="event-left">{badge}<strong>{name}</strong></div>
              <div class="event-right">
                <div class="timing">{timing}</div>
                <div class="progress"><div class="bar {status_class}"></div></div>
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
    --running: #3b82f6;
    --ending: #ef4444;
    --upcoming: #22c55e;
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
  .wrap {{ max-width: 1100px; margin: 0 auto; }}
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
  .weeks {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 1.5rem;
    margin-bottom: 1rem;
  }}
  @media (max-width: 800px) {{
    .weeks {{ grid-template-columns: 1fr; }}
  }}
  .week {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 1.4rem 1.3rem;
  }}
  .week h2 {{
    font-size: 0.8rem;
    text-transform: uppercase;
    letter-spacing: 2px;
    color: var(--muted);
    margin-bottom: 1rem;
  }}
  .week h2 span {{ color: var(--gold); }}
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
  .event-right {{ text-align: right; min-width: 140px; }}
  .timing {{
    font-size: 0.82rem;
    color: var(--muted);
    margin-bottom: 4px;
  }}
  .progress {{
    height: 3px;
    background: #222;
    border-radius: 2px;
    overflow: hidden;
  }}
  .bar {{
    height: 100%;
    width: 60%;
    border-radius: 2px;
  }}
  .bar.running {{ background: var(--running); width: 70%; }}
  .bar.ending {{ background: var(--ending); width: 85%; }}
  .bar.upcoming {{ background: var(--upcoming); width: 25%; }}
  .event.ending .timing {{ color: #f87171; }}
  .event.upcoming .timing {{ color: #4ade80; }}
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
  .more-weeks {{
    display: none;
    grid-template-columns: 1fr 1fr;
    gap: 1.5rem;
    margin-bottom: 2rem;
  }}
  .more-weeks.show {{ display: grid; }}
  @media (max-width: 800px) {{
    .more-weeks {{ grid-template-columns: 1fr; }}
  }}
  .toggle-btn {{
    display: block;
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

  <div class="weeks">
    <div class="week">
      <h2>Current Week <span>\u00b7 {week1}</span></h2>
      {render_events(running)}
    </div>
    <div class="week">
      <h2>Upcoming Week <span>\u00b7 {week2}</span></h2>
      {render_events(upcoming)}
    </div>
  </div>

  <button class="toggle-btn" onclick="toggleMore()">Show further weeks</button>

  <div class="more-weeks" id="moreWeeks">
    <div class="week">
      <h2>In 2 Weeks <span>\u00b7 {week3}</span></h2>
      <div class="event upcoming">
        <div class="event-left"><span class="badge event">Event</span><strong>Wavebound Voyage</strong></div>
        <div class="event-right"><div class="timing">Estimated</div><div class="progress"><div class="bar upcoming"></div></div></div>
      </div>
    </div>
    <div class="week">
      <h2>In 3 Weeks <span>\u00b7 {week4}</span></h2>
      <div class="event upcoming">
        <div class="event-left"><span class="badge event">Event</span><strong>More events</strong></div>
        <div class="event-right"><div class="timing">Check in-game</div><div class="progress"><div class="bar upcoming"></div></div></div>
      </div>
    </div>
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

<script>
function toggleMore() {{
  const el = document.getElementById('moreWeeks');
  const btn = document.querySelector('.toggle-btn');
  el.classList.toggle('show');
  if (el.classList.contains('show')) {{
    btn.textContent = 'Hide further weeks';
  }} else {{
    btn.textContent = 'Show further weeks';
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
