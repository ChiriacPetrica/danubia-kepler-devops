"""Task 1: the five gates, checked against the demo hand-off files."""
import gate
from gate import evaluate, score_gate

LIM = [{"param_id": "RR24", "lead_h": "24", "limit": "7.0", "direction": "lower_is_better"}]


def s(score, hi, days=95):
    return [{"param_id": "RR24", "lead_h": "24", "score": str(score), "ci_low": "0",
             "ci_high": str(hi), "n_days_scored": str(days)}]


# --- one test per planted case in the release log -------------------------
def test_r07_planted_rain_regression_is_held():
    decision, reasons = evaluate("R07")
    assert decision == "hold"
    assert any("RR24@24h" in r and "8.2" in r for r in reasons)


def test_r05_too_few_days_stays_parallel():
    assert evaluate("R05")[0] == "parallel"


def test_r08_schema_change_blocked():
    assert evaluate("R08")[0] == "block_schema"


def test_r04_numerics_rejected():
    assert evaluate("R04")[0] == "reject"


def test_good_releases_promote():
    for rid in ("R01", "R02", "R03", "R06", "R09", "R10"):
        assert evaluate(rid)[0] == "promote", rid


# --- Review Focus 1 and 2 ----------------------------------------------------
def test_missing_scores_is_parallel():
    assert score_gate(LIM, [], 90)[0] == "parallel"


def test_limit_without_score_fails():
    extra = LIM + [{"param_id": "T2M", "lead_h": "24", "limit": "1.6", "direction": "lower_is_better"}]
    decision, reasons = score_gate(extra, s(6.0, 6.5), 90)
    assert decision == "hold"
    assert reasons == ["T2M@24h not scored"]


# --- rule details ---------------------------------------------------------
def test_numbers_compared_as_numbers_not_strings():
    # as strings "10.0" > "7.0" is False; as numbers it must hold
    assert score_gate(LIM, s(10.0, 10.5), 90)[0] == "hold"


def test_exactly_at_limit_passes():
    assert score_gate(LIM, s(7.0, 7.4), 90)[0] == "pass"


def test_strict_rain_uses_upper_bound(monkeypatch):
    monkeypatch.setattr(gate, "STRICT_PARAMS", {"RR24"})
    assert score_gate(LIM, s(6.3, 7.2), 90)[0] == "hold"
    assert evaluate("R06")[0] == "hold"


def _with_approver(monkeypatch, release_id, approver_id):
    real_index = gate.index

    def fake_index(name, key):
        table = real_index(name, key)
        if name == "release_registry":
            table[release_id] = {**table[release_id], "approver_id": approver_id}
        return table
    monkeypatch.setattr(gate, "index", fake_index)


def test_physics_only_approver_cannot_promote_ai(monkeypatch):
    _with_approver(monkeypatch, "R06", "APR-COMP")  # Head of Computing on an AI release
    decision, reasons = evaluate("R06")
    assert decision == "awaiting_approval"
    assert "physics_build_promotion" in reasons[0]


def test_research_head_may_promote_physics(monkeypatch):
    _with_approver(monkeypatch, "R10", "APR-RES")
    assert evaluate("R10")[0] == "promote"


def test_duty_lead_cannot_promote_anything(monkeypatch):
    for rid in ("R06", "R10"):
        _with_approver(monkeypatch, rid, "APR-DUTY")
        assert evaluate(rid)[0] == "awaiting_approval", rid


def test_recorded_log_matches_computed_decisions():
    recorded = gate.index("release_gate", "release_id")
    for rid, row in recorded.items():
        expected = "promote" if row["decision"] == "rolled_back" else row["decision"]
        assert evaluate(rid)[0] == expected, rid


# --- score direction (Lumi's direction column) -----------------------------------
HI = [{"param_id": "RR24", "lead_h": "24", "limit": "0.30", "direction": "higher_is_better"}]


def test_higher_is_better_score_below_limit_holds():
    decision, reasons = score_gate(HI, s(0.25, 0.28), 90)
    assert decision == "hold"
    assert reasons == ["RR24@24h score 0.25<0.30"]


def test_higher_is_better_score_above_limit_passes():
    assert score_gate(HI, s(0.35, 0.40), 90)[0] == "pass"


def test_strict_higher_is_better_uses_lower_bound(monkeypatch):
    monkeypatch.setattr(gate, "STRICT_PARAMS", {"RR24"})
    low = [{"param_id": "RR24", "lead_h": "24", "score": "0.35", "ci_low": "0.28",
            "ci_high": "0.40", "n_days_scored": "95"}]
    assert score_gate(HI, low, 90) == ("hold", ["RR24@24h ci_low 0.28<0.30"])


def test_unknown_direction_stops_instead_of_guessing():
    import pytest
    bad = [{**LIM[0], "direction": "smaller"}]
    with pytest.raises(ValueError, match="direction"):
        score_gate(bad, s(6.0, 6.5), 90)
