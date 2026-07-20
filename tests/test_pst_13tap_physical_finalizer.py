import pytest

from experiments import finalize_pst_13tap_physical as finalizer


def test_interval_overlap_requires_ordered_finite_intervals():
    assert finalizer._intervals_overlap(10.0, 12.0, 11.5, 13.0)
    assert not finalizer._intervals_overlap(10.0, 12.0, 12.1, 13.0)
    assert not finalizer._intervals_overlap(12.0, 10.0, 10.0, 12.0)
    assert not finalizer._intervals_overlap(None, 12.0, 10.0, 12.0)


def test_finalizer_requires_exactly_one_benchmark_row():
    with pytest.raises(ValueError, match="exactly one benchmark row"):
        finalizer._single_benchmark_row({"benchmark": {"rows": []}}, "M")


def test_finalizer_rejects_noninteger_tap_vectors():
    with pytest.raises(ValueError, match="tap vector"):
        finalizer._tap_vector({"tap_vector": [0, 1.5]}, "M")


def test_finalizer_requires_boolean_gate_values():
    assert finalizer._all_true({"a": True, "b": True}, ("a", "b"))
    assert not finalizer._all_true({"a": 1, "b": True}, ("a", "b"))
