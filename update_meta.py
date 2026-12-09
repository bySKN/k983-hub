"""Separate script to update meta.html forecast view. Called by the workflow."""
from datetime import datetime, timezone

def main():
    gen8_date = datetime(2027, 3, 1, tzinfo=timezone.utc).date()
    today = datetime.now(timezone.utc).date()
    days_until = (gen8_date - today).days

    try:
        with open("meta.html", "r", encoding="utf-8") as f:
            html = f.read()
    except FileNotFoundError:
        print("meta.html not found")
        return

    if days_until < 0:
        html = html.replace(
            '#gen7 { }\n  #gen8 { display: none; }',
            '#gen7 { display: none; }\n  #gen8 { }'
        )
        html = html.replace(
            '<button id="forecastBtn" onclick="toggleView()">Gen 8 Forecast</button>',
            '<span style="color:#888;font-size:0.9rem;">Current Meta</span>'
        )
        html = html.replace(
            "subtitle.textContent = 'Generation 7 · Rally Lead with maxed Widgets · One class per formation';",
            "subtitle.textContent = 'Generation 8 · Rally Lead with maxed Widgets · One class per formation';"
        )
        print("Gen 8 is live — showing as current meta")
    elif days_until <= 5:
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
        print(f"Within 5 days ({days_until}) — forecast as default")
    else:
        html = html.replace(
            '#gen7 { display: none; }\n  #gen8 { }',
            '#gen7 { }\n  #gen8 { display: none; }'
        )
        print(f"Gen 7 remains default ({days_until} days left)")

    with open("meta.html", "w", encoding="utf-8") as f:
        f.write(html)

if __name__ == "__main__":
    main()
