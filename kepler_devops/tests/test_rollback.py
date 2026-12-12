"""Task 6: roll back without missing a run, and tell exactly who must discard what."""
import csv

from rollback import plan_rollback, record_rollback, timing


def test_r09_rolls_back_to_r06():
    p = plan_rollback("R09", "EV11")
    assert p["to_release"] == "R06"
    assert p["withdraw_runs"] == ["AI0604"]          # AI0603 had already expired (valid until 2 Apr 18:00)
    assert p["notify_endpoints"] == ["EP-AT", "EP-PL"]
    assert p["replacements"] == {"AI0604": "PH0604"}


def test_first_release_has_no_previous_so_use_fallback_model():
    # Review Focus 3: R02 is EMU's first release
    p = plan_rollback("R02", "EV11")
    assert p["to_release"] is None
    assert p["fallback_model"] == "PHY"


def test_notice_names_old_and_new_so_forecasters_cannot_mix_them_up():
    p = plan_rollback("R09", "EV11")
    notice = p["notices"]["EP-AT"]
    assert "AI0604" in notice and "R09" in notice and "PH0604" in notice


def test_timing_measured_to_national_receipt_not_startup():
    t = timing("EV11", "AI0604")
    assert t["trigger_utc"] == "2027-04-03T08:41Z"
    assert t["fallback_receipt_utc"] == "2027-04-03T09:09Z"
    assert t["minutes_trigger_to_fallback_receipt"] == 28
    assert t["minutes_after_deadline"] == 39       # replacement landed after the 08:30 deadline


def test_record_rollback_appends_log_row(tmp_path):
    out = tmp_path / "rollback_log.csv"
    record_rollback(plan_rollback("R09", "EV11"), "APR-DUTY", out)
    row = next(csv.DictReader(open(out, newline="")))
    assert row["from_release"] == "R09" and row["to_release"] == "R06"
    assert row["trigger_event"] == "EV11"
    assert row["decided_by"] == "APR-DUTY"
    assert row["withdrawn_runs"] == "AI0604"
    assert row["minutes_trigger_to_fallback_receipt"] == "28"


def test_only_rollback_rights_holders_may_decide(tmp_path):
    import pytest
    with pytest.raises(SystemExit, match="may not decide a rollback"):
        record_rollback(plan_rollback("R09", "EV11"), "NOBODY", tmp_path / "x.csv")


# --- review fixes: every endpoint, the previous release, rollback rights ---------
import pytest  # noqa: E402

import rollback  # noqa: E402
from rollback import previous_release_restored  # noqa: E402


def test_endpoint_that_never_got_the_replacement_is_reported():
    # EP-PL received AI0604 but has no PH0604 receipt
    assert timing("EV11", "AI0604")["fallback_missing_endpoints"] == ["EP-PL"]


def test_fallback_time_is_the_last_endpoint_not_the_first(monkeypatch):
    real = rollback.rows
    extra = {"run_id": "PH0604", "endpoint_id": "EP-PL", "package_digest": "sha256:x",
             "sent_at": "2027-04-03T09:15Z", "received_at": "2027-04-03T09:20Z", "fallback_reason": ""}
    monkeypatch.setattr(rollback, "rows", lambda n: real(n) + [extra] if n == "receipts" else real(n))
    t = timing("EV11", "AI0604")
    assert t["fallback_missing_endpoints"] == []
    assert t["fallback_receipt_utc"] == "2027-04-03T09:20Z"
    assert t["minutes_trigger_to_fallback_receipt"] == 39


def test_previous_release_restoration_timed_through_delivery():
    r = previous_release_restored(plan_rollback("R09", "EV11"))
    assert r == {"run_id": "AI1201", "receipt_utc": "2027-04-03T14:11Z",
                 "minutes_trigger_to_previous_release_receipt": 330}


def test_log_row_uses_trigger_time_and_flags_missing_endpoints(tmp_path):
    out = tmp_path / "rollback_log.csv"
    record_rollback(plan_rollback("R09", "EV11"), "APR-DUTY", out)
    row = next(csv.DictReader(open(out, newline="")))
    assert row["started_utc"] == "2027-04-03T08:41Z"
    assert row["fallback_missing_endpoints"] == "EP-PL"
    assert row["minutes_trigger_to_previous_release_receipt"] == "330"


def test_physics_only_approver_cannot_roll_back_ai(tmp_path):
    with pytest.raises(SystemExit, match="may not decide a rollback"):
        record_rollback(plan_rollback("R09", "EV11"), "APR-COMP", tmp_path / "x.csv")


def test_research_head_may_roll_back_ai(tmp_path):
    row = record_rollback(plan_rollback("R09", "EV11"), "APR-RES", tmp_path / "x.csv")
    assert row["decided_by"] == "APR-RES"
