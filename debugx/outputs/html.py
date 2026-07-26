"""HTML output renderer -- a self-contained, offline debugging dashboard.

The entire report (markup, CSS, and JavaScript) is inlined into a single
``.html`` file with no external requests of any kind: no CDN scripts, no
web fonts, no analytics. It works when opened directly from disk
(``file://``) with no server involved, and it renders correctly in both
light and dark host themes.
"""

from __future__ import annotations

import html as html_lib
import json
import re
from pathlib import Path
from typing import Any

from debugx.core.snapshot import Snapshot
from debugx.exceptions import OutputError

_TRACE_FILE_RE = re.compile(r"(File &quot;.*?&quot;, line \d+, in .*)")
_TRACE_EXC_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_.]*(?:Error|Exception|Warning))(:.*)?$", re.MULTILINE)


def _esc(value: Any) -> str:
    return html_lib.escape(str(value), quote=True)


def _highlight_traceback(text: str) -> str:
    escaped = _esc(text)
    escaped = _TRACE_FILE_RE.sub(r'<span class="tb-file">\1</span>', escaped)
    escaped = _TRACE_EXC_RE.sub(r'<span class="tb-exc">\1</span>\2', escaped)
    return escaped


def _render_scalar(value: Any) -> str:
    if isinstance(value, bool):
        cls = "badge-true" if value else "badge-false"
        return f'<span class="badge {cls}">{value}</span>'
    if value is None:
        return '<span class="muted">null</span>'
    if isinstance(value, (dict, list)):
        return f"<pre class='inline-json'>{_esc(json.dumps(value, indent=2, default=str))}</pre>"
    return _esc(value)


def _render_table(data: dict[str, Any]) -> str:
    if not data:
        return "<p class='muted'>No data.</p>"
    rows = []
    for key, value in data.items():
        rows.append(
            f"<tr><td class='key-cell'>{_esc(key)}</td><td class='val-cell'>{_render_scalar(value)}</td></tr>"
        )
    return f"<table class='kv-table'><tbody>{''.join(rows)}</tbody></table>"


def _meter(label: str, percent: float | None) -> str:
    if percent is None:
        return ""
    pct = max(0.0, min(100.0, float(percent)))
    color = "meter-ok" if pct < 70 else ("meter-warn" if pct < 90 else "meter-danger")
    return (
        f"<div class='meter'><div class='meter-label'>{_esc(label)}<span>{pct:.1f}%</span></div>"
        f"<div class='meter-track'><div class='meter-fill {color}' style='width:{pct:.1f}%'></div></div></div>"
    )


def _summary_cards(summary: dict[str, Any]) -> str:
    cards = [
        ("Python", summary.get("python_version") or "?"),
        ("Platform", summary.get("platform") or "?"),
        ("Hostname", summary.get("hostname") or "?"),
        ("Git branch", summary.get("git_branch") or "n/a"),
        ("Collectors run", summary.get("collectors_run")),
        ("Collectors failed", summary.get("collectors_failed")),
        ("Plugins run", summary.get("plugins_run")),
        ("Active exception", "Yes" if summary.get("has_active_exception") else "No"),
    ]
    html_cards = "".join(
        f"<div class='card'><div class='card-label'>{_esc(label)}</div>"
        f"<div class='card-value'>{_esc(value)}</div></div>"
        for label, value in cards
    )
    meters = _meter("Memory used", summary.get("memory_used_percent")) + _meter(
        "Disk used", summary.get("disk_used_percent")
    )
    return f"<div class='cards-grid'>{html_cards}</div><div class='meters'>{meters}</div>"


