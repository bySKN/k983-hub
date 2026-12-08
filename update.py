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
    {"name": "Gen 7 Heroes & Pets", "date": datetime(2026, 12, 7, tzinfo=timezone.utc).date()},
    {"name": "Advanced Truegold", "date": datetime(2027, 1, 18, tzinfo=timezone.utc).date()},
    {"name": "Generation 8", "date": datetime(2027, 3, 1, tzinfo=timezone.utc).date()},
    {"name": "Generation 9", "date": datetime(2027, 5, 24, tzinfo=timezone.utc).date()},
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
        hours = max(1, int(m.group(1)) // 60 or 1)
    return hours if hours > 0 else 9999

def bar_width(hours):
    if hours >= 9999:
        return 50
    max_h = 14 * 24
    pct = min(95, max(18, int((hours / max_h) * 85)))
    return pct

def classify(timing):
    t = timing.lower()
    hours = parse_hours(timing)
    if "ends in" in t:
        color = "red" if hours <= 24 else "blue"
        status = "ending" if hours <= 24 else "running"
        return status, color, bar_width(hours)
    elif "starts in" in t:
        return "coming", "green", 0
    return "running", "blue", bar_width(hours)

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
    urls = [
        "https://kingshot.net/calendar?kingdom=983",
        "https://kingshot.net/calendar?kingdom=983&week=2026-12-14",
        "https://kingshot.net/calendar?kingdom=983&week=2026-12-07"
    ]
    items = []
    known = EVENT_NAMES + PACK_NAMES
    date_hints = {}

    for url in urls:
        try:
            driver.get(url)
            time.sleep(7)
            body = driver.find_element(By.TAG_NAME, "body").text
            lines = body.split("\n")

            for i, line in enumerate(lines):
                line = line.strip()
                if not line or len(line) > 160:
                    continue
                for name in known:
                    if name.lower() in line.lower():
                        context = " ".join(lines[max(0, i-2):i+10])
                        typ = get_type(name)
                        timing = extract_timing(context)
                        status, color, width = classify(timing)
                        clean_name = name.replace(" battle", "").strip()
                        items.append((clean_name, timing, typ, status, color, width))
                        break
        except Exception as e:
            print(f"Error on {url}: {e}")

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
    return unique_items[:30]

def main():
    now = datetime.now(timezone.utc)
    timestamp = now.strftime("%d %B %Y, %H:%M UTC")
    next_update = (now + timedelta(hours=1)).strftime("%H:%M UTC")
    unix_now = int(now.timestamp())

    open_date = datetime(2025, 9, 11, tzinfo=timezone.utc)
    day_count = (now.date() - open_date.date()).days + 1
    today = now.date()

    driver = setup_driver()
    try:
        all_events = scrape_events(driver)
        print(f"Found {len(all_events)} events")
    finally:
        driver.quit()

    flame_date = datetime(2026, 12, 20, tzinfo=timezone.utc).date()
    flame_days = (flame_date - today).days
    flame_timing = f"Starts in {flame_days}d" if flame_days > 0 else "Battle day"

    all_events = [e for e in all_events if "flamedragon" not in e[0].lower()]
    all_events.append(("Flamedragon Tyrant", flame_timing, "event", "coming", "green", 0))

    if len(all_events) < 5:
        all_events = [
            ("Kingdom of Power", "Ends in 6h", "event", "ending", "red", 22),
            ("Armament Competition", "Ends in 1d 6h", "event", "running", "blue", 38),
            ("Finder's Fortune", "Ends in 1d 6h", "event", "running", "blue", 38),
            ("Hall of Heroes", "Ends in 1d 6h", "pack", "running", "blue", 38),
            ("Call of the Sovereign", "Starts in 6h", "event", "coming", "green", 0),
            ("Sanctuary Battle", "Starts in 6h", "event", "coming", "green", 0),
            ("Flamedragon Tyrant", flame_timing, "event", "coming", "green", 0),
        ]

    events_with_ts = []
    for e in all_events:
        if len(e) >= 6:
            name, timing, typ, status, color, width = e[:6]
        else:
            continue
        hours = parse_hours(timing)
        if "ends in" in timing.lower() and hours < 9999:
            end_ts = unix_now + hours * 3600
        elif "starts in" in timing.lower() and hours < 9999:
            end_ts = unix_now + hours * 3600
        else:
            end_ts = 0
        events_with_ts.append((name, timing, typ, status, color, width, end_ts))

    current = [e for e in events_with_ts if e[3] in ("running", "ending")]
    future = [e for e in events_with_ts if e[3] == "coming"]

    next_unlock, days_left = get_current_unlock(today)
    unlock_date_str = next_unlock["date"].strftime("%d %b")
    unlock_name = next_unlock["name"]
    if days_left <= 0:
        unlock_text = "Available"
    elif days_left == 1:
        unlock_text = "Tomorrow"
    else:
        unlock_text = f"In {days_left}d"

    gen7_date = datetime(2026, 12, 7, tzinfo=timezone.utc).date()
    current_gen = "7" if today >= gen7_date else "6"
    next_gen_text = "Live" if current_gen == "7" else "Next: Gen 7"

    next_kvk = datetime(2027, 1, 2, tzinfo=timezone.utc).date()
    kvk_date_str = next_kvk.strftime("%d %b")

    # Timeline points
    timeline_points = []
    if days_left > 0:
        timeline_points.append({"label": unlock_name, "sub": unlock_date_str, "days": days_left, "active": False})

    fallback_dates = {
        "Alliance Brawl": datetime(2026, 12, 7, tzinfo=timezone.utc).date(),
        "Strongest Governor": datetime(2026, 12, 14, tzinfo=timezone.utc).date(),
        "Castle Battle": datetime(2026, 12, 19, tzinfo=timezone.utc).date(),
        "Flamedragon Tyrant": datetime(2026, 12, 20, tzinfo=timezone.utc).date(),
    }
    for label, fallback in fallback_dates.items():
        used_date = fallback
        days = (used_date - today).days
        timeline_points.append({
            "label": label,
            "sub": used_date.strftime("%d %b"),
            "days": days,
            "active": False
        })

    kvk_days = (next_kvk - today).days
    if kvk_days > 0:
        timeline_points.append({"label": "KvK", "sub": kvk_date_str, "days": kvk_days, "active": False})
    transfer_start = datetime(2027, 1, 3, tzinfo=timezone.utc).date()
    transfer_days = (transfer_start - today).days
    if transfer_days > 0:
        timeline_points.append({"label": "Transfer", "sub": "Jan 3\u20139", "days": transfer_days, "active": False})

    timeline_points.sort(key=lambda x: x["days"])

    # Green dot stays on the last event that has already started
    started = [p for p in timeline_points if p["days"] <= 0]
    if started:
        current = max(started, key=lambda x: x["days"])
        current["active"] = True
    elif timeline_points:
        timeline_points[0]["active"] = True

    def render_events(events, show_bar=True):
        html = ""
        for e in events:
            # Handle different tuple lengths safely
            if len(e) >= 7:
                name, timing, typ, status, color, width, end_ts = e[:7]
            elif len(e) == 6:
                name, timing, typ, status, color, width = e
                end_ts = 0
            else:
                continue  # skip malformed
            badge = '<span class="badge event">Event</span>' if typ == "event" else '<span class="badge pack">Pack</span>'
            try:
                w = int(width) if width else 0
            except:
                w = 0
            bar_html = f'<div class="progress"><div class="bar {color}" style="width:{w}%"></div></div>' if show_bar and w > 0 else ""
            ts_attr = f' data-end="{end_ts}"' if end_ts > 0 else ""
            html += f'''<div class="event {status}">
              <div class="event-left">{badge}<strong>{name}</strong></div>
              <div class="event-right">
                <div class="timing {color}"{ts_attr}>{timing}</div>
                {bar_html}
              </div>
            </div>\n'''
        return html

    has_future = len(future) > 0

    # Timeline HTML
    tl_html = ""
    if timeline_points:
        tl_html = '<div class="timeline"><div class="tl-line">'
        for p in timeline_points:
            active_class = " active" if p.get("active") else ""
            tl_html += f'''<div class="tl-point{active_class}">
              <div class="tl-dot"></div>
              <div class="tl-label">{p["label"]}</div>
              <div class="tl-sub">{p["sub"]}</div>
            </div>'''
        tl_html += '</div></div>'

    html = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>K983</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap" rel="stylesheet">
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
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    background: var(--bg);
    color: var(--text);
    line-height: 1.45;
    padding: 1.2rem 1rem 3rem;
    font-weight: 400;
  }}
  .wrap {{ max-width: 820px; margin: 0 auto; }}
  header {{
    text-align: center;
    margin-bottom: 2rem;
  }}
  header h1 {{
    font-family: 'Space Grotesk', sans-serif;
    font-size: clamp(2.8rem, 10vw, 4.2rem);
    font-weight: 700;
    letter-spacing: -2px;
    line-height: 0.9;
    margin-bottom: 1rem;
  }}
  .tiles {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 0.65rem;
    max-width: 480px;
    margin: 0 auto 0.5rem;
  }}
  @media (min-width: 700px) {{
    .tiles {{
      grid-template-columns: repeat(4, 1fr);
      max-width: 100%;
    }}
  }}
  .tile {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 0.75rem 0.5rem;
    text-align: center;
  }}
  .tile label {{
    font-size: 0.65rem;
    text-transform: uppercase;
    letter-spacing: 1px;
    color: var(--muted);
    display: block;
    margin-bottom: 0.25rem;
  }}
  .tile .val {{
    font-size: 1.05rem;
    font-weight: 500;
  }}
  .tile .val.gold {{
    color: var(--gold);
  }}
  .tile .sub {{
    font-size: 0.75rem;
    color: var(--gold);
    font-weight: 500;
    margin-top: 0.2rem;
  }}
  .timeline {{
    margin: 1rem auto 1.5rem;
    max-width: 720px;
    padding: 0 0.5rem;
  }}
  .tl-line {{
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    position: relative;
    padding-top: 0.6rem;
    gap: 0.8rem;
  }}
  @media (max-width: 700px) {{
    .timeline {{
      overflow-x: auto;
      padding-bottom: 0.8rem;
      -webkit-overflow-scrolling: touch;
    }}
    .timeline::-webkit-scrollbar {{
      height: 4px;
    }}
    .timeline::-webkit-scrollbar-track {{
      background: #1a1a1a;
      border-radius: 2px;
    }}
    .timeline::-webkit-scrollbar-thumb {{
      background: #c9a227;
      border-radius: 2px;
    }}
    .tl-line {{
      min-width: max-content;
      justify-content: flex-start;
      gap: 1.4rem;
      padding: 0 0.5rem;
    }}
    .tl-point {{
      flex: 0 0 auto;
      min-width: 90px;
    }}
    .tl-label {{
      font-size: 0.68rem;
    }}
  }}
  .tl-line::before {{
    content: "";
    position: absolute;
    top: 0.85rem;
    left: 8%;
    right: 8%;
    height: 2px;
    background: #222;
  }}
  .tl-point {{
    text-align: center;
    flex: 1;
    position: relative;
    z-index: 1;
  }}
  .tl-dot {{
    width: 10px;
    height: 10px;
    background: var(--gold);
    border-radius: 50%;
    margin: 0 auto 0.4rem;
  }}
  .tl-point.active .tl-dot {{
    background: #4ade80;
    box-shadow: 0 0 0 3px rgba(74, 222, 128, 0.25);
  }}
  .tl-label {{
    font-size: 0.7rem;
    text-transform: uppercase;
    letter-spacing: 0.8px;
    color: var(--muted);
  }}
  .tl-sub {{
    font-size: 0.75rem;
    color: var(--gold);
    font-weight: 500;
    margin-top: 0.1rem;
  }}
  .events-list {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 1.3rem 1.2rem;
    margin-bottom: 1rem;
  }}
  .events-list h2 {{
    font-size: 0.75rem;
    text-transform: uppercase;
    letter-spacing: 1.8px;
    color: var(--muted);
    margin-bottom: 1rem;
    font-weight: 500;
    text-align: center;
  }}
  .event {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 0.7rem 0;
    border-bottom: 1px solid #1a1a1a;
    font-size: 0.95rem;
  }}
  .event:last-child {{ border-bottom: none; }}
  .event-left {{ display: flex; align-items: center; gap: 0.5rem; }}
  .event-right {{ text-align: right; min-width: 140px; }}
  .timing {{
    font-size: 0.8rem;
    margin-bottom: 3px;
    font-weight: 500;
  }}
  .timing.red {{ color: #f87171; }}
  .timing.blue {{ color: #60a5fa; }}
  .timing.green {{ color: #4ade80; }}
  .progress {{
    height: 4px;
    background: #222;
    border-radius: 2px;
    overflow: hidden;
    margin-top: 3px;
  }}
  .bar {{
    height: 100%;
    border-radius: 2px;
  }}
  .bar.red {{ background: #ef4444; }}
  .bar.blue {{ background: #3b82f6; }}
  .badge {{
    display: inline-block;
    font-size: 0.6rem;
    font-weight: 600;
    letter-spacing: 0.4px;
    padding: 0.14rem 0.4rem;
    border-radius: 3px;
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
    padding: 1.3rem 1.2rem;
    margin-bottom: 2rem;
  }}
  .more-events.show {{ display: block; }}
  .toggle-btn {{
    display: {'block' if has_future else 'none'};
    margin: 0.5rem auto 2rem;
    background: transparent;
    border: 1px solid var(--border);
    color: var(--muted);
    padding: 0.55rem 1.3rem;
    border-radius: 6px;
    cursor: pointer;
    font-size: 0.85rem;
    letter-spacing: 0.4px;
    font-family: inherit;
  }}
  .toggle-btn:hover {{ color: var(--text); border-color: #444; }}
  .update-note {{
    margin-top: 2.5rem;
    text-align: center;
    color: #555;
    font-size: 0.72rem;
    letter-spacing: 0.3px;
  }}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <h1>K983</h1>
    <div class="tiles">
      <div class="tile">
        <label>Generation</label>
        <div class="val gold">{current_gen}</div>
        <div class="sub">{next_gen_text}</div>
      </div>
      <div class="tile">
        <label>Next Unlock</label>
        <div class="val gold">{unlock_name}</div>
        <div class="sub">{unlock_text}</div>
      </div>
      <div class="tile">
        <label>KvK</label>
        <div class="val">11/14 \u00b7 8/14</div>
        <div class="sub">Next {kvk_date_str}</div>
      </div>
      <div class="tile">
        <label>Transfer</label>
        <div class="val gold">Jan 3\u20139</div>
      </div>
    </div>
  </header>

  {tl_html}

  <div class="events-list">
    <h2>Now & Ending Soon</h2>
    {render_events(current, show_bar=True)}
  </div>

  <button class="toggle-btn" onclick="toggleMore()">Show upcoming events</button>

  <div class="more-events" id="moreEvents">
    <h2 style="font-size:0.75rem; text-transform:uppercase; letter-spacing:1.8px; color:#888; margin-bottom:1rem; font-weight:500; text-align:center;">Upcoming</h2>
    {render_events(future, show_bar=False)}
  </div>

  <div class="update-note">
    Last updated {timestamp} · Next ~{next_update}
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

function updateCountdowns() {{
  const now = Math.floor(Date.now() / 1000);
  document.querySelectorAll('.timing[data-end]').forEach(el => {{
    const end = parseInt(el.getAttribute('data-end'), 10);
    if (!end) return;
    let diff = end - now;
    if (diff < 0) {{
      el.textContent = 'Ended';
      return;
    }}
    const d = Math.floor(diff / 86400);
    diff %= 86400;
    const h = Math.floor(diff / 3600);
    diff %= 3600;
    const m = Math.floor(diff / 60);
    let txt = '';
    if (d > 0) txt += d + 'd ';
    if (h > 0 || d > 0) txt += h + 'h ';
    txt += m + 'm';
    const prefix = el.textContent.toLowerCase().includes('starts') ? 'Starts in ' : 'Ends in ';
    el.textContent = prefix + txt.trim();
  }});
}}
updateCountdowns();
setInterval(updateCountdowns, 60000);
</script>
</body>
</html>'''

    with open("index.html", "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Updated at {timestamp} | Day {day_count} | Events: {len(all_events)}")

if __name__ == "__main__":
    main()
