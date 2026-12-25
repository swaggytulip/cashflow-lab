"""Regression checks for the fictional case study. Run python -m unittest -v."""
import unittest

import numpy as np

import analysis as model


class CashflowTests(unittest.TestCase):
    def test_zero_is_allowed_and_a_temporary_gap_counts(self):
        paths = np.array([[100, 0, 100], [100, -1, 100]])
        self.assertEqual(model.sim.calculate_risk_metrics(paths, 100)["Cash Shortfall Risk"], .5)

    def test_purchase_at_opening_and_monthly_costs(self):
        paths = model.sim.simulate_cash_flow(
            np.array([[13, 15]]), initial_cash=2100, price=120, variable_cost=25,
            fixed_cost=1500, investment=2000, savings=15, maintenance=50
        )
        np.testing.assert_array_equal(paths, [[100, -20, 80]])

    def test_temporary_shock(self):
        original = np.full((5, 12), 20)
        reduced = model.reduce_demand(original, 1, 4, 3, 43)
        np.testing.assert_array_equal(reduced[0], [20, 20, 20, 0, 0, 0, 20, 20, 20, 20, 20, 20])

    def test_historical_benchmark(self):
        self.assertAlmostEqual(model.data.get_covid_shock(model.data.load_economy()), 1 - 26774 / 32296)

    def test_experiment_results_and_price_ceilings(self):
        for duration, risk, expected_rate, ceiling in [(3, .05, 51.46, 1090),
                                                       (6, .05, 57.38, 750),
                                                       (6, .01, 57.38, 190)]:
            with self.subTest(duration=duration, risk=risk):
                report = model.run_analysis(initial_cash=2100, start_month=1,
                                            duration=duration, acceptable_risk=risk)
                rate = report["scenarios"].loc[("Demand -30%", "Buy now"), "Shortfall %"]
                self.assertAlmostEqual(rate, expected_rate)
                self.assertEqual(report["budgets"].loc["Demand -30%", "Max price $"], ceiling)

    def test_minimum_reserve_boundary(self):
        needs = np.array([0, 5, 10, 30, 80])
        self.assertEqual(model.minimum_reserve(needs, .20), 30)
        self.assertGreater(np.mean(needs > 29.99), .20)


if __name__ == "__main__":
    unittest.main()
