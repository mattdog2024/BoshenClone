import copy
import json
import math
import os
import sys
import warnings

class BoshenAlgorithms:
    """
    Implements the Boshen Kai Line calculation logic.
    Loads ratios from config.json if available.
    """
    
    _config_cache = None

    # 正版「单」测量只画一线到八线。索引 0 对应一线，索引 7 对应八线。
    LINE_NAMES = ["一线", "二线", "三线", "四线", "五线", "六线", "七线", "八线"]

    # 正版 Demo1.exe 的 C8Line 初始化常量。索引 0 对应一线，索引 7 对应八线。
    DEFAULT_RATIOS = [1.83, 2.40, 3.10, 3.50, 3.97, 4.70, 5.25, 6.00]

    @staticmethod
    def get_config():
        """Load once; set _config_cache to None to explicitly reload."""
        if BoshenAlgorithms._config_cache is not None:
            return copy.deepcopy(BoshenAlgorithms._config_cache)

        config = {"ratios": list(BoshenAlgorithms.DEFAULT_RATIOS)}
        if getattr(sys, "frozen", False):
            config_dir = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
        else:
            config_dir = os.path.dirname(os.path.abspath(__file__))
        config_path = os.path.join(config_dir, "config.json")

        try:
            with open(config_path, "r", encoding="utf-8-sig") as f:
                loaded = json.load(f)
            if not isinstance(loaded, dict):
                raise ValueError("configuration must be a JSON object")
            ratios = loaded.get("ratios")
            if (not isinstance(ratios, list) or len(ratios) != 8
                    or any(isinstance(r, bool) or not isinstance(r, (int, float))
                           or not math.isfinite(r) for r in ratios)):
                raise ValueError("ratios must contain exactly 8 finite numbers (not bool)")
            config = loaded
        except FileNotFoundError:
            pass
        except (OSError, ValueError, TypeError, OverflowError) as e:
            warnings.warn(
                f"Invalid config at {config_path}: {e}; using built-in official defaults.",
                RuntimeWarning,
                stacklevel=2,
            )

        BoshenAlgorithms._config_cache = config
        return copy.deepcopy(config)

    @staticmethod
    def calculate_levels(start_price, end_price):
        """
        Calculates the Boshen levels based on a start (A) and end (B) price.
        Formula: Level = Start + (End - Start) * Ratio
        """
        config = BoshenAlgorithms.get_config()
        ratios = config.get("ratios", [])
        
        diff = end_price - start_price
        levels = []
        for r in ratios:
            price = start_price + diff * r
            levels.append((r, price))
        return levels