def _collector_section(name: str, entry: dict[str, Any]) -> str:
    anchor = f"c-{name}"
    if entry.get("skipped"):
        return (
            f"<details class='section' id='{anchor}'>"
            f"<summary>{_esc(name)} <span class='pill pill-skip'>skipped</span></summary>"
            f"<div class='section-body muted'>Disabled for this capture.</div></details>"
        )

    success = entry.get("success", False)
    pill = "<span class='pill pill-ok'>ok</span>" if success else "<span class='pill pill-fail'>failed</span>"
    time_pill = f"<span class='pill pill-time'>{entry.get('execution_time')}s</span>"

    if not success:
        body = (
            f"<p><strong>{_esc(entry.get('exception'))}</strong></p>"
            f"<pre class='traceback'>{_esc(entry.get('error'))}</pre>"
        )
    elif name == "exception" and entry.get("data", {}).get("present"):
        data = entry["data"]
        body = (
            f"<p><strong>{_esc(data.get('type'))}:</strong> {_esc(data.get('message'))}</p>"
            f"<pre class='traceback'>{_highlight_traceback(data.get('formatted_traceback', ''))}</pre>"
        )
    elif name == "stacktrace":
        data = entry.get("data", {})
        body = f"<pre class='traceback'>{_highlight_traceback(data.get('formatted', ''))}</pre>"
    else:
        body = _render_table(entry.get("data", {}))

    search_blob = _esc(json.dumps(entry.get("data", {}), default=str))[:20000]
    return (
        f"<details class='section searchable' id='{anchor}' data-search='{name.lower()} {search_blob.lower()}'>"
        f"<summary>{_esc(name)} {pill} {time_pill}"
        f"<button class='copy-btn' data-copy-target='{anchor}-body' onclick='debugxCopy(event)'>copy</button>"
        f"</summary><div class='section-body' id='{anchor}-body'>{body}</div></details>"
    )


def _plugins_section(plugins: list[dict[str, Any]]) -> str:
    if not plugins:
        return ""
    items = []
    for entry in plugins:
        pill = (
            "<span class='pill pill-ok'>ok</span>"
            if entry.get("success")
            else "<span class='pill pill-fail'>failed</span>"
        )
        body = (
            _render_table(entry.get("data", {}))
            if entry.get("success")
            else f"<pre class='traceback'>{_esc(entry.get('error'))}</pre>"
        )
        items.append(
            f"<details class='section'><summary>{_esc(entry['name'])} "
            f"<span class='pill pill-time'>v{_esc(entry.get('version'))}</span> {pill}</summary>"
            f"<div class='section-body'>{body}</div></details>"
        )
    return f"<h2 class='group-title' id='plugins'>Plugins</h2>{''.join(items)}"


def _performance_section(performance: dict[str, Any] | None) -> str:
    if not performance:
        return ""
    rows = "".join(
        f"<tr><td>{_esc(item['name'])}</td><td>{item['execution_time']}s</td></tr>"
        for item in performance.get("slowest_collectors", [])
    )
    return (
        "<h2 class='group-title' id='performance'>Performance</h2>"
        f"<p>Total capture duration: <strong>{performance.get('total_duration_seconds')}s</strong></p>"
        f"<table class='kv-table'><thead><tr><th>Collector</th><th>Time</th></tr></thead>"
        f"<tbody>{rows}</tbody></table>"
    )


def _sidebar(collector_names: list[str], has_plugins: bool, has_performance: bool) -> str:
    links = ["<a href='#summary'>Summary</a>"]
    links += [f"<a href='#c-{name}'>{_esc(name)}</a>" for name in collector_names]
    if has_plugins:
        links.append("<a href='#plugins'>Plugins</a>")
    if has_performance:
        links.append("<a href='#performance'>Performance</a>")
    return "<nav class='sidebar-nav'>" + "".join(links) + "</nav>"


