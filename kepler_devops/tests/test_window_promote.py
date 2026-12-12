"""Task 5: when a release may be promoted, and how a promotion is recorded."""
import csv

import pytest

import gate
from promote import record_promotion
from window import in_release_window

GOOD_IMG = "sha256:2169c44196e5ef63640b88357b70235ecd19d22546f31c28ac92d3fa74032a77"


# --- release window (Review Focus 4) ---------------------------------------
def test_inside_cutoff_to_delivery_is_refused():
    assert in_release_window("2027-04-02T08:00Z") is False   # 07:50-08:30 run in progress


def test_morning_window_allows_promotion():
    assert in_release_window("2027-04-02T09:00Z") is True


@pytest.mark.parametrize("t", ["2027-04-02T08:45Z", "2027-04-02T10:30Z"])
def test_window_edges_are_inclusive(t):
    assert in_release_window(t) is True


def test_just_after_window_is_refused():
    assert in_release_window("2027-04-02T10:31Z") is False


def test_evening_and_night_windows_are_rollback_only():
    assert in_release_window("2027-04-02T21:00Z") is False
    assert in_release_window("2027-04-02T03:00Z") is False


# --- gate exit code for CI -----------------------------------------------------
def test_gate_cli_blocks_r07():
    assert gate.main(["--release", "R07"]) == 1


def test_gate_cli_passes_r06():
    assert gate.main(["--release", "R06"]) == 0


# --- promotion record --------------------------------------------------------
def test_promotion_recorded_by_digest(tmp_path):
    out = tmp_path / "promotions.csv"
    record_promotion("R06", GOOD_IMG, "alice", "bob", "2027-03-08T09:00Z", out)
    row = next(csv.DictReader(open(out, newline="")))
    assert row["release_id"] == "R06"
    assert row["image_digest"] == GOOD_IMG
    assert row["weights_digest"].startswith("sha256:5f36c10a")
    assert row["previous_release"] == "R03"


def test_promotion_outside_window_refused(tmp_path):
    with pytest.raises(SystemExit, match="outside a release window"):
        record_promotion("R06", GOOD_IMG, "alice", "bob", "2027-03-08T08:00Z", tmp_path / "p.csv")


def test_tag_instead_of_digest_refused(tmp_path):
    with pytest.raises(SystemExit, match="digest"):
        record_promotion("R06", "danubia/emu:latest", "alice", "bob", "2027-03-08T09:00Z", tmp_path / "p.csv")


def test_held_release_cannot_be_recorded(tmp_path):
    with pytest.raises(SystemExit, match="gate decision is hold"):
        record_promotion("R07", GOOD_IMG, "alice", "bob", "2027-03-08T09:00Z", tmp_path / "p.csv")


# --- who approved: the Directorate approver AND the GitHub reviewer -------------
def test_promotion_names_submitter_reviewer_and_directorate_approver(tmp_path):
    out = tmp_path / "promotions.csv"
    record_promotion("R06", GOOD_IMG, "alice", "bob", "2027-03-08T09:00Z", out)
    row = next(csv.DictReader(open(out, newline="")))
    assert (row["approver_id"], row["submitted_by"], row["reviewed_by"], row["self_review"]) == \
        ("APR-RES", "alice", "bob", "false")


def test_self_review_refused(tmp_path):
    # Sable's signing policy: submitter != promoter
    with pytest.raises(SystemExit, match="self-review"):
        record_promotion("R06", GOOD_IMG, "alice", "alice", "2027-03-08T09:00Z", tmp_path / "p.csv")


def test_self_review_only_when_declared_and_then_recorded(tmp_path):
    out = tmp_path / "p.csv"
    record_promotion("R06", GOOD_IMG, "alice", "alice", "2027-03-08T09:00Z", out, allow_self_review=True)
    assert next(csv.DictReader(open(out, newline="")))["self_review"] == "true"


def test_promotion_without_reviewer_refused(tmp_path):
    with pytest.raises(SystemExit, match="no reviewer"):
        record_promotion("R06", GOOD_IMG, "alice", "", "2027-03-08T09:00Z", tmp_path / "p.csv")
