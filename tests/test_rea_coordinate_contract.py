"""REA-backed contract tests; no Qt import, GUI, or original EXE execution."""
from __future__ import annotations

import ast
import struct
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

PROJECT_ROOT = Path(__file__).resolve().parents[1]
with mock.patch.object(sys, "path", [str(PROJECT_ROOT)] + sys.path):
    from algorithms import BoshenAlgorithms


class ReaCoordinateContractTest(unittest.TestCase):
    # Demo1.exe 0x401180 reads these eight binary64 values in this order.
    RATIOS = [1.83, 2.40, 3.10, 3.50, 3.97, 4.70, 5.25, 6.00]
    RATIO_BYTES = [
        "48e17a14ae47fd3f", "3333333333330340",
        "cdcccccccccc0840", "0000000000000c40",
        "c3f5285c8fc20f40", "cdcccccccccc1240",
        "0000000000001540", "0000000000001840",
    ]

    @classmethod
    def setUpClass(cls):
        # Compile only the real drawing method. Qt-shaped values below are tiny
        # stubs: no QApplication, screen access, keyboard input, or GUI launch.
        source = (PROJECT_ROOT / "overlay.py").read_text(encoding="utf-8-sig")
        tree = ast.parse(source)
        overlay = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "Overlay")
        method = next(n for n in overlay.body if isinstance(n, ast.FunctionDef) and n.name == "draw_item")
        namespace = {
            "BoshenAlgorithms": BoshenAlgorithms,
            "QPen": lambda *args: None,
            "QRect": lambda *args: args,
        }
        module = ast.fix_missing_locations(ast.Module(body=[method], type_ignores=[]))
        exec(compile(module, str(PROJECT_ROOT / "overlay.py"), "exec"), namespace)
        cls.draw_method = staticmethod(namespace["draw_item"])

    def setUp(self):
        patcher = mock.patch.object(BoshenAlgorithms, "_config_cache", {"ratios": list(self.RATIOS)})
        patcher.start()
        self.addCleanup(patcher.stop)

    def draw_pixels(self, start_y, end_y):
        calls = []
        point_a = SimpleNamespace(x=lambda: 10, y=lambda: start_y)
        point_b = SimpleNamespace(x=lambda: 20, y=lambda: end_y)
        style = {"color": 0, "width": 1, "style": 0}
        canvas = SimpleNamespace(
            width=lambda: 1000,
            styles={"measurement": style, "highlight": style, "default": style, "handle_fill": 0},
        )
        painter = SimpleNamespace(
            setPen=lambda *args: None,
            drawLine=lambda *args: calls.append(args),
            drawText=lambda *args: None,
            fillRect=lambda *args: None,
            drawRect=lambda *args: None,
        )
        self.draw_method(canvas, painter, {"start": point_a, "end": point_b, "type": "boshen_single"})
        self.assertEqual(len(calls), 11)  # measurement segment, A/B, eight levels
        self.assertEqual(calls[1], (0, start_y, 1000, start_y))
        self.assertEqual(calls[2], (0, end_y, 1000, end_y))
        for _, y1, _, y2 in calls[3:]:
            self.assertIs(type(y1), int)
            self.assertEqual(y1, y2)
        return [line[1] for line in calls[3:]]

    def test_default_double_bytes_match_rea_original_bytes(self):
        self.assertEqual(
            [struct.pack("<d", r).hex() for r in BoshenAlgorithms.DEFAULT_RATIOS],
            self.RATIO_BYTES,
        )

    def test_upward_screen_projection_including_negative_coordinates(self):
        self.assertEqual(self.draw_pixels(500, 407), [329, 276, 211, 174, 130, 62, 11, -58])

    def test_downward_screen_projection(self):
        self.assertEqual(self.draw_pixels(100, 137), [167, 188, 214, 229, 246, 273, 294, 322])

    def test_integer_conversion_is_after_adding_origin(self):
        # 0x433e4a FILD; FMUL; FIADD origin; 0x433e52 conversion.
        # int(100 - 1.83) = 98; 100 + int(-1.83) would incorrectly be 99.
        self.assertEqual(self.draw_pixels(100, 99)[0], 98)

    def test_positive_and_negative_pixels_truncate_toward_zero(self):
        # 0x47dd55 CVTTSD2SI truncates, rather than floor or nearest rounding.
        self.assertEqual(self.draw_pixels(100, 101)[0], 101)
        self.assertEqual(self.draw_pixels(-100, -101)[0], -101)

    def test_equal_endpoints_collapse_all_levels(self):
        self.assertEqual(self.draw_pixels(123, 123), [123] * 8)

    def test_price_levels_keep_fractional_part(self):
        levels = BoshenAlgorithms.calculate_levels(100.0, 101.0)
        self.assertAlmostEqual(levels[0][1], 101.83)
        self.assertNotEqual(levels[0][1], int(levels[0][1]))


if __name__ == "__main__":
    unittest.main()
