"""Regression tests for the official Boshen eight-line measurement scale."""
from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))
os.chdir(PROJECT_ROOT)

from algorithms import BoshenAlgorithms


class OfficialEightLineRegressionTest(unittest.TestCase):
    """Protect the ratios extracted from the official C8Line constant table."""

    OFFICIAL_RATIOS = [1.83, 2.40, 3.10, 3.50, 3.97, 4.70, 5.25, 6.00]
    # The repeated comparison screenshot has A=10488.1 and B=10394.0.
    # Values below are the official C8Line positions for that exact A/B pair.
    REFERENCE_PRICES = [
        10315.897,
        10262.260,
        10196.390,
        10158.750,
        10114.523,
        10045.830,
        9994.075,
        9923.500,
    ]

    def setUp(self) -> None:
        BoshenAlgorithms._config_cache = None

    def test_config_uses_exactly_the_official_eight_ratios(self) -> None:
        self.assertEqual(BoshenAlgorithms.get_config()["ratios"], self.OFFICIAL_RATIOS)
        self.assertEqual(BoshenAlgorithms.DEFAULT_RATIOS, self.OFFICIAL_RATIOS)

    def test_reference_a_b_pair_produces_official_eight_positions(self) -> None:
        levels = BoshenAlgorithms.calculate_levels(10488.1, 10394.0)
        self.assertEqual([ratio for ratio, _ in levels], self.OFFICIAL_RATIOS)
        self.assertEqual(len(levels), 8)
        for (_, actual), expected in zip(levels, self.REFERENCE_PRICES):
            self.assertAlmostEqual(actual, expected, places=3)

    def test_names_match_the_eight_line_order(self) -> None:
        self.assertEqual(
            BoshenAlgorithms.LINE_NAMES,
            ["一线", "二线", "三线", "四线", "五线", "六线", "七线", "八线"],
        )


if __name__ == "__main__":
    unittest.main()