_CSS = """
:root {
  --bg: #f7f8fa; --bg-card: #ffffff; --text: #1a1d23; --muted: #6b7280;
  --border: #e2e5ea; --accent: #4f46e5; --ok: #16a34a; --warn: #d97706; --danger: #dc2626;
  --code-bg: #0f1117; --code-text: #e5e7eb;
}
:root[data-theme="dark"] {
  --bg: #0f1117; --bg-card: #171a21; --text: #e8eaed; --muted: #9aa0a6;
  --border: #2a2e37; --accent: #818cf8; --code-bg: #0a0b0e; --code-text: #d7dce2;
}
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    --bg: #0f1117; --bg-card: #171a21; --text: #e8eaed; --muted: #9aa0a6;
    --border: #2a2e37; --accent: #818cf8; --code-bg: #0a0b0e; --code-text: #d7dce2;
  }
}
* { box-sizing: border-box; }
body { margin: 0; background: var(--bg); color: var(--text); font: 15px/1.5 -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
header { position: sticky; top: 0; z-index: 10; background: var(--bg-card); border-bottom: 1px solid var(--border); padding: 14px 24px; display: flex; align-items: center; gap: 16px; flex-wrap: wrap; }
header h1 { font-size: 18px; margin: 0; }
header .meta { color: var(--muted); font-size: 13px; }
.spacer { flex: 1; }
input#search { background: var(--bg); border: 1px solid var(--border); color: var(--text); padding: 8px 12px; border-radius: 8px; width: 220px; }
button { cursor: pointer; border: 1px solid var(--border); background: var(--bg-card); color: var(--text); border-radius: 8px; padding: 8px 12px; font-size: 13px; }
button:hover { border-color: var(--accent); }
.layout { display: flex; max-width: 1400px; margin: 0 auto; }
.sidebar { width: 220px; flex-shrink: 0; position: sticky; top: 64px; align-self: flex-start; max-height: calc(100vh - 80px); overflow-y: auto; padding: 20px 12px; }
.sidebar-nav { display: flex; flex-direction: column; gap: 2px; }
.sidebar-nav a { color: var(--muted); text-decoration: none; padding: 6px 10px; border-radius: 6px; font-size: 13px; }
.sidebar-nav a:hover, .sidebar-nav a.active { background: var(--bg-card); color: var(--text); }
main { flex: 1; padding: 24px; min-width: 0; }
.cards-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 12px; margin-bottom: 16px; }
.card { background: var(--bg-card); border: 1px solid var(--border); border-radius: 10px; padding: 14px; }
.card-label { color: var(--muted); font-size: 12px; text-transform: uppercase; letter-spacing: .04em; }
.card-value { font-size: 18px; font-weight: 600; margin-top: 4px; word-break: break-word; }
.meters { display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 12px; margin-bottom: 24px; }
.meter-label { display: flex; justify-content: space-between; font-size: 12px; color: var(--muted); margin-bottom: 4px; }
.meter-track { height: 8px; background: var(--border); border-radius: 4px; overflow: hidden; }
.meter-fill { height: 100%; border-radius: 4px; }
.meter-ok { background: var(--ok); } .meter-warn { background: var(--warn); } .meter-danger { background: var(--danger); }
.group-title { margin-top: 28px; font-size: 14px; text-transform: uppercase; letter-spacing: .05em; color: var(--muted); }
details.section { background: var(--bg-card); border: 1px solid var(--border); border-radius: 10px; margin-bottom: 10px; }
details.section summary { cursor: pointer; padding: 12px 16px; font-weight: 600; display: flex; align-items: center; gap: 8px; list-style: none; }
details.section summary::-webkit-details-marker { display: none; }
details.section summary::before { content: "\\25B8"; color: var(--muted); transition: transform .15s; }
details.section[open] summary::before { transform: rotate(90deg); }
.section-body { padding: 4px 16px 16px; }
.pill { font-size: 11px; padding: 2px 8px; border-radius: 999px; background: var(--border); color: var(--muted); }
.pill-ok { background: rgba(22,163,74,.15); color: var(--ok); }
.pill-fail { background: rgba(220,38,38,.15); color: var(--danger); }
.pill-skip { background: rgba(107,114,128,.15); }
.pill-time { background: rgba(79,70,229,.12); color: var(--accent); }
.copy-btn { margin-left: auto; font-size: 11px; padding: 3px 8px; }
.kv-table { width: 100%; border-collapse: collapse; font-size: 13px; }
.kv-table td, .kv-table th { padding: 6px 8px; border-bottom: 1px solid var(--border); text-align: left; vertical-align: top; }
.key-cell { color: var(--muted); width: 32%; font-family: ui-monospace, monospace; }
.val-cell { word-break: break-word; }
pre.traceback, pre.inline-json { background: var(--code-bg); color: var(--code-text); padding: 12px; border-radius: 8px; overflow-x: auto; font-size: 12.5px; }
.tb-file { color: #7dd3fc; } .tb-exc { color: #fca5a5; font-weight: 700; }
.badge { padding: 1px 6px; border-radius: 6px; font-size: 12px; }
.badge-true { background: rgba(22,163,74,.15); color: var(--ok); }
.badge-false { background: rgba(220,38,38,.15); color: var(--danger); }
.muted { color: var(--muted); }
footer { text-align: center; color: var(--muted); font-size: 12px; padding: 32px 0; }
@media (max-width: 900px) { .sidebar { display: none; } }
"""

