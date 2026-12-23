"""Configuration loading must not depend on the launch working directory."""
from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
import warnings
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

PROJECT_ROOT = Path(__file__).resolve().parents[1]
with mock.patch.object(sys, "path", [str(PROJECT_ROOT)] + sys.path):
    import algorithms

BoshenAlgorithms = algorithms.BoshenAlgorithms


class ConfigLoadingTest(unittest.TestCase):
    CUSTOM_RATIOS = [0, -1, 0.5, 2, 3.25, 4, 7, 9.5]

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        self.module_dir = root / "module"
        self.cwd_dir = root / "unrelated"
        self.bundle_dir = root / "bundle"
        self.exe_dir = root / "exe"
        for directory in (self.module_dir, self.cwd_dir, self.bundle_dir, self.exe_dir):
            directory.mkdir()

        original_cwd = os.getcwd()
        self.addCleanup(os.chdir, original_cwd)
        os.chdir(self.cwd_dir)
        original_cache = BoshenAlgorithms._config_cache
        self.addCleanup(setattr, BoshenAlgorithms, "_config_cache", original_cache)
        BoshenAlgorithms._config_cache = None
        self.runtime = SimpleNamespace(
            frozen=False, executable=str(self.exe_dir / "BoshenClone.exe")
        )
        for patcher in (
            mock.patch.object(algorithms, "__file__", str(self.module_dir / "algorithms.py")),
            mock.patch.object(algorithms, "sys", self.runtime),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)

    def write_config(self, directory, config, encoding="utf-8"):
        path = directory / "config.json"
        path.write_text(json.dumps(config, ensure_ascii=False), encoding=encoding)
        return path

    def assert_default(self, config):
        self.assertEqual(config, {"ratios": BoshenAlgorithms.DEFAULT_RATIOS})

    def assert_invalid(self):
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            self.assert_default(BoshenAlgorithms.get_config())
        self.assertEqual(len(caught), 1)
        self.assertIs(caught[0].category, RuntimeWarning)
        message = str(caught[0].message)
        self.assertIn(str(self.module_dir / "config.json"), message)
        self.assertIn("using built-in official defaults", message)

    def test_source_ignores_unrelated_cwd_old_eight_and_ten_values(self):
        expected = {"ratios": self.CUSTOM_RATIOS, "line_width": 2}
        self.write_config(self.module_dir, expected)
        for count in (8, 10):
            with self.subTest(cwd_ratio_count=count):
                BoshenAlgorithms._config_cache = None
                self.write_config(self.cwd_dir, {"ratios": [99] * count})
                self.assertEqual(BoshenAlgorithms.get_config(), expected)

    def test_missing_module_config_never_searches_cwd(self):
        for count in (8, 10):
            with self.subTest(cwd_ratio_count=count):
                BoshenAlgorithms._config_cache = None
                self.write_config(self.cwd_dir, {"ratios": [99] * count})
                self.assert_default(BoshenAlgorithms.get_config())

    def test_source_ignores_meipass_without_frozen(self):
        self.runtime._MEIPASS = str(self.bundle_dir)
        self.write_config(self.bundle_dir, {"ratios": [99] * 8})
        expected = {"ratios": self.CUSTOM_RATIOS}
        self.write_config(self.module_dir, expected)
        self.assertEqual(BoshenAlgorithms.get_config(), expected)

    def test_frozen_uses_meipass_before_exe_module_and_cwd(self):
        self.runtime.frozen = True
        self.runtime._MEIPASS = str(self.bundle_dir)
        expected = {"ratios": self.CUSTOM_RATIOS}
        self.write_config(self.bundle_dir, expected)
        for directory in (self.exe_dir, self.module_dir, self.cwd_dir):
            self.write_config(directory, {"ratios": [99] * 8})
        self.assertEqual(BoshenAlgorithms.get_config(), expected)

    def test_missing_meipass_config_does_not_search_other_directories(self):
        self.runtime.frozen = True
        self.runtime._MEIPASS = str(self.bundle_dir)
        for directory in (self.exe_dir, self.module_dir, self.cwd_dir):
            self.write_config(directory, {"ratios": [99] * 8})
        self.assert_default(BoshenAlgorithms.get_config())

    def test_frozen_without_meipass_uses_exe_directory(self):
        self.runtime.frozen = True
        expected = {"ratios": self.CUSTOM_RATIOS}
        self.write_config(self.exe_dir, expected)
        for directory in (self.module_dir, self.cwd_dir):
            self.write_config(directory, {"ratios": [99] * 8})
        self.assertEqual(BoshenAlgorithms.get_config(), expected)

    def test_missing_exe_config_does_not_search_module_or_cwd(self):
        self.runtime.frozen = True
        for directory in (self.module_dir, self.cwd_dir):
            self.write_config(directory, {"ratios": [99] * 8})
        self.assert_default(BoshenAlgorithms.get_config())

    def test_utf8_and_utf8_bom_preserve_custom_values_and_other_fields(self):
        expected = {"ratios": self.CUSTOM_RATIOS, "label": "自定义八线", "style": {"width": 2}}
        for encoding in ("utf-8", "utf-8-sig"):
            with self.subTest(encoding=encoding):
                BoshenAlgorithms._config_cache = None
                self.write_config(self.module_dir, expected, encoding)
                self.assertEqual(BoshenAlgorithms.get_config(), expected)

    def test_malformed_json_and_invalid_utf8_warn_and_fall_back(self):
        for content in (b"{broken", b"\xff\xfe\xfa"):
            with self.subTest(content=content):
                BoshenAlgorithms._config_cache = None
                (self.module_dir / "config.json").write_bytes(content)
                self.assert_invalid()

    def test_invalid_structures_warn_and_fall_back(self):
        invalid = [
            None, [], "text", 3, True, {},
            {"ratios": None}, {"ratios": "12345678"}, {"ratios": {}},
            {"ratios": []}, {"ratios": [1] * 7}, {"ratios": [1] * 9},
            {"ratios": [1] * 10},
        ]
        for value in ("1", None, {}, []):
            invalid.append({"ratios": [1] * 7 + [value]})
        for config in invalid:
            with self.subTest(config=config):
                BoshenAlgorithms._config_cache = None
                self.write_config(self.module_dir, config)
                self.assert_invalid()

    def test_nan_infinity_and_bool_warn_and_fall_back(self):
        for value in (float("nan"), float("inf"), -float("inf"), True, False):
            with self.subTest(value=value):
                BoshenAlgorithms._config_cache = None
                self.write_config(self.module_dir, {"ratios": [1] * 7 + [value]})
                self.assert_invalid()

    def test_unreadable_config_warns_and_falls_back(self):
        with mock.patch("builtins.open", side_effect=PermissionError("access denied")):
            self.assert_invalid()

    def test_valid_config_is_cached_until_explicit_reset(self):
        expected = {"ratios": self.CUSTOM_RATIOS}
        self.write_config(self.module_dir, expected)
        self.assertEqual(BoshenAlgorithms.get_config(), expected)
        replacement = {"ratios": [2] * 8}
        self.write_config(self.module_dir, replacement)
        os.chdir(self.exe_dir)
        self.runtime.frozen = True
        with mock.patch("builtins.open") as opened:
            self.assertEqual(BoshenAlgorithms.get_config(), expected)
            opened.assert_not_called()
        self.runtime.frozen = False
        BoshenAlgorithms._config_cache = None
        self.assertEqual(BoshenAlgorithms.get_config(), replacement)

    def test_missing_config_default_is_cached_until_explicit_reset(self):
        self.assert_default(BoshenAlgorithms.get_config())
        replacement = {"ratios": self.CUSTOM_RATIOS}
        self.write_config(self.module_dir, replacement)
        with mock.patch("builtins.open") as opened:
            self.assert_default(BoshenAlgorithms.get_config())
            opened.assert_not_called()
        BoshenAlgorithms._config_cache = None
        self.assertEqual(BoshenAlgorithms.get_config(), replacement)

    def test_invalid_config_default_is_cached_without_repeated_warning(self):
        self.write_config(self.module_dir, {"ratios": [1] * 10})
        self.assert_invalid()
        self.write_config(self.module_dir, {"ratios": self.CUSTOM_RATIOS})
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            self.assert_default(BoshenAlgorithms.get_config())
        self.assertEqual(caught, [])

    def test_valid_cached_config_returns_independent_deep_copies(self):
        expected = {"ratios": self.CUSTOM_RATIOS, "style": {"colors": ["blue"]}}
        self.write_config(self.module_dir, expected)
        first = BoshenAlgorithms.get_config()
        first["ratios"][0] = 999
        first["style"]["colors"].append("red")
        first["extra"] = True
        second = BoshenAlgorithms.get_config()
        self.assertEqual(second, expected)
        second["style"]["colors"].clear()
        self.assertEqual(BoshenAlgorithms.get_config(), expected)

    def test_default_copies_do_not_mutate_cache_or_builtin_ratios(self):
        original = list(BoshenAlgorithms.DEFAULT_RATIOS)
        first = BoshenAlgorithms.get_config()
        first["ratios"][0] = 999
        first["extra"] = True
        self.assert_default(BoshenAlgorithms.get_config())
        self.assertEqual(BoshenAlgorithms.DEFAULT_RATIOS, original)


if __name__ == "__main__":
    unittest.main()
