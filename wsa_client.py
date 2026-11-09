# -*- coding: utf-8 -*-
"""元宝搜索 API 客户端 —— 服务 API KEY 方式（Bearer 鉴权）

接口：POST https://api.wsa.cloud.tencent.com/SearchPro
鉴权：Authorization: Bearer <API KEY>
入参：{"Query": "...", "Mode": 0/1/2, ...}（Query 必填，其余选填）
出参：{"Response": {"Pages": ["{...}", ...], "Query": "...", "RequestId": "...", "Version": "..."}}
"""
import json
import time
import os
from pathlib import Path

import requests

API_URL = "https://api.wsa.cloud.tencent.com/SearchPro"


def load_api_key(env_path: str = None) -> str:
    """从 .env 文件读取 API KEY，优先读环境变量。"""
    key = os.environ.get("WSA_API_KEY")
    if key:
        return key.strip()
    if env_path is None:
        env_path = Path(__file__).parent / ".env"
    for line in Path(env_path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.startswith("WSA_API_KEY="):
            return line.split("=", 1)[1].strip()
    raise RuntimeError("未找到 WSA_API_KEY，请检查 .env 文件或环境变量")


def search(query: str, api_key: str, **params) -> dict:
    """调用元宝搜索，返回解析后的完整响应 dict，附带耗时信息。"""
    body = {"Query": query}
    body.update(params)
    t0 = time.time()
    resp = requests.post(
        API_URL,
        json=body,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        timeout=30,
    )
    elapsed = int((time.time() - t0) * 1000)
    result = {
        "http_status": resp.status_code,
        "elapsed_ms": elapsed,
        "query": query,
        "params": params,
    }
    try:
        result["body"] = resp.json()
    except ValueError:
        result["body"] = {"raw": resp.text[:500]}
    return result


def parse_pages(body: dict) -> list:
    """把 Pages 里的序列化 JSON 字符串解析成 dict 列表。"""
    pages = body.get("Response", {}).get("Pages", [])
    out = []
    for p in pages:
        if isinstance(p, str):
            try:
                out.append(json.loads(p))
            except json.JSONDecodeError:
                out.append({"_unparsed": p[:200]})
        else:
            out.append(p)
    return out


if __name__ == "__main__":
    key = load_api_key()
    r = search("劳动合同 解除 经济补偿", key, Mode=0, Cnt=10)
    print(f"HTTP {r['http_status']}  耗时 {r['elapsed_ms']}ms")
    if r["http_status"] == 200:
        resp = r["body"].get("Response", {})
        pages = parse_pages(r["body"])
        print(f"Version={resp.get('Version')}  RequestId={resp.get('RequestId')}  结果数={len(pages)}")
        for i, p in enumerate(pages[:3], 1):
            print(f"\n[{i}] {p.get('title')}")
            print(f"    {p.get('url')}")
            print(f"    日期: {p.get('date')}  来源: {p.get('site')}")
    else:
        print(json.dumps(r["body"], ensure_ascii=False, indent=2)[:800])
