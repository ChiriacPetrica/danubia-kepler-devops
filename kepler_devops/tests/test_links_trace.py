"""Task 2: every hand-off links up, and trace.py fails clearly on a broken one."""
import pytest

import check_links
import common
from trace import trace


def test_links_intact():
    assert check_links.main() == 0


def test_trace_ai0604_mentions_rollback(capsys):
    trace("EP-AT", "AI0604")
    out = capsys.readouterr().out
    assert "ROLLBACK RB01" in out
    assert "EP-PL" in out          # withdrawal notice goes to every recipient
    assert "EV11" in out           # Sable's event that triggered it


def test_trace_physics_run_shows_git_tag(capsys):
    trace("EP-RO", "PH0601")
    out = capsys.readouterr().out
    assert "git:phy-5.0" in out
    assert "AI0601 missing_input" in out


def test_trace_unknown_receipt_is_clean_error():
    with pytest.raises(SystemExit, match="no receipt"):
        trace("EP-AT", "NOPE01")


def test_trace_unknown_run_is_clean_error(monkeypatch):
    # Review Focus 5: a receipt whose run_id is missing from Vega's forecast_runs
    real_rows = common.rows

    def rows_with_typo(name):
        data = real_rows(name)
        if name == "receipts":
            data = data + [{"run_id": "AI9999", "endpoint_id": "EP-AT", "package_digest": "sha256:x",
                            "sent_at": "", "received_at": "", "fallback_reason": ""}]
        return data

    monkeypatch.setattr("trace.rows", rows_with_typo)
    with pytest.raises(SystemExit, match="unknown run_id AI9999"):
        trace("EP-AT", "AI9999")
