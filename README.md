# magis-watch

Checks Magis Real Estate's [Rijswijk rentals](https://magisrealestate.com/for-rent?locations[0]=Rijswijk) every 10 minutes using GitHub Actions and sends a phone push via [ntfy](https://ntfy.sh).

- `check_magis.py`: uses only the Python standard library. It reads "N available residences" and the listing links (`/for-rent/<building>/<unit>`) from the server-rendered page.
- Sends an **urgent** push when the count goes up or a new listing link appears. If checks start failing it sends one push, and one more when they recover.
- `state.json` holds the last seen state. The workflow commits it only when it changes.
- The ntfy topic is stored in the repo secret `NTFY_TOPIC`.

If the repo has had no commits for 60 days, GitHub may disable the scheduled workflow. To turn it back on, open **Actions → Magis Rijswijk monitor → Enable workflow**.
