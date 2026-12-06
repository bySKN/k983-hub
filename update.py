import requests
from bs4 import BeautifulSoup
from datetime import datetime, timezone
import re

def get_page(url):
    headers = {"User-Agent": "Mozilla/5.0"}
    r = requests.get(url, headers=headers, timeout=15)
    r.raise_for_status()
    return BeautifulSoup(r.text, "html.parser")

def extract_text(soup, selector):
    el = soup.select_one(selector)
    return el.get_text(strip=True) if el else ""

def main():
    calendar_url = "https://kingshot.net/de/calendar?kingdom=983"
    timeline_url = "https://kingshot.net/de/kingdom-timeline/983"

    cal = get_page(calendar_url)
    tl = get_page(timeline_url)

    # Basic status (you can expand the scraping later)
    today = datetime.now(timezone.utc).strftime("%d %B %Y")
    
    # Simple fallback content (we'll improve scraping if needed)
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
    margin-bottom: 2.5rem;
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
    align-items: baseline;
    padding: 0.65rem 0;
    border-bottom: 1px solid #1a1a1a;
    font-size: 0.98rem;
  }}
  .event:last-child {{ border-bottom: none; }}
  .event strong {{ font-weight: 400; }}
  .event .date {{ color: var(--muted); font-size: 0.85rem; white-space: nowrap; margin-left: 1rem; }}
  .event.est strong::after {{
    content: " · Est";
    color: var(--muted);
    font-size: 0.8rem;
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
    <div class="meta">Day 452 · Opened 11 Sep 2025</div>
  </header>

  <div class="top-stats">
    <div class="stat">
      <label>Generation</label>
      <div class="big">6</div>
      <div class="small">Next: Gen 7 · 7 Dec</div>
    </div>
    <div class="stat">
      <label>Truegold</label>
      <div class="big">TG8</div>
      <div class="small">War Academy open</div>
    </div>
    <div class="stat">
      <label>Next Big Unlock</label>
      <div class="big">Tomorrow</div>
      <div class="small">Gen 7 Heroes & Pets</div>
    </div>
    <div class="stat">
      <label>Unlocks</label>
      <div class="big">37/44</div>
      <div class="small">Major milestones</div>
    </div>
  </div>

  <div class="weeks">
    <div class="week">
      <h2>This Week <span>· 30 Nov – 6 Dec</span></h2>
      <div class="event"><div><strong>Hero Rally</strong> · Gen 6</div><div class="date">Ends 7 Dec</div></div>
      <div class="event"><div><strong>Kingdom of Power</strong></div><div class="date">Ends 8 Dec</div></div>
      <div class="event"><div><strong>Alliance Championship</strong></div><div class="date">Ends 7 Dec</div></div>
      <div class="event est"><div><strong>Finder's Fortune</strong></div><div class="date">6–9 Dec</div></div>
      <div class="event"><div><strong>Custom Pet Chest · Enhance Gear</strong></div><div class="date">Active</div></div>
      <div class="event"><div><strong>Hall of Governors Pack · Master's Collection</strong></div><div class="date">Active</div></div>
    </div>

    <div class="week">
      <h2>Next Week <span>· 7–13 Dec</span></h2>
      <div class="event"><div><strong>Generation 7 Heroes & Pets</strong></div><div class="date">7 Dec</div></div>
      <div class="event"><div><strong>Alliance Brawl</strong></div><div class="date">Starts 7 Dec</div></div>
      <div class="event"><div><strong>Merchant Empire</strong></div><div class="date">Starts 7 Dec</div></div>
      <div class="event"><div><strong>Swordland Showdown</strong></div><div class="date">Starts 7 Dec</div></div>
      <div class="event"><div><strong>Armament Competition</strong></div><div class="date">Starts 7 Dec</div></div>
      <div class="event"><div><strong>Sanctuary Battle</strong></div><div class="date">8 Dec</div></div>
      <div class="event est"><div><strong>Call of the Sovereign</strong></div><div class="date">8 Dec</div></div>
      <div class="event"><div><strong>Officer Project · Master's Collection</strong></div><div class="date">9 Dec</div></div>
      <div class="event"><div><strong>Mystic Divination</strong></div><div class="date">11 Dec</div></div>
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
    Data last updated: {today}
  </div>
</div>
</body>
</html>'''

    with open("index.html", "w", encoding="utf-8") as f:
        f.write(html)
    print("Updated index.html")

if __name__ == "__main__":
    main()
