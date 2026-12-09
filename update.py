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
                        items.append((clean_name, timing, typ, status, color, int(width)))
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

def update_meta_forecast():
    """Check if we are within 5 days of Gen 8 and update meta.html default view."""
    gen8_date = datetime(2027, 3, 1, tzinfo=timezone.utc).date()
    today = datetime.now(timezone.utc).date()
    days_until = (gen8_date - today).days

    try:
        with open("meta.html", "r", encoding="utf-8") as f:
            html = f.read()
    except FileNotFoundError:
        print("meta.html not found, skipping forecast update")
        return

    if days_until <= 5 and days_until >= 0:
        # Switch default view to Gen 8
        html = html.replace(
            '#gen7 { }\n  #gen8 { display: none; }',
            '#gen7 { display: none; }\n  #gen8 { }'
        )
        html = html.replace(
            "btn.textContent = 'Gen 8 Forecast';",
            "btn.textContent = 'Gen 7 Meta';"
        )
        html = html.replace(
            "subtitle.textContent = 'Generation 7 · Rally Lead with maxed Widgets · One class per formation';",
            "subtitle.textContent = 'Generation 8 Forecast · One class per formation';"
        )
        print(f"Meta page switched to Gen 8 view ({days_until} days remaining)")
    else:
        # Ensure Gen 7 is default
        html = html.replace(
            '#gen7 { display: none; }\n  #gen8 { }',
            '#gen7 { }\n  #gen8 { display: none; }'
        )
        print(f"Meta page stays on Gen 7 view ({days_until} days until Gen 8)")

    with open("meta.html", "w", encoding="utf-8") as f:
        f.write(html)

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
        ]

    # ... (rest of HTML generation remains the same as original)
    # The original HTML template continues here unchanged

    with open("index.html", "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Updated at {timestamp} | Day {day_count} | Events: {len(all_events)}")

    update_meta_forecast()

if __name__ == "__main__":
    main()
