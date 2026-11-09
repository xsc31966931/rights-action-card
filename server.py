# -*- coding: utf-8 -*-
"""维权行动卡 · Web 版（纯标准库，零依赖）

用法：
  python server.py            # http://127.0.0.1:8000
  python server.py 9000       # 指定端口

流程：浏览器输入纠纷描述 → 服务端跑检索流水线（约 2~3 秒）→ 直接渲染行动卡。
"""
import io
import sys
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

from wsa_client import load_api_key
from pipeline import run
from render import render  # 复用行动卡模板

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8000

ERROR_NO_KEY = """<meta charset="utf-8"><body style="font-family:sans-serif;padding:48px;text-align:center">
<h2>还没有配置 API KEY</h2>
<p>在首页「高级设置」里填入腾讯云搜索产品（wsa / SearchPro）的 API KEY，<br>
或在项目目录创建 .env 文件写入 WSA_API_KEY=sk-xxx</p>
<p><a href="/">← 返回</a></p></body>"""

HOME = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>维权行动卡 · 输入纠纷，生成行动方案</title>
<style>
  :root { --green:#0e5c3f; --green-2:#17966a; --gold:#f5b83d; --ink:#0b1f17; }
  * { margin:0; padding:0; box-sizing:border-box; }
  body {
    font-family:"PingFang SC","Microsoft YaHei",system-ui,sans-serif; color:var(--ink); min-height:100vh;
    background:
      radial-gradient(1100px 560px at 15% -10%, rgba(23,150,106,.14), transparent 60%),
      radial-gradient(900px 500px at 90% 8%, rgba(245,184,61,.12), transparent 55%),
      #f4f6f4;
    display:flex; align-items:center; justify-content:center; padding:32px 16px;
    -webkit-font-smoothing:antialiased;
  }
  .wrap { max-width:760px; width:100%; }
  .brand-row { display:flex; align-items:center; gap:12px; justify-content:center; margin-bottom:26px; }
  .logo {
    width:44px; height:44px; border-radius:13px; display:flex; align-items:center; justify-content:center;
    background:linear-gradient(135deg,var(--green-2),#0d8f60); font-size:23px;
    box-shadow:0 6px 18px rgba(14,92,63,.35);
  }
  .brand { font-size:13px; letter-spacing:4px; color:#4a5a52; font-weight:700; }
  h1 { text-align:center; font-size:38px; font-weight:800; letter-spacing:1px; margin-bottom:12px; }
  h1 .hl { background:linear-gradient(90deg,#0d8f60,#17966a); -webkit-background-clip:text; background-clip:text; color:transparent; }
  .sub { text-align:center; color:#66756d; font-size:15px; margin-bottom:34px; line-height:1.8; }
  .sub b { color:var(--green); }
  form {
    background:#fff; border-radius:22px; padding:26px;
    border:1px solid rgba(14,92,63,.08);
    box-shadow:0 1px 2px rgba(11,31,23,.04), 0 24px 64px -24px rgba(11,31,23,.22);
  }
  textarea {
    width:100%; border:1.5px solid #dfe7e2; border-radius:14px; padding:14px 16px;
    font-size:16px; font-family:inherit; resize:none; height:96px; outline:none; line-height:1.7;
    transition:border-color .15s, box-shadow .15s;
  }
  textarea:focus { border-color:var(--green-2); box-shadow:0 0 0 4px rgba(23,150,106,.12); }
  .chips { display:flex; gap:8px; flex-wrap:wrap; margin:14px 0 18px; }
  .chip {
    font-size:13px; color:#3d4a44; background:#f2f7f4; border:1px solid #e2ebe6;
    border-radius:999px; padding:7px 14px; cursor:pointer; transition:all .12s; user-select:none;
  }
  .chip:hover { background:#e6f5ee; border-color:#bfe3d2; color:var(--green); }
  button.go {
    width:100%; border:none; border-radius:14px; padding:15px; cursor:pointer;
    font-size:17px; font-weight:800; letter-spacing:2px; color:#fff;
    background:linear-gradient(135deg,#0e5c3f,#17966a);
    box-shadow:0 8px 24px -6px rgba(14,92,63,.5); transition:transform .12s, box-shadow .12s;
  }
  button.go:hover { transform:translateY(-1px); box-shadow:0 12px 28px -6px rgba(14,92,63,.55); }
  button.go:disabled { opacity:.6; cursor:wait; transform:none; }
  .note { text-align:center; font-size:12px; color:#9aa8a0; margin-top:18px; line-height:1.8; }
  details.adv { margin-top:14px; }
  details.adv summary {
    cursor:pointer; font-size:13px; color:#66756d; text-align:center; list-style:none;
  }
  details.adv summary:hover { color:var(--green); }
  details.adv .keyrow { display:flex; gap:8px; margin-top:12px; }
  details.adv input {
    flex:1; border:1.5px solid #dfe7e2; border-radius:12px; padding:11px 14px;
    font-size:13.5px; font-family:Consolas,monospace; outline:none;
  }
  details.adv input:focus { border-color:var(--green-2); box-shadow:0 0 0 4px rgba(23,150,106,.12); }
  details.adv .hint { font-size:12px; color:#9aa8a0; margin-top:8px; line-height:1.7; }
  details.adv .hint a { color:var(--green); }
  #status { display:none; text-align:center; margin-top:14px; font-size:13.5px; color:var(--green); }
  .spinner {
    display:inline-block; width:14px; height:14px; border:2px solid #bfe3d2; border-top-color:var(--green-2);
    border-radius:50%; animation:spin .7s linear infinite; vertical-align:-2px; margin-right:6px;
  }
  @keyframes spin { to { transform:rotate(360deg); } }
</style>
</head>
<body>
<div class="wrap">
  <div class="brand-row"><div class="logo">🛡️</div><div class="brand">维权行动卡 · RIGHTS ACTION CARD</div></div>
  <h1>遇到纠纷<span class="hl">，先拿一张行动卡</span></h1>
  <div class="sub">输入你的纠纷描述，程序调用<b>元宝搜索</b>检索官方权威来源，<br>
    自动整理成：法律依据 · 时效警告 · 行动清单 · 证据来源。</div>
  <form action="/card" method="post" onsubmit="wait()">
    <textarea id="q" name="q" placeholder="例：公司裁员没有给赔偿，说好的 N+1 也不给…"></textarea>
    <div class="chips">
      <span class="chip" onclick="fill(this)">租房押金不退</span>
      <span class="chip" onclick="fill(this)">网购到假货想退货退款</span>
      <span class="chip" onclick="fill(this)">公司拖欠我三个月工资了</span>
      <span class="chip" onclick="fill(this)">长期加班没有加班费</span>
      <span class="chip" onclick="fill(this)">外卖里吃出异物</span>
      <span class="chip" onclick="fill(this)">楼上漏水泡了我家天花板</span>
    </div>
    <button class="go" id="go" type="submit">生成我的维权行动卡</button>
    <details class="adv">
      <summary>高级设置：使用我自己的 API Key</summary>
      <div class="keyrow">
        <input type="password" name="k" id="k" placeholder="sk-…（腾讯云搜索 API KEY，仅本次会话使用）">
      </div>
      <div class="hint">不填则使用服务端已配置的 Key。自己部署时在上方填入
        <a href="https://console.cloud.tencent.com/" target="_blank">腾讯云搜索产品</a>
        的 KEY 即可立即使用；Key 只保存在你的浏览器里（localStorage），不会上传到任何第三方。</div>
    </details>
    <div id="status"><span class="spinner"></span>正在检索官方来源（法条 / 指南 / 时效 / 案例），约需 3 秒…</div>
  </form>
  <div class="note">检索结果均来自政府与法院等官方站点并附原文链接 · 每次调用有 RequestId 审计留档 · 不构成法律意见</div>
</div>
<script>
  var kInput = document.getElementById('k');
  kInput.value = localStorage.getItem('wsa_key') || '';
  kInput.addEventListener('change', function() {
    localStorage.setItem('wsa_key', kInput.value.trim());
  });
  function fill(el) {
    document.getElementById('q').value = el.textContent;
  }
  function wait() {
    var q = document.getElementById('q').value.trim();
    if (!q) { alert('先描述一下你的纠纷'); return false; }
    var b = document.getElementById('go');
    b.disabled = true; b.textContent = '检索中…';
    document.getElementById('status').style.display = 'block';
  }
</script>
</body>
</html>"""


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="text/html; charset=utf-8"):
        data = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        self._send(200, HOME)

    def do_POST(self):
        if self.path != "/card":
            self._send(404, "<h1>404</h1>")
            return
        n = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(n)
        try:
            body = raw.decode("utf-8")
        except UnicodeDecodeError:  # 兼容部分客户端的 GBK 编码
            body = raw.decode("gbk", errors="replace")
        form = parse_qs(body)
        q = form.get("q", [""])[0].strip()
        if not q:
            self._send(400, "<h1>请输入纠纷描述</h1>")
            return
        # 前端传入的 Key 优先（开源部署场景），否则用服务端 .env 配置
        user_key = form.get("k", [""])[0].strip()
        key = user_key or API_KEY
        if not key:
            self._send(400, ERROR_NO_KEY)
            return
        try:
            card = run(q, key)
            body = render(card, web=True)
        except Exception as e:  # 出错也给出可读页面
            body = (f'<meta charset="utf-8"><body style="font-family:sans-serif;padding:48px;'
                    f'text-align:center;color:#8c2f14"><h2>生成失败：{escape(str(e))}</h2>'
                    f'<p>Key 无效或额度不足时请检查 API KEY 配置</p>'
                    f'<p><a href="/">← 返回重试</a></p></body>')
        self._send(200, body)

    def log_message(self, fmt, *args):
        print(f"[web] {args[0]} {args[1]} {args[2]}")


if __name__ == "__main__":
    API_KEY = load_api_key()
    print(f"维权行动卡 Web 版已启动：http://127.0.0.1:{PORT}")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