_JS = """
function debugxCopy(evt) {
  evt.stopPropagation();
  const btn = evt.currentTarget;
  const target = document.getElementById(btn.dataset.copyTarget);
  if (!target) return;
  navigator.clipboard.writeText(target.innerText).then(() => {
    const original = btn.textContent;
    btn.textContent = 'copied';
    setTimeout(() => { btn.textContent = original; }, 1200);
  });
}
function debugxDownload(kind) {
  const el = document.getElementById('debugx-' + kind + '-data');
  if (!el) return;
  const text = el.textContent;
  const mime = kind === 'json' ? 'application/json' : 'text/markdown';
  const blob = new Blob([text], { type: mime });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = 'debug_report.' + (kind === 'json' ? 'json' : 'md');
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}
(function () {
  const stored = localStorage.getItem('debugx-theme');
  if (stored) document.documentElement.setAttribute('data-theme', stored);
  document.getElementById('theme-toggle').addEventListener('click', () => {
    const current = document.documentElement.getAttribute('data-theme');
    const next = current === 'dark' ? 'light' : (current === 'light' ? 'dark' : (matchMedia('(prefers-color-scheme: dark)').matches ? 'light' : 'dark'));
    document.documentElement.setAttribute('data-theme', next);
    localStorage.setItem('debugx-theme', next);
  });

  const search = document.getElementById('search');
  search.addEventListener('input', () => {
    const q = search.value.trim().toLowerCase();
    document.querySelectorAll('.searchable').forEach((el) => {
      const haystack = el.dataset.search || '';
      const match = q === '' || haystack.includes(q);
      el.style.display = match ? '' : 'none';
      if (match && q !== '') el.open = true;
    });
  });

  const links = document.querySelectorAll('.sidebar-nav a');
  const sections = Array.from(links).map((a) => document.querySelector(a.getAttribute('href'))).filter(Boolean);
  const observer = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) {
        links.forEach((a) => a.classList.remove('active'));
        const active = document.querySelector(`.sidebar-nav a[href="#${entry.target.id}"]`);
        if (active) active.classList.add('active');
      }
    });
  }, { rootMargin: '-20% 0px -70% 0px' });
  sections.forEach((s) => observer.observe(s));
})();
"""


def _safe_for_script_tag(text: str) -> str:
    """Prevent premature ``</script>`` termination when embedding raw text."""
    return text.replace("</script", "<\\/script").replace("<!--", "<\\!--")


def render(snapshot: Snapshot, *, markdown_text: str | None = None) -> str:
    """Render a snapshot to a complete, self-contained HTML document."""
    collector_names = list(snapshot.collectors.keys())
    collectors_html = "".join(_collector_section(name, entry) for name, entry in snapshot.collectors.items())
    plugins_html = _plugins_section(snapshot.plugins)
    performance_html = _performance_section(snapshot.performance)
    sidebar_html = _sidebar(collector_names, bool(snapshot.plugins), bool(snapshot.performance))
    summary_html = _summary_cards(snapshot.summary)

    json_payload = _safe_for_script_tag(json.dumps(snapshot.to_dict(), indent=2, default=str))
    markdown_payload = markdown_text or ""

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>debugx report -- {_esc(snapshot.summary.get('hostname') or 'snapshot')}</title>
<style>{_CSS}</style>
</head>
<body>
<header>
  <h1>debugx report</h1>
  <span class="meta">{_esc(snapshot.generated_at)} &middot; schema v{_esc(snapshot.schema_version)} &middot; {snapshot.duration_seconds}s</span>
  <div class="spacer"></div>
  <input id="search" type="search" placeholder="Search report...">
  <button onclick="debugxDownload('json')">Download JSON</button>
  <button onclick="debugxDownload('markdown')">Download Markdown</button>
  <button id="theme-toggle">Toggle theme</button>
</header>
<div class="layout">
  <aside class="sidebar">{sidebar_html}</aside>
  <main>
    <h2 class="group-title" id="summary">Summary</h2>
    {summary_html}
    <h2 class="group-title">Collectors</h2>
    {collectors_html}
    {plugins_html}
    {performance_html}
  </main>
</div>
<footer>Generated 100% offline by debugx. No data was uploaded or transmitted anywhere.</footer>
<script type="application/json" id="debugx-json-data">{json_payload}</script>
<textarea id="debugx-markdown-data" hidden>{_esc(markdown_payload)}</textarea>
<script>{_JS}</script>
</body>
</html>
"""


def write(snapshot: Snapshot, path: Path, *, markdown_text: str | None = None) -> Path:
    """Write a snapshot to ``path`` as HTML, returning the path written."""
    try:
        path.write_text(render(snapshot, markdown_text=markdown_text), encoding="utf-8")
    except OSError as exc:
        raise OutputError("html", str(exc)) from exc
    return path
