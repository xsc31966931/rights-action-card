# -*- coding: utf-8 -*-
"""把 card_data 渲染成单文件 HTML 行动卡（内联 CSS + 原生 JS，无外部依赖）。

视觉方向：现代产品官网风——极光渐变头部、玻璃拟态、渐变时间轴、可交互进度条。
"""
from string import Template
from pathlib import Path

HTML = Template("""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>维权行动卡 · $scenario_name</title>
<style>
  :root {
    --ink: #0b1f17;
    --ink-2: #3d4a44;
    --ink-3: #7c8a83;
    --green: #0e5c3f;
    --green-2: #17966a;
    --mint: #e6f5ee;
    --gold: #f5b83d;
    --red: #e5484d;
    --red-bg: #fff0ef;
    --line: #e8ece9;
    --radius: 24px;
  }
  * { margin:0; padding:0; box-sizing:border-box; }
  body {
    font-family:"PingFang SC","Microsoft YaHei","HarmonyOS Sans",system-ui,sans-serif;
    background:
      radial-gradient(900px 480px at 12% -8%, rgba(23,150,106,.10), transparent 60%),
      radial-gradient(800px 420px at 96% 4%, rgba(245,184,61,.10), transparent 55%),
      #f4f6f4;
    color:var(--ink);
    padding:40px 16px 56px;
    -webkit-font-smoothing:antialiased;
  }
  .card {
    max-width:880px; margin:0 auto; background:#fff; border-radius:var(--radius);
    overflow:hidden; border:1px solid rgba(14,92,63,.08);
    box-shadow:0 1px 2px rgba(11,31,23,.04), 0 24px 64px -24px rgba(11,31,23,.18);
  }

  /* ---------- 头部：极光渐变 ---------- */
  .head {
    position:relative; overflow:hidden; color:#fff;
    background:linear-gradient(140deg, #07281d 0%, #0e5c3f 55%, #14664a 100%);
    padding:40px 44px 34px;
  }
  .head::before, .head::after {
    content:""; position:absolute; border-radius:50%; filter:blur(70px); pointer-events:none;
  }
  .head::before { width:420px; height:420px; right:-120px; top:-180px; background:rgba(23,150,106,.55); }
  .head::after  { width:320px; height:320px; right:120px; bottom:-200px; background:rgba(245,184,61,.28); }
  .head .inner { position:relative; z-index:1; }
  .brand-row { display:flex; align-items:center; gap:10px; }
  .logo {
    width:34px; height:34px; border-radius:10px; display:flex; align-items:center; justify-content:center;
    background:linear-gradient(135deg, var(--green-2), #0d8f60); font-size:18px;
    box-shadow:0 4px 14px rgba(0,0,0,.25);
  }
  .brand { font-size:12px; letter-spacing:3px; opacity:.72; font-weight:600; }
  .head h1 { font-size:32px; font-weight:800; letter-spacing:.5px; margin:18px 0 14px; }
  .head h1 .hl { background:linear-gradient(90deg,#ffd66e,#f5b83d); -webkit-background-clip:text; background-clip:text; color:transparent; }
  .input-bubble {
    display:inline-flex; align-items:center; gap:8px;
    background:rgba(255,255,255,.10); border:1px solid rgba(255,255,255,.16);
    backdrop-filter:blur(8px); border-radius:999px; padding:8px 16px;
    font-size:13.5px; color:rgba(255,255,255,.95); max-width:100%;
  }
  .input-bubble .q { opacity:.55; }
  .head .meta { font-size:12px; color:rgba(255,255,255,.5); margin-top:16px; }
  .head .meta b { color:var(--gold); font-weight:700; }

  /* ---------- 通用 section ---------- */
  .section { padding:30px 44px 6px; }
  .sec-title { display:flex; align-items:baseline; gap:10px; margin-bottom:16px; }
  .sec-title .no {
    font-size:12px; font-weight:800; color:var(--green-2);
    border:1.5px solid rgba(23,150,106,.35); border-radius:999px; padding:2px 10px; letter-spacing:1px;
  }
  .sec-title .txt { font-size:17px; font-weight:800; letter-spacing:.3px; }
  .sec-title .sub { font-size:12.5px; color:var(--ink-3); }

  /* ---------- 法条卡 ---------- */
  .lawbox {
    position:relative; border-radius:18px; padding:22px 26px; overflow:hidden;
    background:linear-gradient(135deg, #f2faf6 0%, #eaf6f0 100%);
    border:1px solid #d9ece2;
  }
  .lawbox::before { content:""; position:absolute; left:0; top:0; bottom:0; width:5px;
    background:linear-gradient(180deg, var(--green-2), var(--green)); }
  .law-tags { display:flex; align-items:center; gap:10px; flex-wrap:wrap; margin-bottom:10px; }
  .law-name { font-size:17px; font-weight:800; color:var(--green); }
  .law-art {
    font-size:12.5px; font-weight:700; color:#0d8f60; background:#fff;
    border:1px solid #bfe3d2; border-radius:999px; padding:3px 12px;
    box-shadow:0 1px 4px rgba(14,92,63,.08);
  }
  .law-quote { font-size:14.5px; line-height:1.9; color:var(--ink-2); }
  .law-src { font-size:12px; color:var(--ink-3); margin-top:12px; display:flex; align-items:center; gap:6px; }
  .law-src a { color:var(--green); text-decoration:none; font-weight:600; }
  .law-src a:hover { text-decoration:underline; }

  /* ---------- 时效 Alert ---------- */
  .alert {
    display:flex; gap:14px; border-radius:18px; padding:18px 24px;
    background:linear-gradient(135deg, #fff4f0, #ffefec);
    border:1px solid #ffd9cf;
  }
  .alert .icon {
    flex:none; width:38px; height:38px; border-radius:12px; display:flex; align-items:center; justify-content:center;
    background:linear-gradient(135deg,#ff7a59,var(--red)); font-size:18px;
    box-shadow:0 4px 12px rgba(229,72,77,.35);
  }
  .alert .body { flex:1; }
  .alert .body p { font-size:14px; line-height:1.75; color:#8c2f14; margin:3px 0; }
  .alert .body p b { color:#c03630; }
  .alert .src { font-size:12px; color:#c9907e; margin-left:6px; white-space:nowrap; }
  .alert .src a { color:#c9907e; text-decoration:none; }
  .alert .src a:hover { text-decoration:underline; }

  /* ---------- 行动清单：渐变时间轴 + 进度 ---------- */
  .progress-row { display:flex; align-items:center; gap:12px; margin-bottom:18px; }
  .progress-track { flex:1; height:8px; background:#eef2ef; border-radius:999px; overflow:hidden; }
  .progress-fill {
    height:100%; width:0%; border-radius:999px; transition:width .35s ease;
    background:linear-gradient(90deg, var(--green-2), #0d8f60);
  }
  .progress-label { font-size:12.5px; font-weight:700; color:var(--green); white-space:nowrap; }
  .timeline { position:relative; margin-left:8px; padding-left:0; }
  .tl-item {
    position:relative; display:flex; align-items:flex-start; gap:14px;
    padding:12px 14px 12px 0; border-radius:14px; transition:background .15s;
  }
  .tl-item:hover { background:#f7faf8; }
  .tl-dot {
    flex:none; position:relative; z-index:1;
    width:30px; height:30px; border-radius:50%;
    display:flex; align-items:center; justify-content:center;
    font-size:13px; font-weight:800; color:var(--green);
    background:#fff; border:2px solid #bfe3d2;
    box-shadow:0 2px 8px rgba(14,92,63,.10);
    margin-left:1px;
  }
  .timeline { position:relative; }
  .timeline::before {
    content:""; position:absolute; left:15px; top:20px; bottom:20px; width:2px;
    background:linear-gradient(180deg, #bfe3d2, #e6f5ee);
  }
  .tl-item .txt { flex:1; font-size:15px; line-height:1.75; color:var(--ink-2); padding-top:3px; }
  .tl-item b { color:var(--ink); font-weight:700; }
  .tl-item input[type=checkbox] {
    flex:none; width:19px; height:19px; margin-top:6px;
    accent-color:var(--green-2); cursor:pointer;
  }
  .tl-item.done .txt { color:#a7b3ac; text-decoration:line-through; text-decoration-color:#c4d2ca; }

  /* ---------- 证据列表 ---------- */
  .ev {
    padding:14px 2px; border-bottom:1px solid var(--line); font-size:14px;
    border-radius:10px; transition:background .12s;
  }
  .ev:hover { background:#fafcfb; }
  .ev:last-child { border-bottom:none; }
  .ev .row1 { display:flex; align-items:flex-start; gap:10px; }
  .ev .tag {
    flex:none; display:inline-flex; align-items:center; gap:4px;
    font-size:11px; font-weight:700; border-radius:6px; padding:2.5px 8px; margin-top:1px;
  }
  .tag.b1 { background:var(--mint); color:var(--green); }
  .tag.b2 { background:#edf1ff; color:#3b5bdb; }
  .tag.b3 { background:#f3f4f4; color:#8a949e; }
  .ev .t { font-weight:600; line-height:1.55; }
  .ev .t a { color:var(--ink); text-decoration:none; }
  .ev .t a:hover { color:var(--green-2); }
  .ev .m { font-size:12px; color:var(--ink-3); margin:5px 0 0 0; }
  .ev .p {
    font-size:13px; color:#5c6862; margin-top:6px; line-height:1.65;
    display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; overflow:hidden;
  }
  .ev.extra { display:none; }
  .card.show-all .ev.extra { display:block; }
  .expand-btn {
    display:flex; align-items:center; justify-content:center; gap:6px;
    width:100%; margin:14px 0 0; padding:11px 0;
    background:#fff; color:var(--green); border:1.5px solid #cfe6da; border-radius:12px;
    font-size:13.5px; font-weight:700; cursor:pointer; transition:all .15s;
  }
  .expand-btn:hover { background:var(--mint); border-color:#9fd4bb; }

  /* ---------- 底部统计 ---------- */
  .foot { padding:30px 44px 36px; }
  .stats { display:grid; grid-template-columns:repeat(5,1fr); gap:12px; }
  .st {
    background:linear-gradient(160deg, #fbfdfc, #f2f7f4);
    border:1px solid var(--line); border-radius:16px; padding:14px 14px 12px;
  }
  .st .n { font-size:22px; font-weight:800; color:var(--green); letter-spacing:-.5px; }
  .st .n .u { font-size:11.5px; font-weight:500; color:var(--ink-3); margin-left:2px; letter-spacing:0; }
  .st .l { font-size:11.5px; color:var(--ink-3); margin-top:3px; }
  .colophon { font-size:12px; color:#9aa8a0; line-height:1.9; margin-top:18px; }

  @media (max-width:640px) {
    .head { padding:28px 22px; } .section { padding:22px 22px 4px; }
    .foot { padding:22px 22px 28px; }
    .stats { grid-template-columns:repeat(2,1fr); }
    .head h1 { font-size:24px; }
  }

  /* ---------- 调用审计 ---------- */
  details.audit { margin-top:16px; border:1px solid var(--line); border-radius:14px; overflow:hidden; }
  details.audit summary {
    cursor:pointer; padding:12px 18px; font-size:13px; font-weight:700; color:var(--green);
    background:#f7faf8; list-style:none; display:flex; align-items:center; gap:8px;
  }
  details.audit summary::before { content:"▸"; transition:transform .15s; color:var(--ink-3); }
  details.audit[open] summary::before { transform:rotate(90deg); }
  details.audit table { width:100%; border-collapse:collapse; font-size:12px; }
  details.audit th { text-align:left; padding:8px 14px; background:#fbfdfc; color:var(--ink-3); font-weight:600; }
  details.audit td { padding:8px 14px; border-top:1px solid var(--line); color:var(--ink-2); }
  details.audit td code { font-family:Consolas,monospace; font-size:11px; color:var(--green); }

  /* ---------- 悬浮操作条 ---------- */
  .fab {
    position:fixed; right:22px; bottom:22px; display:flex; gap:8px; z-index:9;
  }
  .fab a, .fab button {
    border:none; cursor:pointer; text-decoration:none;
    background:#fff; color:var(--green); font-size:13px; font-weight:700;
    border:1px solid #cfe6da; border-radius:999px; padding:10px 18px;
    box-shadow:0 6px 20px -6px rgba(11,31,23,.25); transition:all .15s;
  }
  .fab a:hover, .fab button:hover { background:var(--mint); border-color:#9fd4bb; }

  @media print {
    .fab, .expand-btn, details.audit summary { display:none !important; }
    body { background:#fff; padding:0; }
    .card { box-shadow:none; border:none; max-width:100%; }
    details.audit { display:none; }
  }
</style>
</head>
<body>
<div class="card" id="card">

  <div class="head">
    <div class="inner">
      <div class="brand-row">
        <div class="logo">🛡️</div>
        <div class="brand">维权行动卡 · RIGHTS ACTION CARD</div>
      </div>
      <h1>$scenario_name<span class="hl">，照着做就行</span></h1>
      <div class="input-bubble"><span class="q">“</span>$input<span class="q">”</span></div>
      <div class="meta">生成于 $generated_at ｜ <b>$n_calls</b> 次官方源检索 · 总耗时 $total_ms ms</div>
    </div>
  </div>

  <div class="section">
    <div class="sec-title"><span class="no">01</span><span class="txt">法律依据</span><span class="sub">检索到的官方原文</span></div>
    $law_section
  </div>

  <div class="section">
    <div class="sec-title"><span class="no">02</span><span class="txt">时效警告</span><span class="sub">过期即失权，先看这个</span></div>
    $deadline_section
  </div>

  <div class="section">
    <div class="sec-title"><span class="no">03</span><span class="txt">行动清单</span><span class="sub">按顺序做，做完勾掉</span></div>
    <div class="progress-row">
      <div class="progress-track"><div class="progress-fill" id="pfill"></div></div>
      <div class="progress-label" id="plabel">0 / $n_actions</div>
    </div>
    <div class="timeline">$actions_html</div>
  </div>

  <div class="section" style="padding-bottom:30px">
    <div class="sec-title"><span class="no">04</span><span class="txt">证据来源</span><span class="sub">$n_evidence 条 · 官方 $n_tier1 条</span></div>
    $evidence_html
    $expand_btn
  </div>

  <div class="foot">
    <div class="stats">
      <div class="st"><div class="n">🔍 $n_calls<span class="u">次</span></div><div class="l">官方源检索</div></div>
      <div class="st"><div class="n">$n_results_raw<span class="u">条</span></div><div class="l">原始结果</div></div>
      <div class="st"><div class="n">$n_evidence<span class="u">条</span></div><div class="l">去重证据</div></div>
      <div class="st"><div class="n">$n_tier1<span class="u">条</span></div><div class="l">官方来源</div></div>
      <div class="st"><div class="n">$total_ms<span class="u">ms</span></div><div class="l">端到端耗时</div></div>
    </div>
    $audit_section
    <div class="colophon">
      本卡由程序根据元宝搜索（腾讯云 SearchPro）返回的公开检索结果自动生成，行动清单为通用步骤参考，不构成法律意见；
      引用内容请点击链接查看官方原文。每次检索调用的 RequestId、参数与耗时已审计留档，可回放复查。
    </div>
  </div>
</div>
$fab_html

<script>
  var boxes = document.querySelectorAll('.tl-item input[type=checkbox]');
  var total = boxes.length, pfill = document.getElementById('pfill'), plabel = document.getElementById('plabel');
  boxes.forEach(function(b) {
    b.addEventListener('change', function() {
      b.closest('.tl-item').classList.toggle('done', b.checked);
      var done = document.querySelectorAll('.tl-item input:checked').length;
      pfill.style.width = (done / total * 100) + '%';
      plabel.textContent = done + ' / ' + total;
    });
  });
  function toggleAll(btn) {
    var show = document.getElementById('card').classList.toggle('show-all');
    btn.innerHTML = show ? '收起 ↑' : '展开其余 ' + btn.dataset.n + ' 条 ↓';
  }
</script>
</body>
</html>""")


