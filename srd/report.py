"""python -m srd.report data 2026-12-26 : the weekly plan for the customer success person."""
import sys
from datetime import date
from pathlib import Path

from . import rules
from .campaigns import segment_contacts, write_import_file
from .feedback import themes
from .health import activation, customer_risk, renewal_state, setup_status
from .loaders import load


def results_report(event, customer, usage):
    """The note a customer gets once their event is over, in plain words."""
    act = activation(event, usage)
    lines = [
        f"Results: {event['name']} ({customer['name']})",
        f"People who took part: {usage['contributors']} of about {event['expected_attendees']} expected "
        f"({act['contributor_share']*100:.1f}%)",
        f"Clips in the library: {usage['clips']} ({usage['cleared_clips']} cleared for use)",
        f"Collections published: {usage['collections_published']}",
    ]
    if act["problems"]:
        lines.append("What to look at next time: " + ", ".join(p.replace("_", " ") for p in act["problems"]))
    else:
        lines.append("Nothing to fix. Keep the same plan next season.")
    return "\n".join(lines)


def build(folder, as_of):
    data = load(folder)
    out = []
    out.append(f"Weekly plan, {as_of.isoformat()}")
    out.append("")
    out.append("EVENTS THAT NEED SETUP")
    any_setup = False
    for e in sorted(data["events"], key=lambda e: e["start"]):
        st = setup_status(e, data["checklist"].get(e["event_id"], set()), as_of)
        if st and st["missing"]:
            any_setup = True
            out.append(f"  [{st['colour'].upper()}] {e['name']}, starts in {st['days_to_start']} days, "
                       f"missing: {', '.join(st['missing'])}")
    if not any_setup:
        out.append("  nothing open")
    out.append("")
    out.append("CUSTOMERS AT RISK")
    risks = [customer_risk(cid, data, as_of) for cid in data["customers"]]
    order = {"high": 0, "medium": 1, "low": 2}
    for r in sorted(risks, key=lambda r: order[r["level"]]):
        if r["level"] == "low":
            continue
        name = data["customers"][r["customer_id"]]["name"]
        out.append(f"  [{r['level'].upper()}] {name}")
        for reason in r["reasons"]:
            out.append(f"      - {reason}")
    if all(r["level"] == "low" for r in risks):
        out.append("  nobody")
    out.append("")
    out.append("RENEWALS")
    for cid, ren in data["renewals"].items():
        st = renewal_state(ren, as_of)
        if st["stage"] in ("renewed", "lost"):
            continue
        flag = "LATE" if st["late"] else "open" if st["window_open"] else "later"
        out.append(f"  {data['customers'][cid]['name']}: {ren['season_label']} in {st['days_to_season']} days, "
                   f"stage {st['stage']}, {flag}")
    out.append("")
    out.append("WHAT CUSTOMERS ARE SAYING")
    for tag, count, who in themes(data["feedback"], data["customers"]):
        out.append(f"  {tag}: {count} ({', '.join(who)})")
    out.append("")
    rows, skipped = segment_contacts(data, as_of)
    path = write_import_file(rows, Path(folder) / "mail_queue.csv")
    out.append(f"MAIL QUEUE: {len(rows)} messages written to {path.name}, {len(skipped)} skipped for consent. Nothing is sent.")
    return "\n".join(out)


def main(argv=None):
    argv = argv or sys.argv[1:]
    if len(argv) != 2:
        print("usage: python -m srd.report <data folder> <YYYY-MM-DD>")
        return 2
    print(build(argv[0], date.fromisoformat(argv[1])))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
