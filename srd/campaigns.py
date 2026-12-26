"""Builds the lists and texts a lifecycle email tool would send. Nothing is sent from here."""
import csv
from datetime import timedelta

from . import rules
from .health import setup_status, renewal_state

TEMPLATES = {
    "pre_event_setup": (
        "Your event {event} starts in {days} days",
        "Hi {first_name}, {event} starts in {days} days. Still open on our side: {missing}. "
        "Reply to this mail and I will go through it with you today.",
    ),
    "results_ready": (
        "Your results from {event}",
        "Hi {first_name}, the results for {event} are ready: {contributors} people took part and "
        "{clips} clips are in your library, {cleared} cleared for use. Shall we look at it together this week?",
    ),
    "renewal_open": (
        "Planning {season_label} together",
        "Hi {first_name}, {season_label} starts in {days} days. I would like to book 30 minutes to plan "
        "it with you, and to talk about what worked at {last_event}.",
    ),
}


def _first_name(customer):
    return customer["contact_name"].split()[0] if customer["contact_name"].strip() else "there"


def segment_contacts(data, as_of):
    """One row per contact per message. Customers without marketing consent are skipped,
    but operational mails about an event they booked (setup) still go out."""
    rows = []
    skipped = []
    for e in data["events"]:
        c = data["customers"][e["customer_id"]]
        st = setup_status(e, data["checklist"].get(e["event_id"], set()), as_of)
        if st and st["missing"] and st["colour"] in ("amber", "red"):
            rows.append({
                "email": c["contact_email"], "first_name": _first_name(c), "segment": "pre_event_setup",
                "template": "pre_event_setup", "event": e["name"], "days": st["days_to_start"],
                "missing": ", ".join(m.replace("_", " ") for m in st["missing"]),
            })
        if e["end"] < as_of and (as_of - e["end"]).days <= 14 and e["event_id"] in data["usage"]:
            u = data["usage"][e["event_id"]]
            if not c["marketing_ok"]:
                skipped.append((c["id"], "results_ready", "no marketing consent"))
                continue
            rows.append({
                "email": c["contact_email"], "first_name": _first_name(c), "segment": "results_ready",
                "template": "results_ready", "event": e["name"], "contributors": u["contributors"],
                "clips": u["clips"], "cleared": u["cleared_clips"],
            })
    for cid, ren in data["renewals"].items():
        c = data["customers"][cid]
        st = renewal_state(ren, as_of)
        if st["window_open"] and ren["status"] == "none":
            if not c["marketing_ok"]:
                skipped.append((cid, "renewal_open", "no marketing consent"))
                continue
            last = [e for e in data["events"] if e["customer_id"] == cid and e["end"] < as_of]
            last_name = max(last, key=lambda e: e["end"])["name"] if last else "your last event"
            rows.append({
                "email": c["contact_email"], "first_name": _first_name(c), "segment": "renewal_open",
                "template": "renewal_open", "season_label": ren["season_label"],
                "days": st["days_to_season"], "last_event": last_name,
            })
    return rows, skipped


def render(row):
    subject, body = TEMPLATES[row["template"]]
    return subject.format(**row), body.format(**row)


def write_import_file(rows, path):
    """A flat file a CRM can import: one line per message with the text already filled in."""
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["email", "first_name", "segment", "subject", "body"])
        for r in rows:
            subject, body = render(r)
            w.writerow([r["email"], r["first_name"], r["segment"], subject, body])
    return path
