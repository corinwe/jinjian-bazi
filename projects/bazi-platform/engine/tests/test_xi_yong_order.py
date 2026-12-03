#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""喜用神排序回归测试（2026-11-23）。

**不写死答案**：测试内部独立实现一遍五行生克规则，再从引擎输出反推期望值，
两套实现交叉验证。规则来源：bazi-fortune-analysis §4.2
    身强（>60）/从弱/中和偏强（≥55）→ 克泄耗 = 食伤 > 财 > 官
    身弱（<40）/中和偏弱（<45）/从旺 → 生扶 = 印 > 比

运行：
    pytest engine/tests/test_xi_yong_order.py -q
    python3 engine/tests/test_xi_yong_order.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from pipeline_v5 import run_pipeline  # noqa: E402

# 独立实现的生克表（与被测引擎的解耦，避免同源掩盖错误）
SHENG = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}
KE = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}

CASES = [
    # (姓名, 性别, 年干,年支,月干,月支,日干,日支,时干,时支, 出生年)
    ("魏启令", "男", "庚", "申", "癸", "未", "辛", "亥", "辛", "卯", 1980),
    ("主母", "女", "丁", "卯", "丁", "未", "庚", "午", "壬", "午", 1987),
    ("少爷", "男", "辛", "卯", "癸", "巳", "丙", "戌", "癸", "巳", 2011),
]


def expected_xi(ri_wx: str, label: str, score: float) -> list[str]:
    """按原始规则推出喜用顺序（测试侧独立实现）。"""
    sheng_wo = next(k for k, v in SHENG.items() if v == ri_wx)   # 印：生我
    wo_sheng = SHENG[ri_wx]                                      # 食伤：我生
    wo_ke = KE[ri_wx]                                            # 财：我克
    ke_wo = next(k for k, v in KE.items() if v == ri_wx)         # 官杀：克我

    weak = label == "身弱" or label == "从旺" or (label == "中和" and score < 45)
    return [sheng_wo, ri_wx] if weak else [wo_sheng, wo_ke, ke_wo]


def test_xi_yong_order():
    for name, gender, *rest in CASES:
        *pillars, year = rest
        out = run_pipeline(name, gender, *pillars, year, 1, 1)
        a = out["analysis"]
        ri_wx = out["basic_data"]["ri_zhu"]["wu_xing"]
        label = a["shen_qiang_ruo"]["label"]
        score = a["shen_qiang_ruo"]["score"]

        exp = expected_xi(ri_wx, label, score)
        got = a["xi_yong_shen"]["xi"]
        assert got == exp, f"{name}（{ri_wx}/{label}{score}）: 规则推导 {exp}，引擎输出 {got}"
        print(f"✅ {name}（{ri_wx}/{label}{score}）: {got}")


if __name__ == "__main__":
    test_xi_yong_order()
