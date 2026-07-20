from unittest.mock import Mock, patch

import pst_decomp.pglib_publication_benchmark as benchmark


def test_m_branching_certificate_fraction_is_forwarded():
    sentinel = object()
    with patch.object(
        benchmark,
        "solve_matpower_luo_decomposition",
        return_value=sentinel,
    ) as solve, patch.object(benchmark, "_luo_row", return_value="ROW"):
        row = benchmark._run_method(
            "M",
            Mock(),
            None,
            0.0,
            None,
            None,
            None,
            True,
            31,
            0.9,
            None,
            branching_certificate_wall_fraction=0.25,
        )
    assert row == "ROW"
    assert solve.call_args.kwargs["branching_certificate_wall_fraction"] == 0.25
