#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""喜用神排序回归测试（2026-11-23 修正：食伤 > 财 > 官）。

规则来源：bazi-fortune-analysis §4.2
    身强（>60）/从弱/中和偏强 → 克泄耗 = 食伤 > 财 > 官
    身弱（<40）/从旺            → 生扶   = 印 > 比

运行：
    pytest engine/tests/test_xi_yong_order.py -q
    python3 engine/tests/test_xi_yong_order.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from pipeline_v5 import run_pipeline  # noqa: E402

CASES = [
    # (姓名, 性别, [年干,年支,月干,月支,日干,日支,时干,时支], 出生年, 期望喜用)
    ("魏启令", "男", ["庚", "申", "癸", "未", "辛", "亥", "辛", "卯"], 1980, ["水", "木", "火"]),
    ("主母", "女", ["丁", "卯", "丁", "未", "庚", "午", "壬", "午"], 1987, ["水", "木", "火"]),
    ("少爷", "男", ["辛", "卯", "癸", "巳", "丙", "戌", "癸", "巳"], 2011, ["土", "金", "水"]),
]


def test_xi_yong_order():
    for name, gender, p, y, expected in CASES:
        out = run_pipeline(name, gender, *p, y, 1, 1)
        got = out["analysis"]["xi_yong_shen"]["xi"]
        assert got == expected, f"{name}: 期望 {expected}，实际 {got}"
        print(f"✅ {name}: {got}")


if __name__ == "__main__":
    test_xi_yong_order()
