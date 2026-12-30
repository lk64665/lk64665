import datetime as dt
import unittest
import xml.dom.minidom

from scripts.build_profile import (CONTACTS, PROJECTS, THEMES, compute, contact, footer,
                                   hero, numbers, project,
                                   text_width, wrap)

D = dt.date(2026, 12, 30)


def days(counts):
    """counts[-1] is D."""
    start = D - dt.timedelta(days=len(counts) - 1)
    return {start + dt.timedelta(days=i): c for i, c in enumerate(counts)}


class Streaks(unittest.TestCase):
    def test_total_and_longest(self):
        s = compute(days([1, 2, 3, 0, 1, 1]), D)
        self.assertEqual((s["total"], s["longest"]), (8, 3))

    def test_zero_today_keeps_current_streak(self):
        self.assertEqual(compute(days([0, 2, 1, 0]), D)["current"], 2)

    def test_two_zero_days_break_streak(self):
        self.assertEqual(compute(days([3, 0, 0]), D)["current"], 0)

    def test_first_active_day(self):
        self.assertEqual(compute(days([0, 0, 5]), D)["first"], D)


class Drawing(unittest.TestCase):
    def test_wrap_respects_width(self):
        for line in wrap("a fairly long sentence that should wrap onto more lines", 29, 200):
            self.assertLessEqual(text_width(line, 29), 200)

    def test_everything_is_valid_xml_and_repeatable(self):
        stats = compute(days([1, 2, 3]), D)
        for t in THEMES.values():
            makers = [lambda: hero(t), lambda: footer(t), lambda: numbers(t, stats, 10)]
            makers += [lambda i=i, p=p: project(t, i, *p[1:]) for i, p in enumerate(PROJECTS)]
            makers += [lambda i=i, c=c: contact(t, i, *c[1:]) for i, c in enumerate(CONTACTS)]
            for make in makers:
                xml.dom.minidom.parseString(make())
                self.assertEqual(make(), make())

    def test_leetcode_is_optional(self):
        stats = compute(days([1]), D)
        self.assertIn("LeetCode", numbers(THEMES["light"], stats, 10))
        self.assertNotIn("LeetCode", numbers(THEMES["light"], stats, None))


if __name__ == "__main__":
    unittest.main()
