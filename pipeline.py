# -*- coding: utf-8 -*-
"""维权检索流水线：场景匹配 → 多路搜索 → 去重 → 来源分级 → 法条/时效提取

输出 card_data dict（供 render.py 渲染）与 audit（调用审计，写 JSON 存档）。
判断全部由代码规则给出，同样的输入跑两次结果一致（可复现）。
"""
import json
import re
import time
import uuid
from datetime import datetime
from urllib.parse import urlsplit

from wsa_client import load_api_key, search, parse_pages
from scenarios import match_scenario, SCENARIOS

# ---------- 来源分级 ----------

TIER1_SUFFIXES = ("gov.cn",)          # 党政机关、法院、12348 法网
TIER2_SITES = {"腾讯网", "光明网", "央视网", "人民网", "新华网", "澎湃新闻",
               "中国青年网", "中国新闻网", "工人日报", "法治日报"}


def classify(url: str, site: str) -> int:
    host = urlsplit(url).netloc.lower()
    if host.endswith(TIER1_SUFFIXES):
        return 1
    if site in TIER2_SITES:
        return 2
    return 3


def tier_label(tier: int) -> str:
    return {1: "官方原文", 2: "权威媒体", 3: "其他来源"}[tier]


# ---------- 去重 ----------

def norm_url(u: str) -> str:
    s = urlsplit(u)
    return f"{s.netloc.lower()}{s.path.rstrip('/')}"


def dedup(items: list) -> list:
    seen, out = set(), []
    for it in items:
        key = norm_url(it["url"]) if it["url"] else it["title"]
        if key in seen:
            continue
        seen.add(key)
        out.append(it)
    return out


# ---------- 法条与时效提取 ----------

ARTICLE_RE = re.compile(r"第[一二三四五六七八九十百零]+条")
LAWNAME_RE = re.compile(r"《([^》]{2,20}法|[^》]{2,20}条例)》")
DEADLINE_RE = re.compile(
    r"[^。；;\n]*?(仲裁时效|诉讼时效|时效期间|时效)[^。；;\n]{0,40}?[一二三1-3]{1,2}\s*(?:年|日|天)[^。；;\n]*")


def extract_law_quote(pages: list, law_hints: list, focus_words=None,
                      prefer_articles=None):
    """从官方结果里挑与场景最相关的法条引用。

    两级策略：
      1) 优先在官方摘录里找场景白名单条文（如裁员场景的"第四十六条"），
         直接锁定条文定义位置，避免被段落里的交叉引用带偏；
      2) 白名单未命中时，扫描所有"第X条"，过滤"依照本法第X条"式转述，
         取其后 120 字内与场景关键词重合最多的那一条。
    """
    focus = list(focus_words or ["补偿", "赔偿", "责任", "时效"])
    prefer = list(prefer_articles or [])
    best = None  # (hit_score, page, article_str, quote_text)
    prefer_hit = None
    for p in pages:
        text = (p.get("passage") or "")
        full = text + (p.get("title") or "")
        if not any(h in full for h in law_hints):
            continue
        for m in ARTICLE_RE.finditer(text):
            # 过滤交叉引用："依照本法第X条"是转述，不是条文定义位置
            prefix = text[max(0, m.start() - 6):m.start()]
            if "本法" in prefix:
                continue
            window = text[m.start():m.start() + 120]
            if prefer and m.group(0) in prefer and prefer_hit is None:
                prefer_hit = (p, m.group(0), text[m.start():m.start() + 220])
            score = sum(window.count(w) for w in focus)
            if best is None or score > best[0]:
                best = (score, p, m.group(0), text[m.start():m.start() + 220])
    if prefer_hit:
        p, art, quote = prefer_hit
        pos = (p.get("passage") or "").find(art)
        result = {"relevance": 10}
    elif best:
        score, p, art, quote = best
        pos = (p.get("passage") or "").find(art)
        result = {"relevance": score}
    else:
        return None
    passage = p.get("passage") or ""
    # 法名取条文位置前面最近的《X法》——避免从后文捞到别的法律张冠李戴
    before = passage[:pos] if pos >= 0 else passage
    names = LAWNAME_RE.findall(before)
    m = LAWNAME_RE.search((passage + (p.get("title") or "")) if not names else before)
    result.update({
        "law_name": (f"《{names[-1]}》" if names else
                     (m.group(0) if m else
                      (law_hints[0] if law_hints and len(law_hints[0]) > 2 else "相关法律"))),
        "article": art,
        "quote": quote.strip(),
        "source_url": p.get("url"),
        "source_site": p.get("site"),
        "date": p.get("date"),
    })
    return result


