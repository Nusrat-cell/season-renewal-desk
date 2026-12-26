import csv
from datetime import date
from pathlib import Path


def _rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _d(value):
    value = (value or "").strip()
    return date.fromisoformat(value) if value else None


def load(folder):
    folder = Path(folder)
    customers = {}
    for r in _rows(folder / "customers.csv"):
        r["marketing_ok"] = r["marketing_ok"].strip().lower() == "yes"
        customers[r["id"]] = r
    events = []
    for r in _rows(folder / "events.csv"):
        r["start"] = _d(r["start"])
        r["end"] = _d(r["end"])
        r["expected_attendees"] = int(r["expected_attendees"])
        events.append(r)
    checklist = {}
    for r in _rows(folder / "checklist.csv"):
        if r["done"].strip().lower() == "yes":
            checklist.setdefault(r["event_id"], set()).add(r["step"])
    usage = {}
    for r in _rows(folder / "usage.csv"):
        for k in ("invites_sent", "contributors", "clips", "cleared_clips", "collections_published"):
            r[k] = int(r[k])
        usage[r["event_id"]] = r
    logins = {r["customer_id"]: _d(r["last_login"]) for r in _rows(folder / "logins.csv")}
    feedback = []
    for r in _rows(folder / "feedback.csv"):
        r["date"] = _d(r["date"])
        r["answered"] = r["answered"].strip().lower() == "yes"
        feedback.append(r)
    reports = {r["event_id"]: _d(r["sent_on"]) for r in _rows(folder / "reports.csv")}
    renewals = {}
    for r in _rows(folder / "renewals.csv"):
        r["next_season_start"] = _d(r["next_season_start"])
        renewals[r["customer_id"]] = r
    return {
        "customers": customers, "events": events, "checklist": checklist, "usage": usage,
        "logins": logins, "feedback": feedback, "reports": reports, "renewals": renewals,
    }
