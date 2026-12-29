import datetime as dt
import unittest

from scripts.streak_card import compute, render

D = dt.date(2026, 12, 30)


def days(counts):
    """counts[0] is the oldest day, counts[-1] is D."""
    start = D - dt.timedelta(days=len(counts) - 1)
    return {start + dt.timedelta(days=i): c for i, c in enumerate(counts)}


class StreakCard(unittest.TestCase):
    def test_total_and_longest(self):
        s = compute(days([1, 2, 3, 0, 1, 1]), D)
        self.assertEqual(s["total"], 8)
        self.assertEqual(s["longest"][0], 3)

    def test_zero_today_keeps_current_streak(self):
        self.assertEqual(compute(days([0, 2, 1, 0]), D)["current"][0], 2)

    def test_two_zero_days_break_streak(self):
        self.assertEqual(compute(days([3, 0, 0]), D)["current"][0], 0)

    def test_render_has_all_labels(self):
        svg = render(compute(days([1, 0, 1]), D), D)
        for label in ("Total Contributions", "Current Streak", "Longest Streak"):
            self.assertIn(label, svg)


if __name__ == "__main__":
    unittest.main()
