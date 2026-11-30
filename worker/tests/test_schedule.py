"""Offline tests for shift windows. Run: python -m unittest discover worker/tests"""

import datetime as dt
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from recognizer.schedule import Margins, active_shifts, is_active, next_change  # noqa: E402

M = Margins()  # 60, 120, 30, 180
MON = dt.date(2026, 11, 30)  # a Monday


def at(day, hhmm):
    return dt.datetime.combine(day, dt.time.fromisoformat(hhmm))


class WindowTest(unittest.TestCase):
    day_shift = {"kind": "fixed", "start_time": "09:00:00", "end_time": "18:00:00", "days": [1, 2, 3, 4, 5, 6]}

    def test_fixed_shift_windows(self):
        s = [self.day_shift]
        self.assertFalse(is_active(s, at(MON, "07:59"), M))
        self.assertTrue(is_active(s, at(MON, "08:00"), M))   # start - 60
        self.assertTrue(is_active(s, at(MON, "11:00"), M))   # start + 120
        self.assertFalse(is_active(s, at(MON, "13:00"), M))  # mid-day: stream off
        self.assertTrue(is_active(s, at(MON, "17:30"), M))   # end - 30
        self.assertTrue(is_active(s, at(MON, "21:00"), M))   # end + 180
        self.assertFalse(is_active(s, at(MON, "21:01"), M))

    def test_day_off(self):
        sunday = MON + dt.timedelta(days=6)
        self.assertFalse(is_active([self.day_shift], at(sunday, "09:00"), M))

    def test_overnight_shift(self):
        night = {"kind": "fixed", "start_time": "18:00", "end_time": "02:00", "days": [1]}
        self.assertTrue(is_active([night], at(MON, "18:30"), M))
        self.assertTrue(is_active([night], at(MON + dt.timedelta(days=1), "02:30"), M))  # Tue morning, Mon's shift
        self.assertFalse(is_active([night], at(MON + dt.timedelta(days=1), "06:00"), M))

    def test_flexible_covers_whole_range(self):
        flex = {"kind": "flexible", "start_time": "08:00", "end_time": "20:00", "days": None}
        self.assertTrue(is_active([flex], at(MON, "13:00"), M))

    def test_no_shifts_means_always_on(self):
        self.assertTrue(is_active([], at(MON, "03:00"), M))

    def test_next_change(self):
        self.assertEqual(next_change([self.day_shift], at(MON, "13:00"), M), "Mon 17:30")

    def test_active_shifts_sources(self):
        rows = [
            {"id": "p", "employee_id": "e1", "kind": "fixed", "start_time": "09:00", "end_time": "18:00", "working_days": [1]},
            {"id": "a", "employee_id": None, "kind": "fixed", "start_time": "14:00", "end_time": "22:00", "working_days": [1]},
            {"id": "gone", "employee_id": "e9", "kind": "fixed", "start_time": "05:00", "end_time": "06:00", "working_days": [1]},
        ]
        asg = [
            {"employee_id": "e2", "shift_id": "a", "effective_from": "2026-11-01", "effective_to": None, "days": None},
            {"employee_id": "e1", "shift_id": "p", "effective_from": "2026-11-01", "effective_to": "2026-11-10", "days": None},
            {"employee_id": "e9", "shift_id": "gone", "effective_from": "2026-11-01", "effective_to": None, "days": None},
        ]
        ov = [{"employee_id": "e1", "shift_id": "p", "work_date": "2026-11-30"}]
        got = active_shifts(rows, asg, [], {"e1", "e2"}, MON)
        self.assertEqual([s["id"] for s in got], ["a"])  # ended assignment + inactive employee ignored
        got = active_shifts(rows, asg, ov, {"e1", "e2"}, MON)
        self.assertEqual(sorted(s["id"] for s in got), ["a", "p"])  # one-day override counts


if __name__ == "__main__":
    unittest.main()
