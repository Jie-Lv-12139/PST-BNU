"""Regression checks for the Jabr fixed-integer objective boundary."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import textwrap
import unittest


ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "third_party/jabr_oa_reference"


class JabrReferenceObjectiveTests(unittest.TestCase):
    def test_fixed_integer_uses_quadratic_cost_but_relaxation_uses_ci(self):
        script = textwrap.dedent(
            """
            import json
            import numpy as np

            from src.model_builder import ModelBuilder
            from src.nlp_solver.ipopt_adapter import (
                _Callbacks,
                _ProblemData,
                _build_hessian_structure,
            )
            from src.power_system_model import Bus, Generator, PowerSystemCase

            case = PowerSystemCase(
                name="objective_unit",
                base_mva=100.0,
                buses=[Bus(0, 1, 3, 0.0, 0.0, 0.0, 0.0,
                           1.0, 0.0, 1.1, 0.9)],
                branches=[],
                generators=[Generator(
                    0, 0, 50.0, 0.0, 100.0, 20.0, 50.0, -50.0,
                    1.0, 1, c0=10.0, c1=2.0, c2=0.1,
                )],
            )
            model = ModelBuilder(case).build()
            pd = _ProblemData(case, model, model.vmap.num_x)
            rows, cols = _build_hessian_structure(pd)
            empty = np.array([], dtype=np.int32)
            exact = _Callbacks(
                pd, empty, empty, rows, cols,
                exact_quadratic_objective=True,
            )
            relaxed = _Callbacks(
                pd, empty, empty, rows, cols,
                exact_quadratic_objective=False,
            )
            z = np.concatenate([model.x0.copy(), model.y0.copy()])
            z[model.vmap.Pg_idx(0)] = 0.5
            z[model.vmap.ci_idx(0)] = 77.0
            z[model.vmap.num_x + model.vmap.alpha_idx(0)] = 1.0
            exact_gradient = exact.gradient(z)
            relaxed_gradient = relaxed.gradient(z)
            print(json.dumps({
                "exact_objective": exact.objective(z),
                "relaxed_objective": relaxed.objective(z),
                "exact_pg_gradient": exact_gradient[model.vmap.Pg_idx(0)],
                "exact_alpha_gradient": exact_gradient[
                    model.vmap.num_x + model.vmap.alpha_idx(0)
                ],
                "relaxed_ci_gradient": relaxed_gradient[
                    model.vmap.ci_idx(0)
                ],
                "exact_pg_hessian": exact.hessian(
                    z, np.zeros(pd.m), 1.0
                )[0],
                "relaxed_pg_hessian": relaxed.hessian(
                    z, np.zeros(pd.m), 1.0
                )[0],
            }))
            """
        )
        completed = subprocess.run(
            (sys.executable, "-c", script),
            cwd=REFERENCE,
            check=True,
            capture_output=True,
            text=True,
        )
        actual = json.loads(completed.stdout)

        self.assertAlmostEqual(actual["exact_objective"], 360.0)
        self.assertAlmostEqual(actual["relaxed_objective"], 77.0)
        self.assertAlmostEqual(actual["exact_pg_gradient"], 1200.0)
        self.assertAlmostEqual(actual["exact_alpha_gradient"], 10.0)
        self.assertAlmostEqual(actual["relaxed_ci_gradient"], 1.0)
        self.assertAlmostEqual(actual["exact_pg_hessian"], 2000.0)
        self.assertAlmostEqual(actual["relaxed_pg_hessian"], 0.0)


if __name__ == "__main__":
    unittest.main()
