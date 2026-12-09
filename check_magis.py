#!/usr/bin/env python3
"""Check Magis Real Estate (Rijswijk) for new rentals and push a phone notification via ntfy.

Uses only the Python standard library. State is kept in state.json next to this script.
Environment variables:
  NTFY_TOPIC   required: your private ntfy topic name (e.g. magis-jf-8k2q9x)
  NTFY_SERVER  optional: defaults to https://ntfy.sh

The page is a Laravel Livewire component (pages::unit-overview) rendered on the server on
first load, so the count ("N available residences") and the listing cards are in the plain
HTML. By default the page shows only available units (only_available=true).
"""
import json
import os
import re
import sys
import urllib.request

URL = "https://magisrealestate.com/for-rent?locations%5B0%5D=Rijswijk"
PAGE_URL = "https://magisrealestate.com/for-rent?locations[0]=Rijswijk"
STATE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "state.json")

COUNT_RE = re.compile(r"(\d+)\s+available\s+residences?", re.I)
# Listing cards link to /for-rent/<building>/<unit>, e.g. /for-rent/novum/2%20F523
LINK_RE = re.compile(r'href="((?:https://magisrealestate\.com)?/for-rent/[^"/?#]+/[^"?#]+)"', re.I)


def fetch(url):
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
        "Accept-Language": "en,nl;q=0.8",
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", errors="replace")


def parse(html):
    m = COUNT_RE.search(html)
    count = int(m.group(1)) if m else (0 if re.search(r"No residences found", html, re.I) else None)
    links = sorted({l if l.startswith("http") else "https://magisrealestate.com" + l for l in LINK_RE.findall(html)})
    return count, links


def notify(title, message, priority="high"):
    topic = os.environ.get("NTFY_TOPIC")
    if not topic:
        print("NTFY_TOPIC not set; would notify:", title, message)
        return
    server = os.environ.get("NTFY_SERVER", "https://ntfy.sh").rstrip("/")
    req = urllib.request.Request(
        f"{server}/{topic}",
        data=message.encode("utf-8"),
        headers={"Title": title, "Priority": priority, "Click": PAGE_URL, "Tags": "house"},
        method="POST",
    )
    urllib.request.urlopen(req, timeout=30).read()


def load_state():
    try:
        with open(STATE_FILE) as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {"count": 0, "links": [], "error": False}


def save_state(state):
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2, sort_keys=True)
        f.write("\n")


def main():
    old = load_state()
    try:
        count, links = parse(fetch(URL))
        if count is None:
            raise ValueError("could not find the listing count on the page (layout changed?)")
    except Exception as e:  # network error or layout change
        print("check failed:", e)
        if not old.get("error"):  # notify once, not every 10 minutes
            notify("Magis monitor: check failing", f"{e}\nOpen the page manually to check.", priority="default")
            old["error"] = True
            save_state(old)
        return 0

    new_links = [l for l in links if l not in old.get("links", [])]
    print(f"count={count} (was {old.get('count', 0)}), links={len(links)}, new_links={len(new_links)}")

    if count > old.get("count", 0) or new_links:
        lines = [f"Rijswijk: {count} available (was {old.get('count', 0)})."]
        lines += new_links[:5]
        notify("New Magis listing in Rijswijk!", "\n".join(lines), priority="urgent")
    elif old.get("error"):
        notify("Magis monitor: working again", f"Currently {count} available.", priority="low")

    new_state = {"count": count, "links": links, "error": False}
    if new_state != old:
        save_state(new_state)
    return 0


if __name__ == "__main__":
    sys.exit(main())
