# -*- coding: utf-8 -*-
"""维权行动卡 · 命令行入口

用法：
  python main.py "公司裁员没有给赔偿"          # 自动匹配场景并生成行动卡
  python main.py "押金不退" --open            # 生成后自动用浏览器打开
"""
import sys
import io
import webbrowser
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

from wsa_client import load_api_key
from pipeline import run
from render import render_to_file


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    open_after = "--open" in sys.argv
    if not args:
        print('用法: python main.py "描述你的纠纷" [--open]')
        sys.exit(1)
    text = " ".join(args)
    key = load_api_key()

    print(f"输入: {text}")
    card = run(text, key)
    s = card["stats"]
    print(f"场景: {card['scenario']['name']}")
    print(f"检索 {s['n_calls']} 次 | 原始 {s['n_results_raw']} 条 | 证据 {s['n_evidence']} 条（官方 {s['n_tier1']}）| {s['total_ms']}ms")
    if card["law_quote"]:
        q = card["law_quote"]
        print(f"法条: {q['law_name']} {q['article']}  ← {q['source_site']}")

    out = render_to_file(card)
    Path("output").mkdir(exist_ok=True)
    Path("output/last_card.json").write_text(
        __import__("json").dumps(card, ensure_ascii=False, indent=2),
        encoding="utf-8")
    Path("output/audit.json").write_text(
        __import__("json").dumps(card["audit"], ensure_ascii=False, indent=2),
        encoding="utf-8")
    print(f"行动卡: {Path(out).resolve()}")
    print(f"审计  : {Path('output/audit.json').resolve()}")
    if open_after:
        webbrowser.open(Path(out).resolve().as_uri())


if __name__ == "__main__":
    main()