def extract_deadlines(pages: list) -> list:
    """从所有摘录里捞时效警告句，按"时效"周边归一化片段去重后返回。"""
    found, out = set(), []
    for p in pages:
        for m in DEADLINE_RE.finditer(p.get("passage") or ""):
            sent = m.group(0).strip()
            if not (8 < len(sent) < 120):
                continue
            # 去重键：取"时效…X年/月/日"核心片段，同一规则的不同转述视为重复
            norm = re.sub("[《》“”'‘’，。：:；;？！?!、\\s]", "", sent)
            core = re.search(r"时效[^，。；]{0,10}?[一二三1-3][年月日]", norm)
            key = core.group(0) if core else norm[:20]
            if key not in found:
                found.add(key)
                out.append({"text": sent, "url": p.get("url"), "site": p.get("site")})
    return out[:3]


# ---------- 主流程 ----------

def run(text: str, api_key: str) -> dict:
    t0 = time.time()
    scenario = match_scenario(text)
    audit = {
        "run_id": str(uuid.uuid4()),
        "time": datetime.now().isoformat(timespec="seconds"),
        "input": text,
        "scenario": scenario["id"],
        "calls": [],
    }

    groups = {}   # group -> pages
    for group, query, params in scenario["queries"]:
        r = search(query, api_key, **params)
        pages = parse_pages(r["body"]) if r["http_status"] == 200 else []
        groups.setdefault(group, []).extend(pages)
        err = (r["body"].get("Response") or {}).get("Error") or r["body"].get("Error")
        audit["calls"].append({
            "query": query, "params": params, "group": group,
            "http": r["http_status"], "n_results": len(pages),
            "elapsed_ms": r["elapsed_ms"],
            "request_id": (r["body"].get("Response") or {}).get("RequestId"),
            "error": err,
        })

    # 汇总去重 + 分级
    items = dedup(groups.get("law", []) + groups.get("guide", []) +
                  groups.get("deadline", []) + groups.get("case", []))
    for it in items:
        it["tier"] = classify(it.get("url", ""), it.get("site", ""))
    items.sort(key=lambda x: (x["tier"], -(x.get("score") or 0)))

    law_quote = extract_law_quote(
        groups.get("law", []), scenario["law_hint"],
        focus_words=scenario["keywords"][:6],
        prefer_articles=scenario.get("prefer_articles"))
    deadlines = extract_deadlines(groups.get("deadline", []) + groups.get("law", []))

    card = {
        "scenario": scenario,
        "input": text,
        "generated_at": audit["time"],
        "law_quote": law_quote,
        "deadlines": deadlines,
        "actions": scenario["actions"],
        "evidence": [
            {**it, "tier_label": tier_label(it["tier"])}
            for it in items[:18]
        ],
        "stats": {
            "n_calls": len(audit["calls"]),
            "n_results_raw": sum(c["n_results"] for c in audit["calls"]),
            "n_evidence": len(items),
            "n_tier1": sum(1 for it in items if it["tier"] == 1),
            "total_ms": int((time.time() - t0) * 1000),
        },
        "audit": audit,
    }
    return card


if __name__ == "__main__":
    import sys, io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
    key = load_api_key()
    text = sys.argv[1] if len(sys.argv) > 1 else "公司裁员没有给赔偿，说好的N+1也不给"
    card = run(text, key)
    s = card["stats"]
    print(f"场景: {card['scenario']['name']}")
    print(f"调用 {s['n_calls']} 次 | 原始结果 {s['n_results_raw']} 条 | 去重后证据 {s['n_evidence']} 条（官方 {s['n_tier1']}）| 总耗时 {s['total_ms']}ms")
    if card["law_quote"]:
        q = card["law_quote"]
        print(f"法条: {q['law_name']} {q['article']}  ← {q['source_site']}")
    for d in card["deadlines"]:
        print(f"时效: {d['text'][:60]}")
    with open("output/last_card.json", "w", encoding="utf-8") as f:
        json.dump(card, f, ensure_ascii=False, indent=2)
    with open("output/audit.json", "w", encoding="utf-8") as f:
        json.dump(card["audit"], f, ensure_ascii=False, indent=2)
    print("已写入 output/last_card.json 与 output/audit.json")
