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
