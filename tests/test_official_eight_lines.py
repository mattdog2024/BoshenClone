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
    """Protect the ratios verified against the official reference screenshot."""

    OFFICIAL_RATIOS = [1.784, 2.351, 3.027, 3.459, 3.865, 4.622, 5.135, 5.865]
    # The screenshot has A=10488 and B=10400.  Values below are the official
    # eight-line positions calculated from that same A/B reference pair.
    REFERENCE_PRICES = [
        10331.008,
        10281.112,
        10221.624,
        10183.608,
        10147.880,
        10081.264,
        10036.120,
        9971.880,
    ]

    def setUp(self) -> None:
        BoshenAlgorithms._config_cache = None

    def test_config_uses_exactly_the_official_eight_ratios(self) -> None:
        self.assertEqual(BoshenAlgorithms.get_config()["ratios"], self.OFFICIAL_RATIOS)
        self.assertEqual(BoshenAlgorithms.DEFAULT_RATIOS, self.OFFICIAL_RATIOS)

    def test_reference_a_b_pair_produces_official_eight_positions(self) -> None:
        levels = BoshenAlgorithms.calculate_levels(10488.0, 10400.0)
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
