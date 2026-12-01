from core.guardrails import _normalize_number, numeric_grounding_check


def test_normalize_billion():
    assert _normalize_number("3.3B") == "3300000000"
    assert _normalize_number("3.3 billion") == "3300000000"


def test_normalize_comma():
    assert _normalize_number("1,000") == "1000"


def test_grounding_flags_unknown():
    ctx = "The model has 110M parameters."
    gen = "The model has 110M parameters and 99% accuracy."
    flagged = numeric_grounding_check(gen, ctx)
    assert any("99" in f for f in flagged)
    assert all("110" not in f for f in flagged)