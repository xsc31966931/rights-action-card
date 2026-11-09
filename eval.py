# -*- coding: utf-8 -*-
"""批量评测：跑全部场景测试用例，产出结果质量量化报告。

用法：python eval.py   → 输出 output/eval_report.md + eval_report.json

指标：
  - 场景识别是否正确（命中预期场景 id）
  - 法条引用：是否取到、是否来自官方源、是否命中场景期望条文
  - 时效红线：条数
  - 来源结构：官方(tier1)/权威媒体(tier2)/其他 占比
  - 性能：单场景耗时、单次调用耗时
"""
import io
import json
import sys
import time
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

from wsa_client import load_api_key
from pipeline import run
from scenarios import SCENARIOS

# 每个场景的测试用例：(纠纷描述, 期望场景id, 期望条文列表)
CASES = [
    ("公司裁员没有给赔偿，说好的N+1也不给", "layoff", ["第四十六条", "第四十七条", "第八十七条"]),
    ("租房押金到期了房东就是不退", "deposit", ["第五百七十七条"]),
    ("网购到假货想退货退款", "fake", ["第五十五条"]),
    ("公司拖欠我三个月工资了", "wage", ["第八十五条"]),
    ("长期加班但是没有加班费", "overtime", ["第四十四条"]),
    ("外卖里吃出异物商家只退款不改赔", "food", ["第一百四十八条"]),
    ("开车被追尾对方全责保险理赔太低", "traffic", ["第七十六条"]),
    ("楼上漏水泡了我家天花板拒不赔偿", "general", []),          # 自定义兜底
    ("健身房跑路了办卡的钱还不退", "general", []),              # 自定义兜底
]


def main():
    key = load_api_key()
    rows, all_ms = [], []
    for text, expect_id, expect_arts in CASES:
        t0 = time.time()
        card = run(text, key)
        wall_ms = int((time.time() - t0) * 1000)
        all_ms.append(wall_ms)

        s = card["stats"]
        n = s["n_evidence"] or 1
        q = card.get("law_quote") or {}
        art_ok = (not expect_arts) or any(q.get("article") == a for a in expect_arts)
        rows.append({
            "input": text,
            "expect": expect_id,
            "got": card["scenario"]["id"],
            "hit": card["scenario"]["id"] == expect_id,
            "law": f"{q.get('law_name', '—')} {q.get('article', '')}".strip(),
            "law_source": q.get("source_site", "—"),
            "law_official": (q.get("source_url") or "").find("gov.cn") >= 0 or "12348" in (q.get("source_url") or ""),
            "art_ok": art_ok,
            "n_deadlines": len(card["deadlines"]),
            "n_calls": s["n_calls"],
            "n_raw": s["n_results_raw"],
            "n_ev": s["n_evidence"],
            "tier1": s["n_tier1"],
            "tier1_ratio": round(s["n_tier1"] / n * 100),
            "ms": wall_ms,
        })
        print(f"  ✓ {text} → {card['scenario']['id']} | {q.get('law_name','—')} {q.get('article','')} | 官方{s['n_tier1']}/{s['n_evidence']} | {wall_ms}ms")

    total = len(rows)
    report = {
        "time": time.strftime("%Y-%m-%d %H:%M:%S"),
        "n_cases": total,
        "scenario_hit": sum(r["hit"] for r in rows),
        "law_found": sum(1 for r in rows if r["law"] != "—"),
        "law_article_ok": sum(r["art_ok"] for r in rows if rows and any(r["expect"] != "general" for _ in [0])),
        "law_official": sum(1 for r in rows if r["law_official"]),
        "avg_tier1_ratio": round(sum(r["tier1_ratio"] for r in rows) / total),
        "avg_ms": round(sum(all_ms) / total),
        "max_ms": max(all_ms),
        "rows": rows,
    }
    # 期望条文的场景里，条文命中率
    scored = [r for r, (_, eid, arts) in zip(rows, CASES) if arts]
    report["law_article_hit"] = sum(r["art_ok"] for r in scored)
    report["law_article_total"] = len(scored)

    out = Path("output")
    out.mkdir(exist_ok=True)
    (out / "eval_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [
        f"# 维权行动卡 · 批量评测报告",
        f"",
        f"- 评测时间：{report['time']}",
        f"- 用例数：{total}（7 个内置场景 + 2 个自定义兜底）",
        f"- 场景识别：{report['scenario_hit']}/{total}",
        f"- 法条引用命中期望条文：{report['law_article_hit']}/{report['law_article_total']}（仅统计有期望条文的 7 例）",
        f"- 法条引用来自官方源：{report['law_official']}/{total}",
        f"- 官方来源占比（tier1，均值）：{report['avg_tier1_ratio']}%",
        f"- 端到端耗时：均值 {report['avg_ms']}ms，最慢 {report['max_ms']}ms",
        "",
        "| 纠纷输入 | 场景 | 法条引用 | 法条出处 | 官方占比 | 时效条数 | 耗时 |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append(
            f"| {r['input']} | {r['got']}{'✓' if r['hit'] else '✗→' + r['got']} "
            f"| {r['law']} | {r['law_source']} | {r['tier1_ratio']}% "
            f"| {r['n_deadlines']} | {r['ms']}ms |")
    (out / "eval_report.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"\n报告已写入 output/eval_report.md 与 eval_report.json")
    print(f"场景识别 {report['scenario_hit']}/{total} | 条文命中 {report['law_article_hit']}/{report['law_article_total']} "
          f"| 官方占比均值 {report['avg_tier1_ratio']}% | 均耗时 {report['avg_ms']}ms")


if __name__ == "__main__":
    main()
