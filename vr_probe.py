# -*- coding: utf-8 -*-
"""VR卡覆盖探针：验证标准版模式下各类 query 的 VR 命中情况

测试设计：
  A组(对照)：已知有VR卡的 query —— 天气、股价（验证VR机制本身）
  B组(选题)：法律维权类 query × Mode=0/1/2 —— 政策法规VR卡在标准版是否覆盖
  C组(参数)：Industry=gov/news 过滤效果
输出：coverage_report.json + 控制台摘要
"""
import json
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

from wsa_client import load_api_key, search, parse_pages

CASES = [
    # (组别, 标签, query, params)
    ("A对照", "天气VR",       "北京天气",            {"Mode": 1}),
    ("A对照", "股价VR",       "腾讯股价",            {"Mode": 1}),
    ("B选题", "法条-混合",    "劳动合同法 经济补偿 N", {"Mode": 2}),
    ("B选题", "法条-纯VR",    "劳动合同法 经济补偿 N", {"Mode": 1}),
    ("B选题", "仲裁时效-混合", "劳动仲裁 时效",        {"Mode": 2}),
    ("B选题", "押金-混合",    "租房押金 不退 法律",    {"Mode": 2}),
    ("B选题", "裁员-混合",    "裁员 赔偿 2N N+1",     {"Mode": 2}),
    ("B选题", "假货-混合",    "网购假货 退一赔三",     {"Mode": 2}),
    ("C参数", "gov过滤",      "劳动仲裁 时效",        {"Mode": 0, "Industry": "gov", "Cnt": 20}),
    ("C参数", "news过滤",     "裁员 赔偿",            {"Mode": 0, "Industry": "news", "Cnt": 20}),
]


def summarize(r: dict) -> dict:
    resp = r.get("body", {}).get("Response", {})
    pages = parse_pages(r.get("body", {}))
    vr_pages = [p for p in pages if p.get("vr")]
    return {
        "http": r["http_status"],
        "elapsed_ms": r["elapsed_ms"],
        "n_results": len(pages),
        "n_vr": len(vr_pages),
        "vr_categories": sorted({p.get("vr_category", "?") for p in vr_pages}),
        "vrids": sorted({str(p.get("vrid", "?")) for p in vr_pages}),
        "domains": sorted({p.get("url", "").split("/")[2] if "://" in p.get("url", "") else "?" for p in pages})[:6],
        "has_date": sum(1 for p in pages if p.get("date")),
        "has_score": sum(1 for p in pages if "score" in p),
        "request_id": resp.get("RequestId"),
        "error": r["body"].get("Response", {}).get("Error") or r["body"].get("Error"),
    }


def main():
    key = load_api_key()
    report = []
    for group, label, query, params in CASES:
        r = search(query, key, **params)
        s = summarize(r)
        row = {"group": group, "label": label, "query": query, "params": params, **s}
        report.append(row)
        flag = "VR!" if s["n_vr"] else "   "
        print(f"[{group}] {label:<10} {flag} HTTP {s['http']}  {s['elapsed_ms']:>5}ms  "
              f"结果{s['n_results']:>2}  VR{s['n_vr']:>2}  "
              f"类别{s['vr_categories'] if s['n_vr'] else ''}")
        if s["error"]:
            print(f"    错误: {s['error']}")

    with open("coverage_report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print("\n完整报告已写入 coverage_report.json")

    # 打印一条VR样例和一条gov样例，供人工检查字段结构
    print("\n--- 样例检查 ---")
    for row in report:
        if row["n_vr"]:
            r = search(row["query"], key, **row["params"])
            vr = [p for p in parse_pages(r["body"]) if p.get("vr")][0]
            print(f"\nVR样例({row['label']}): {json.dumps(vr, ensure_ascii=False)[:400]}")
            break
    for row in report:
        if "gov" in row["label"]:
            r = search(row["query"], key, **row["params"])
            pages = parse_pages(r["body"])
            if pages:
                print(f"\ngov样例: {pages[0].get('site')} | {pages[0].get('url')[:80]}")
            break


if __name__ == "__main__":
    main()
