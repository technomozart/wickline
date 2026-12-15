import unittest
from skills.wickline.scripts.paper import scenario


class Paper(unittest.TestCase):
    def test_downside(self):
        a = scenario("0.5", "-30", "1", "1", "5", "0.002")
        self.assertEqual(a["net_pnl_sol"], "-0.177825")
        self.assertEqual(a["zero_recovery_pnl_same_costs_sol"], "-0.507")

    def test_small(self):
        self.assertEqual(scenario("0.000000001", "5", "0", "0", "0", "0")["net_pnl_sol"], "0.00000000005")

    def test_flat(self):
        self.assertEqual(scenario("1", "0", "0", "0", "0", "0")["break_even_move_pct_approx"], "0")
        self.assertEqual(scenario("1", "0", "2", "0", "0", "0.005")["break_even_move_pct_approx"], "2.5")

    def test_zero(self):
        a = scenario("1", "-100", "1", "1", "9", "0.001")
        self.assertEqual(a["net_pnl_sol"], a["zero_recovery_pnl_same_costs_sol"])

    def test_invalid(self):
        for i, val in enumerate(["0", "-101", "100", "-1", "NaN", "-1"]):
            args = ["1"] * 6
            args[i] = val
            with self.assertRaises(ValueError):
                scenario(*args)
