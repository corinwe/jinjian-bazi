#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""为 21§ 双引擎报告追加「§24 未来20年流年详析（2026–2045）」。

用法：
    python3 scripts/append_liunian_2026_2045.py <姓名> <报告路径>

设计原则（2026-11-23 重构）：
    **零硬编码**——日主、五行、身强弱、喜用忌、大运起止与评分，
    全部从 /tmp/{姓名}_engine.json 读取；出生年从 /tmp/{姓名}_ds.json 的大运序列反推。
    本脚本只负责「取数 → 调 liu_nian_v2 → 渲染表格」。
"""
import json
import os
import sys

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PROJ, "engine"))
from liu_nian_v2 import analyze_liu_nian_v2  # noqa: E402
from shi_shen import get_shi_shen_for_gan  # noqa: E402
from lunar_python import Solar  # noqa: E402

SHISHEN_HINT = {
    "正官": "名分/平台/规则", "七杀": "压力/竞争/权力", "正印": "文书/背书/靠山",
    "偏印": "思考/技术/孤独", "正财": "稳定收入/务实", "偏财": "机会财/外部",
    "食神": "表达/产出/享受", "伤官": "创新/锋芒/不服", "比肩": "同辈/自立/竞争",
    "劫财": "争夺/分利/合伙",
}


def load_ctx(name: str) -> dict:
    """从引擎 JSON / DS JSON 读取全部命理参数（不写死任何个人数据）。"""
    eng = json.load(open(f"/tmp/{name}_engine.json", encoding="utf-8"))
    p, bd, a = eng["paipan"], eng["basic_data"], eng["analysis"]

    dy_list = a["da_yun"]["list"]

    # 出生年：优先 DS 大运序列反推（首运起始年 - 起始年龄），否则用引擎大运表
    birth = None
    try:
        ds = json.load(open(f"/tmp/{name}_ds.json", encoding="utf-8"))
        first = ds["大运"]["序列"][0]
        birth = int(first["起始年份"]) - int(first["起始年龄"])
    except Exception:
        if dy_list:
            birth = int(dy_list[0]["start_year"]) - int(dy_list[0]["start_age"])
    if birth is None:
        raise SystemExit(f"❌ 无法确定 {name} 的出生年（缺 DS/引擎大运数据）")

    return {
        "rz": bd["ri_zhu"]["gan"],
        "rwx": bd["ri_zhu"]["wu_xing"],
        "nyz": p["year_zhi"],
        "nmz": p["month_zhi"],
        "gans": [p["year_gan"], p["month_gan"], p["day_gan"], p["hour_gan"]],
        "zhis": [p["year_zhi"], p["month_zhi"], p["day_zhi"], p["hour_zhi"]],
        "score": a["shen_qiang_ruo"]["score"],
        "label": a["shen_qiang_ruo"]["label"],
        "xi": a["xi_yong_shen"]["xi"],
        "ji": a["xi_yong_shen"]["ji"],
        "birth": birth,
        "dy_list": dy_list,
    }


def dy_of(year: int, dy_list: list[dict]) -> dict:
    """按年份定位所在大运（取 start_year <= year 的最后一步）。"""
    cur = dy_list[0]
    for d in dy_list:
        if d["start_year"] <= year:
            cur = d
    return cur


def level(s: float) -> str:
    if s >= 8.5:
        return "🏆 大吉"
    if s >= 7.0:
        return "✅ 吉"
    if s >= 5.5:
        return "➖ 平"
    if s >= 4.5:
        return "⚠️ 弱"
    return "🔻 低"


def build_section(name: str) -> str:
    c = load_ctx(name)
    rows = []
    for y in range(2026, 2046):
        ec = Solar.fromYmd(y, 6, 1).getLunar().getEightChar()
        yg, yz = ec.getYear()[0], ec.getYear()[1]
        d = dy_of(y, c["dy_list"])
        dg, dz = d["gan_zhi"][0], d["gan_zhi"][1]
        r = analyze_liu_nian_v2(yg, yz, y, c["rz"], c["rwx"], c["nyz"], c["nmz"], dg, dz,
                                c["gans"], c["zhis"], c["score"], c["label"], c["xi"], c["ji"],
                                c["birth"], y - c["birth"] + 1)
        km = r.get("key_months", "").replace("重点月份：", "").replace("重点月份:", "")
        rows.append({
            "year": y, "gz": yg + yz, "dy": d["gan_zhi"], "dy_score": d.get("score", "—"),
            "dy_start": d["start_year"], "dy_end": d["end_year"],
            "ss": r["shi_shen"], "score": r["comprehensive_score"], "km": km,
        })

    L = ["\n\n---\n", "## §24 未来二十年流年详析（2026–2045）\n",
         "> **口径：** `liu_nian_v2.analyze_liu_nian_v2()` 逐年实跑；"
         "十神按日主取，评分 = 流年与原局/大运的合能净分（0–10）。\n",
         "> **数据源：** 引擎 JSON 的 日主/身强弱/喜忌/大运 全量读取，无人工录入。\n",
         "> **读法：** ≥8.5 大吉｜7.0–8.4 吉｜5.5–6.9 平｜4.5–5.4 弱｜<4.5 低。"
         "分数是「能量匹配度」，不是「事件吉凶」——高分年也会有事，只是扛得住。\n"]

    # 24.1 大运分段
    L.append("### 24.1 大运分段总览\n")
    L.append("| 大运 | 起止年 | 十神 | 大运分｜流年均 | 一句话判读 |")
    L.append("|:---|:---:|:---|:---:|:---|")
    seen = []
    for r in rows:
        if r["dy"] not in seen:
            seen.append(r["dy"])
    for dy in seen:
        grp = [r for r in rows if r["dy"] == dy]
        ss = get_shi_shen_for_gan(dy[0], c["rz"])
        hint = SHISHEN_HINT.get(ss, "")
        avg = sum(r["score"] for r in grp) / len(grp)
        L.append(f"| **{dy}** | {grp[0]['dy_start']}–{grp[0]['dy_end']} | {ss}（{hint}） | "
                 f"**{grp[0]['dy_score']}/10** ｜ {avg:.1f} | "
                 f"{'顺' if avg >= 7 else ('平' if avg >= 5.5 else '逆')} |")
    L.append("")

    # 24.2 逐年
    L.append("### 24.2 逐年详表（2026–2045）\n")
    L.append("| 年份 | 干支 | 大运 | 十神 | 评分 | 等级 | 关键月 | 主要读法 |")
    L.append("|:---:|:---:|:---:|:---|:---:|:---:|:---|:---|")
    for r in rows:
        hint = SHISHEN_HINT.get(r["ss"], "")
        L.append(f"| **{r['year']}** | {r['gz']} | {r['dy']} | {r['ss']}（{hint}） | "
                 f"**{r['score']:.1f}** | {level(r['score'])} | {r['km'] or '—'} | "
                 f"{'顺势推进' if r['score'] >= 7 else ('守中求进' if r['score'] >= 5.5 else '收敛蓄力')} |")
    L.append("")

    # 24.3 窗口
    high = [r for r in rows if r["score"] >= 7.0]
    low = [r for r in rows if r["score"] < 5.5]
    L.append("### 24.3 窗口小结\n")
    if high:
        L.append(f"- **优势年（≥7.0，共 {len(high)} 年）：** "
                 + "、".join(f"{r['year']}({r['score']:.1f})" for r in high))
    if low:
        L.append(f"- **弱势年（<5.5，共 {len(low)} 年）：** "
                 + "、".join(f"{r['year']}({r['score']:.1f})" for r in low))
    L.append("")

    # 24.4 建议
    L.append("### 24.4 行动建议（按窗口）\n")
    L.append("| 时段 | 策略 |")
    L.append("|:---|:---|")
    if high:
        L.append(f"| **{high[0]['year']} 起的高分年** | 主动出击：谈条件、换平台、投项目、扩规模 |")
    if low:
        L.append(f"| **{low[0]['year']} 起的低分年** | 收敛蓄力：不裸辞、不重投、不担保，守住现金流与技术资产 |")
    L.append("| 每年重点月 | 表中「关键月」为引擎给出的应期窗口，重要决策尽量落在这些月份 |")
    L.append("")
    return "\n".join(L)


def main():
    if len(sys.argv) < 3:
        print("用法: python3 scripts/append_liunian_2026_2045.py <姓名> <报告路径>")
        sys.exit(1)
    name, path = sys.argv[1], sys.argv[2]
    with open(path, "a", encoding="utf-8") as f:
        f.write(build_section(name))
    print(f"✅ 已追加 §24 → {path}")


if __name__ == "__main__":
    main()