def esc(s):
    import html
    return html.escape(str(s or ""))


def render(card: dict, web: bool = False) -> str:
    # ---- 法条区 ----
    q = card.get("law_quote")
    if q:
        law_section = (
            '<div class="lawbox">'
            '<div class="law-tags"><span class="law-name">📖 ' + esc(q["law_name"]) + '</span>'
            f'<span class="law-art">{esc(q["article"])}</span></div>'
            f'<div class="law-quote">{esc(q["quote"])}</div>'
            f'<div class="law-src">官方出处：<a href="{esc(q["source_url"])}" target="_blank">{esc(q["source_site"])} ↗</a>'
            f' · 发布时间 {esc((q["date"] or "")[:10])}</div>'
            '</div>')
    else:
        law_section = ('<p style="color:#7c8a83;font-size:14px">本次检索未在官方结果中定位到直接法条引用，'
                       '请以证据来源中官方链接原文为准。</p>')

    # ---- 时效区：单条 Alert ----
    ds = card.get("deadlines") or []
    if ds:
        items = "".join(
            f'<p>⏳ <b>时效红线</b>　{esc(d["text"])}'
            f'<span class="src"><a href="{esc(d["url"])}" target="_blank">{esc(d["site"])} ↗</a></span></p>'
            for d in ds)
        deadline_section = '<div class="alert"><div class="icon">⏰</div><div class="body">' + items + '</div></div>'
    else:
        deadline_section = '<p style="color:#7c8a83;font-size:14px">未检索到明确时效条款，建议在官方原文中进一步确认。</p>'

    # ---- 行动清单：渐变时间轴 ----
    def action_li(a, idx):
        if "：" in a:
            verb, rest = a.split("：", 1)
            inner = f'<b>{esc(verb)}：</b>{esc(rest)}'
        else:
            inner = esc(a)
        return (f'<div class="tl-item"><div class="tl-dot">{idx + 1}</div>'
                f'<div class="txt">{inner}</div>'
                f'<input type="checkbox" id="act{idx}">'
                f'<label for="act{idx}" style="position:absolute;inset:0;cursor:pointer"></label></div>')

    n_actions = len(card["actions"])
    actions_html = "".join(action_li(a, i) for i, a in enumerate(card["actions"]))

    # ---- 证据列表：tag 前缀，前 5 条展示，其余折叠 ----
    SHOW_N = 5
    evs = card["evidence"]

    def ev_html(e, i):
        cls = ' class="ev extra"' if i >= SHOW_N else ' class="ev"'
        return (f'<div{cls}><div class="row1">'
                f'<span class="tag b{e["tier"]}">{esc(e["tier_label"])}</span>'
                f'<span class="t"><a href="{esc(e["url"])}" target="_blank">{esc(e["title"])}</a></span></div>'
                f'<div class="m">{esc(e["site"])} · {esc((e.get("date") or "")[:10])} · 相关性 {e.get("score", 0):.3f}</div>'
                f'<div class="p">{esc(e.get("passage", ""))}</div></div>')

    evidence_html = "".join(ev_html(e, i) for i, e in enumerate(evs))
    n_extra = max(0, len(evs) - SHOW_N)
    expand_btn = (f'<button class="expand-btn" data-n="{n_extra}" onclick="toggleAll(this)">'
                  f'展开其余 {n_extra} 条 ↓</button>') if n_extra > 0 else ""

    # ---- 调用审计折叠面板 ----
    calls = (card.get("audit") or {}).get("calls") or []
    if calls:
        rows = "".join(
            f'<tr><td>{esc(c["query"])}</td><td>{esc(c.get("group", ""))}</td>'
            f'<td>{c.get("n_results", 0)} 条</td><td>{c.get("elapsed_ms", "—")} ms</td>'
            f'<td><code>{esc(c.get("request_id") or "—")}</code></td></tr>'
            for c in calls)
        audit_section = (
            '<details class="audit"><summary>🔎 调用审计（RequestId 留档，可回放复查）</summary>'
            '<table><tr><th>检索式</th><th>组别</th><th>结果</th><th>耗时</th><th>RequestId</th></tr>'
            f'{rows}</table></details>')
    else:
        audit_section = ""

    fab_html = ('<div class="fab"><a href="/">← 再生成一张</a>'
                '<button onclick="window.print()">🖨️ 打印 / 存 PDF</button></div>') if web else ""

    s = card["stats"]
    return HTML.substitute(
        scenario_name=esc(card["scenario"]["name"]),
        input=esc(card["input"]),
        generated_at=esc(card["generated_at"]),
        n_calls=s["n_calls"], total_ms=s["total_ms"],
        law_section=law_section, deadline_section=deadline_section,
        actions_html=actions_html, n_actions=n_actions,
        evidence_html=evidence_html, expand_btn=expand_btn,
        audit_section=audit_section, fab_html=fab_html,
        n_evidence=s["n_evidence"], n_tier1=s["n_tier1"],
        n_results_raw=s["n_results_raw"],
    )


def render_to_file(card: dict, path: str = "output/action_card.html") -> str:
    html = render(card)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(html, encoding="utf-8")
    return path
