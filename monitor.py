"""Monitor Trackr's UK summer internships. Python 3.11+, no dependencies."""
import argparse
from datetime import date, datetime, timezone
from email.message import EmailMessage
import json
import logging
import os
from pathlib import Path
import smtplib
import ssl
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def fetch(industry, season):
    query = urlencode(dict(region="UK", industry=industry, season=season,
                           type="summer-internships"))
    request = Request("https://api.the-trackr.com/programmes?" + query,
                      headers={"User-Agent": "TrackrInternshipMonitor/1.0"})
    with urlopen(request, timeout=60) as response:
        payload = json.load(response)
    rows = payload.get("programmes")
    if not isinstance(rows, list) or not rows:
        raise ValueError(f"{industry}: missing or empty listings; keeping previous state")
    for row in rows:
        for field in ("id", "name", "company", "openingDate", "closingDate"):
            if field not in row:
                raise ValueError(f"{industry}: listing format changed: missing {field}")
        if (row.get("region"), row.get("industry"), str(row.get("season")),
                row.get("type")) != ("UK", industry, season, "summer-internships"):
            raise ValueError("Feed returned unexpected scope")
    return rows


def listing_date(value):
    return date.fromisoformat(value[:10]) if value else None


def is_open(row, today):
    opened = listing_date(row["openingDate"])
    closed = listing_date(row["closingDate"])
    return bool(opened and opened <= today and (closed is None or closed >= today))


def plan(rows, previous, today):
    """Keep previously alerted IDs even if temporarily removed from the feed."""
    seen = set(previous or [])
    opened = [row for row in rows if is_open(row, today)]
    fresh = [row for row in opened if str(row["id"]) not in seen]
    seen.update(str(row["id"]) for row in opened)
    return fresh if previous is not None else [], sorted(seen)


def send(subject, body):
    sender = os.environ["GMAIL_ADDRESS"]
    recipient = os.environ.get("ALERT_EMAIL") or sender
    message = EmailMessage()
    message["From"] = sender
    message["To"] = recipient
    message["Subject"] = subject
    message.set_content(body)
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=60,
                          context=ssl.create_default_context()) as smtp:
        smtp.login(sender, os.environ["GMAIL_APP_PASSWORD"].replace(" ", ""))
        if smtp.send_message(message):
            raise RuntimeError("Email recipient rejected")


def run(state_path, season, dry_run=False):
    old = json.loads(state_path.read_text(encoding="utf-8")) if state_path.exists() else {}
    if old and (old.get("version") != 1 or not isinstance(old.get("seen"), dict)):
        raise ValueError("Unrecognised state file; refusing to reset history")
    seen = dict(old.get("seen", {}))
    today = datetime.now(timezone.utc).date()
    alerts = []
    # Fetch both feeds before sending anything or changing state.
    for industry in ("Finance", "Tech"):
        rows = fetch(industry, season)
        key = f"UK/{industry}/{season}/summer-internships"
        fresh, seen[key] = plan(rows, seen.get(key), today)
        logging.info("%s: %d listings, %d open, %d new%s", industry, len(rows),
                     sum(is_open(row, today) for row in rows), len(fresh),
                     " (baseline)" if key not in old.get("seen", {}) else "")
        alerts.extend((industry, row) for row in fresh)
    if dry_run:
        logging.info("Preview finished; no email sent and no history changed")
        return
    if alerts:
        parts = ["New UK summer internships have opened on Trackr:\n"]
        for industry, row in alerts:
            parts.append(
                f"{row['company']['name']} — {row['name']} ({industry})\n"
                f"Opens: {listing_date(row['openingDate'])}\n"
                f"Deadline: {listing_date(row['closingDate']) or 'Not listed'}\n"
                f"Apply: {row.get('url') or 'See Trackr listing'}\n"
                f"Trackr: https://app.the-trackr.com/uk-{industry.lower()}/summer-internships?p={row['id']}\n")
        send(f"Trackr: {len(alerts)} new UK summer internship opening(s)", "\n".join(parts))
    # Do not acknowledge alerts until SMTP accepts the message.
    state_path.parent.mkdir(parents=True, exist_ok=True)
    temp = state_path.with_suffix(".tmp")
    temp.write_text(json.dumps({"version": 1, "seen": seen,
                               "last_success_utc": datetime.now(timezone.utc).isoformat()},
                              indent=2) + "\n", encoding="utf-8")
    temp.replace(state_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--test-email", action="store_true")
    parser.add_argument("--state", type=Path, default=Path("state.json"))
    parser.add_argument("--season", default=os.environ.get("TRACKR_SEASON", "2027"))
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    try:
        if args.test_email:
            send("Trackr monitor: test email", "Your Gmail alert delivery is working.")
        else:
            run(args.state, args.season, args.dry_run)
    except Exception as exc:
        logging.error("Check failed (%s): %s", type(exc).__name__, exc)
        raise SystemExit(1)
