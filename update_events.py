"""K983 updater with live countdowns, correct sorting and bars."""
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
    "Strongest Governor", "Castle Battle", "Alliance Mobilization", "Imperial Consortium", "Governor Duel"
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
                        context = " ".join(lines[max(0, i-1):i+8])
                        ends = re.search(r"Ends in ([0-9dhm\s]+)", context, re.I)
                        starts = re.search(r"Starts in ([0-9dhm\s]+)", context, re.I)
                        if ends:
                            timing = f"Ends in {ends.group(1).strip()}"
                        elif starts:
                            timing = f"Starts in {starts.group(1).strip()}"
                        else:
                            continue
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
    m_m = re.search(r"(\d+)\s*m", timing, re.I)
    days = int(m_d.group(1)) if m_d else 0
    hours = int(m_h.group(1)) if m_h else 0
    mins = int(m_m.group(1)) if m_m else 0
    return days * 24 + hours + mins / 60

def get_bar_info(timing):
    hours = parse_hours(timing)
    if "Starts" in timing:
        return "blue", 0
    if hours <= 2:
        return "red", max(6, 10 + hours * 3)
    elif hours <= 6:
        return "red", max(15, 12 + hours * 4)
    elif hours <= 24:
        return "red", max(25, 20 + hours * 1.5)
    elif hours <= 48:
        return "blue", max(40, 35 + hours * 0.4)
    else:
        return "green", max(55, 50 + min(25, hours // 10))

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
            ("Strongest Governor", "Starts in 5d", "event"),
        ]

    events.sort(key=sort_key)

    from datetime import date as date_type, timedelta
    today = now.date()
    all_timeline = [
        ("Alliance Brawl", "07 Dec", date_type(2026, 12, 7)),
        ("Strongest Gov", "14 Dec", date_type(2026, 12, 14)),
        ("Castle Battle", "19 Dec", date_type(2026, 12, 19)),
        ("Flamedragon", "20 Dec", date_type(2026, 12, 20)),
        ("KvK", "02 Jan", date_type(2027, 1, 2)),
        ("Transfer", "Jan 3–9", date_type(2027, 1, 3)),
        ("Adv. Truegold", "18 Jan", date_type(2027, 1, 18)),
    ]
    # Keep only events that haven't ended (date + 1 day buffer) or are upcoming
    timeline_dates = [(n, l, d) for n, l, d in all_timeline if d >= today - timedelta(days=1)]
    if not timeline_dates:
        timeline_dates = all_timeline[-3:]  # fallback
    # Find active (most recent started)
    active_idx = 0
    for i, (_, _, d) in enumerate(timeline_dates):
        if d <= today:
            active_idx = i
    tl_html = ""
    for i, (name, label, d) in enumerate(timeline_dates):
        cls = "tl-point active" if i == active_idx else "tl-point"
        tl_html += f'<div class="{cls}"><div class="dot"></div><div class="tl-label">{name}</div><div class="tl-sub">{label}</div></div>'

    now_rows = ""
    upcoming_rows = ""
    for name, timing, typ in events:
        badge = "PACK" if typ == "pack" else "EVENT"
        badge_color = "#c9a227" if typ == "pack" else "#4ade80"
        bar_cls, bar_w = get_bar_info(timing)
        hours = parse_hours(timing)
        end_ts = int(now.timestamp() + hours * 3600) if "Ends" in timing else 0

        if "Ends" in timing:
            row = f'''<div class="event" data-end="{end_ts}" data-bar="{bar_cls}">
  <span class="badge" style="color:{badge_color}">{badge}</span>
  <span class="name">{name}</span>
  <span class="time countdown" style="color:#ef4444">{timing}</span>
</div>
<div class="progress"><div class="bar {bar_cls}" style="width:{int(bar_w)}%"></div></div>'''
            now_rows += row + "\n"
        else:
            row = f'''<div class="event">
  <span class="badge" style="color:{badge_color}">{badge}</span>
  <span class="name">{name}</span>
  <span class="time" style="color:#60a5fa">{timing}</span>
</div>'''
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
<script>
function updateCountdowns() {{
  const now = Math.floor(Date.now() / 1000);
  document.querySelectorAll('.event[data-end]').forEach(el => {{
    const end = parseInt(el.dataset.end);
    const remaining = end - now;
    const timeEl = el.querySelector('.countdown');
    const bar = el.nextElementSibling?.querySelector('.bar');
    if (remaining <= 0) {{
      timeEl.textContent = 'Ended';
      timeEl.style.color = '#666';
      if (bar) bar.style.width = '0%';
      return;
    }}
    const h = Math.floor(remaining / 3600);
    const m = Math.floor((remaining % 3600) / 60);
    const d = Math.floor(h / 24);
    let txt = 'Ends in ';
    if (d > 0) txt += d + 'd ';
    if (h % 24 > 0 || d === 0) txt += (h % 24) + 'h ';
    if (m > 0 && d === 0) txt += m + 'm';
    timeEl.textContent = txt.trim();
    const hoursLeft = remaining / 3600;
    let color = '#4ade80';
    let width = 60;
    if (hoursLeft <= 2) {{ color = '#ef4444'; width = Math.max(6, 10 + hoursLeft * 3); }}
    else if (hoursLeft <= 6) {{ color = '#ef4444'; width = Math.max(15, 12 + hoursLeft * 4); }}
    else if (hoursLeft <= 24) {{ color = '#ef4444'; width = Math.max(25, 20 + hoursLeft * 1.5); }}
    else if (hoursLeft <= 48) {{ color = '#60a5fa'; width = Math.max(40, 35 + hoursLeft * 0.4); }}
    timeEl.style.color = color;
    if (bar) {{
      bar.style.width = Math.round(width) + '%';
      bar.className = 'bar ' + (hoursLeft <= 24 ? 'red' : hoursLeft <= 48 ? 'blue' : 'green');
    }}
  }});
}}
updateCountdowns();
setInterval(updateCountdowns, 60000);
</script>
</body>
</html>'''

    with open("index.html", "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Updated {len(events)} events (sorted, with countdown) at {timestamp}")

if __name__ == "__main__":
    main()
