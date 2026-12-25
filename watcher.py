"""Checks amazon.jobs once and sends Telegram alerts for new matches."""
import json
import os
import pathlib
import urllib.parse
import urllib.request

QUERY = "Grocery Warehouse Associate"
TITLE_WORDS = ["grocery", "warehouse", "associate"]
PLACES = ["new york, new york", "avenel, new jersey"]
STATE = pathlib.Path("seen.json")
TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]


def send(text):
    data = urllib.parse.urlencode({"chat_id": CHAT_ID, "text": text}).encode()
    urllib.request.urlopen(
        f"https://api.telegram.org/bot{TOKEN}/sendMessage", data=data, timeout=15)


def fetch_jobs():
    params = urllib.parse.urlencode(
        {"base_query": QUERY, "result_limit": 100, "offset": 0, "sort": "recent"})
    req = urllib.request.Request(
        f"https://www.amazon.jobs/en/search.json?{params}",
        headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r).get("jobs") or []


def is_match(job):
    title = (job.get("title") or "").lower()
    place = f"{job.get('normalized_location', '')} {job.get('location', '')}".lower()
    return all(w in title for w in TITLE_WORDS) and any(p in place for p in PLACES)


jobs = fetch_jobs()  # an error here fails the run, so you can see it
matches = {j.get("job_path", ""): j for j in jobs if is_match(j)}
seen = set(json.loads(STATE.read_text())) if STATE.exists() else set()

if os.environ.get("MANUAL") == "true":
    send(f"Watcher works: checked {len(jobs)} jobs, {len(matches)} match(es).")

for path in matches.keys() - seen:
    job = matches[path]
    send(f"JOB OPEN: {job.get('title')} - {job.get('normalized_location')}\n"
         f"https://www.amazon.jobs{path}")

STATE.write_text(json.dumps(sorted(matches)))
print(f"Checked {len(jobs)} jobs, {len(matches)} match(es)")
