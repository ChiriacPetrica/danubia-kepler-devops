"""Task 4: every product names its release, and national services can verify it."""
import pytest

from manifest import build_manifest, make_key, sign, verify

REQUIRED = ["release_id", "run_id", "input_id", "image_digest", "weights_digest",
            "valid_from_utc", "valid_until_utc"]  # Sable's signing_policy


@pytest.fixture
def key(tmp_path):
    return make_key(tmp_path / "demo.key")


def test_manifest_links_run_to_release_and_inputs():
    m = build_manifest("AI0604")
    assert all(m.get(f) for f in REQUIRED)
    assert m["release_id"] == "R09"
    assert m["input_id"] == "IN06D"
    assert m["weights_digest"] == "sha256:e1a5000000b9"
    assert m["input_manifest_digest"] == "sha256:1a06c0de0004"


def test_validity_window_from_policy():
    m = build_manifest("AI0604")  # analysis 2027-04-03T06:00Z, validity_hours = 12
    assert m["valid_from_utc"] == "2027-04-03T06:00Z"
    assert m["valid_until_utc"] == "2027-04-03T18:00Z"


def test_signed_manifest_verifies(key):
    assert verify(sign(build_manifest("AI0602"), key), key, "2027-03-15T08:13Z")


def test_edited_field_fails(key):
    m = sign(build_manifest("AI0602"), key)
    m["release_id"] = "R07"          # someone relabels a held release as approved
    assert not verify(m, key, "2027-03-15T08:13Z")


def test_stale_product_fails(key):
    m = sign(build_manifest("AI0602"), key)
    assert not verify(m, key, "2027-03-16T08:13Z")   # a valid signature, but a day old


def test_unsigned_or_wrong_key_fails(key, tmp_path):
    m = build_manifest("AI0602")
    assert not verify(m, key, "2027-03-15T08:13Z")
    other = make_key(tmp_path / "other.key")
    assert not verify(sign(m, other), key, "2027-03-15T08:13Z")


def test_unknown_run_is_clean_error():
    with pytest.raises(SystemExit, match="unknown run_id AI9999"):
        build_manifest("AI9999")
