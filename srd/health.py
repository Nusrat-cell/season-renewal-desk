"""Per customer checks. Each function answers one question and returns plain data."""
from datetime import timedelta

from . import rules


def setup_status(event, done_steps, as_of):
    """Is an upcoming event set up in time? Returns None when it is not upcoming."""
    days_to_start = (event["start"] - as_of).days
    if days_to_start < 0 or days_to_start > rules.SETUP_LOOKAHEAD_DAYS:
        return None
    missing = [s for s in rules.SETUP_STEPS if s not in done_steps]
    if not missing:
        colour = "green"
    elif days_to_start <= rules.SETUP_RED_DAYS:
        colour = "red"
    elif days_to_start <= rules.SETUP_DEADLINE_DAYS:
        colour = "amber"
    else:
        colour = "green"  # still time, nothing to chase yet
    return {"event_id": event["event_id"], "days_to_start": days_to_start, "missing": missing, "colour": colour}


def activation(event, usage):
    """How well did the crowd take part? Only for events that have finished."""
    if usage is None:
        return None
    contributors = usage["contributors"]
    share = contributors / event["expected_attendees"] if event["expected_attendees"] else 0.0
    clips_per = usage["clips"] / contributors if contributors else 0.0
    cleared = usage["cleared_clips"] / usage["clips"] if usage["clips"] else 1.0
    problems = []
    if share < rules.MIN_CONTRIBUTOR_SHARE:
        problems.append("low_participation")
    if contributors and clips_per < rules.MIN_CLIPS_PER_CONTRIBUTOR:
        problems.append("thin_uploads")
    if cleared < rules.MIN_CLEARED_SHARE:
        problems.append("rights_gap")
    if usage["collections_published"] == 0:
        problems.append("nothing_published")
    return {
        "event_id": event["event_id"], "contributor_share": round(share, 4),
        "clips_per_contributor": round(clips_per, 2), "cleared_share": round(cleared, 4),
        "problems": problems,
    }


def report_overdue(event, sent_on, as_of):
    """The results report is due a week after the event ends."""
    if event["end"] >= as_of:
        return False
    due = event["end"] + timedelta(days=rules.RESULTS_REPORT_DAYS)
    if sent_on is not None:
        return False
    return as_of > due


def renewal_state(renewal, as_of):
    """Where is the renewal conversation, and is it late?"""
    if renewal is None:
        return {"stage": "unknown", "late": False, "window_open": False, "days_to_season": None}
    status = renewal["status"]
    season = renewal["next_season_start"]
    days = (season - as_of).days if season else None
    window_open = days is not None and 0 <= days <= rules.RENEWAL_WINDOW_DAYS
    late = status == "none" and days is not None and 0 <= days <= rules.RENEWAL_LATE_DAYS
    return {"stage": status, "late": late, "window_open": window_open, "days_to_season": days}


def going_quiet(last_login, as_of):
    if last_login is None:
        return True
    return (as_of - last_login).days > rules.QUIET_LOGIN_DAYS


def unanswered_feedback(feedback, customer_id, as_of):
    out = []
    for f in feedback:
        if f["customer_id"] != customer_id or f["answered"]:
            continue
        age = (as_of - f["date"]).days
        if age > rules.FEEDBACK_ANSWER_DAYS:
            out.append({"id": f["id"], "age_days": age, "tag": f["tag"]})
    return out


def customer_risk(customer_id, data, as_of):
    """Collect every reason a customer might not come back. A reason is a plain sentence."""
    reasons = []
    events = [e for e in data["events"] if e["customer_id"] == customer_id]
    for e in events:
        if e["end"] < as_of:
            act = activation(e, data["usage"].get(e["event_id"]))
            if act:
                for p in act["problems"]:
                    reasons.append(f"{e['name']}: {p.replace('_', ' ')}")
            if report_overdue(e, data["reports"].get(e["event_id"]), as_of):
                reasons.append(f"{e['name']}: results report not sent")
    ren = renewal_state(data["renewals"].get(customer_id), as_of)
    if ren["late"]:
        reasons.append(f"renewal not started, season in {ren['days_to_season']} days")
    quiet = going_quiet(data["logins"].get(customer_id), as_of)
    if quiet and (ren["window_open"] or ren["stage"] == "none"):
        reasons.append(f"no login for more than {rules.QUIET_LOGIN_DAYS} days")
    for f in unanswered_feedback(data["feedback"], customer_id, as_of):
        reasons.append(f"feedback #{f['id']} ({f['tag']}) unanswered for {f['age_days']} days")
    if ren["stage"] in ("renewed", "lost"):
        reasons = [r for r in reasons if not r.startswith("renewal")]
    level = "high" if len(reasons) >= 3 else "medium" if reasons else "low"
    return {"customer_id": customer_id, "level": level, "reasons": reasons}
