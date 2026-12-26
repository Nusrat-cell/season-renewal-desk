from datetime import date

from srd import health
from srd.campaigns import render, segment_contacts
from srd.loaders import load

AS_OF = date(2026, 12, 26)


def data():
    return load("data")


def test_setup_red_when_close_and_missing():
    d = data()
    e5 = [e for e in d["events"] if e["event_id"] == "e5"][0]
    st = health.setup_status(e5, d["checklist"]["e5"], AS_OF)
    assert st["colour"] == "red"
    assert st["missing"] == ["test_upload", "sponsor_brief"]


def test_setup_amber_between_seven_and_fourteen_days():
    d = data()
    e6 = [e for e in d["events"] if e["event_id"] == "e6"][0]
    st = health.setup_status(e6, d["checklist"]["e6"], AS_OF)
    assert st["days_to_start"] == 15
    assert st["colour"] == "green"  # 15 days out is still before the deadline
    st = health.setup_status(e6, d["checklist"]["e6"], date(2026, 12, 29))
    assert st["colour"] == "amber"


def test_finished_event_has_no_setup_status():
    d = data()
    e1 = [e for e in d["events"] if e["event_id"] == "e1"][0]
    assert health.setup_status(e1, set(), AS_OF) is None


def test_activation_flags_low_participation_and_nothing_published():
    d = data()
    e4 = [e for e in d["events"] if e["event_id"] == "e4"][0]
    act = health.activation(e4, d["usage"]["e4"])
    assert "low_participation" in act["problems"]
    assert "nothing_published" in act["problems"]


def test_activation_flags_thin_uploads_and_rights_gap():
    d = data()
    e2 = [e for e in d["events"] if e["event_id"] == "e2"][0]
    assert "thin_uploads" in health.activation(e2, d["usage"]["e2"])["problems"]
    e3 = [e for e in d["events"] if e["event_id"] == "e3"][0]
    assert "rights_gap" in health.activation(e3, d["usage"]["e3"])["problems"]


def test_good_event_has_no_problems():
    d = data()
    e1 = [e for e in d["events"] if e["event_id"] == "e1"][0]
    assert health.activation(e1, d["usage"]["e1"])["problems"] == []


def test_report_overdue_only_after_a_week():
    d = data()
    e3 = [e for e in d["events"] if e["event_id"] == "e3"][0]
    assert health.report_overdue(e3, None, AS_OF) is True
    assert health.report_overdue(e3, None, date(2026, 12, 18)) is False
    assert health.report_overdue(e3, date(2026, 12, 15), AS_OF) is False


def test_renewal_late_inside_sixty_days():
    d = data()
    st = health.renewal_state(d["renewals"]["c2"], AS_OF)
    assert st["late"] is True and st["days_to_season"] == 56
    assert health.renewal_state(d["renewals"]["c1"], AS_OF)["late"] is False


def test_renewed_customer_is_never_late():
    d = data()
    assert health.renewal_state(d["renewals"]["c5"], AS_OF)["late"] is False


def test_risk_levels():
    d = data()
    assert health.customer_risk("c2", d, AS_OF)["level"] == "high"
    assert health.customer_risk("c3", d, AS_OF)["level"] == "high"
    assert health.customer_risk("c1", d, AS_OF)["level"] == "low"


def test_quiet_login_counts_only_with_renewal_open_or_unstarted():
    d = data()
    reasons = health.customer_risk("c3", d, AS_OF)["reasons"]
    assert any("no login" in r for r in reasons)


def test_unanswered_feedback_ages():
    d = data()
    out = health.unanswered_feedback(d["feedback"], "c2", AS_OF)
    assert [f["id"] for f in out] == ["1"]


def test_no_marketing_mail_without_consent():
    d = data()
    rows, skipped = segment_contacts(d, AS_OF)
    assert all(r["email"] != "karen@havnenlive.example" for r in rows if r["segment"] != "pre_event_setup")
    assert ("c3", "results_ready", "no marketing consent") in skipped


def test_setup_mail_goes_out_even_without_consent_flag():
    d = data()
    rows, _ = segment_contacts(d, AS_OF)
    assert any(r["segment"] == "pre_event_setup" and r["first_name"] == "Jonas" for r in rows)


def test_render_fills_text():
    d = data()
    rows, _ = segment_contacts(d, AS_OF)
    r = [x for x in rows if x["segment"] == "renewal_open"][0]
    subject, body = render(r)
    assert "{" not in subject and "{" not in body
