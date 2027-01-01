"""Self-contained HTML executive briefing renderer (stdlib-only, zero external assets)."""

from __future__ import annotations

from html import escape

from event_intelligence.digest.types import ExecutiveDigest

_SEVERITY_ORDER: tuple[str, ...] = ("critical", "high", "medium", "low", "info")
_SEVERITY_COLORS: dict[str, str] = {
    "critical": "#dc2626",
    "high": "#ea580c",
    "medium": "#ca8a04",
    "low": "#2563eb",
    "info": "#64748b",
}

_STYLESHEET = """
:root {
  color-scheme: light dark;
  --bg: #f8fafc;
  --surface: #ffffff;
  --text: #0f172a;
  --muted: #475569;
  --border: #e2e8f0;
  --ok-bg: #dcfce7;
  --ok-fg: #166534;
  --err-bg: #fee2e2;
  --err-fg: #991b1b;
  --warn-bg: #fef9c3;
  --warn-fg: #854d0e;
  --bar-bg: #e2e8f0;
  --accent: #2563eb;
}
@media (prefers-color-scheme: dark) {
  :root {
    --bg: #0f172a;
    --surface: #1e293b;
    --text: #f1f5f9;
    --muted: #94a3b8;
    --border: #334155;
    --ok-bg: #14532d;
    --ok-fg: #bbf7d0;
    --err-bg: #7f1d1d;
    --err-fg: #fecaca;
    --warn-bg: #713f12;
    --warn-fg: #fef08a;
    --bar-bg: #334155;
    --accent: #60a5fa;
  }
}
* { box-sizing: border-box; }
body {
  margin: 0;
  padding: 2rem 1rem;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  background: var(--bg);
  color: var(--text);
  line-height: 1.5;
}
main { max-width: 1120px; margin: 0 auto; }
header {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
  margin-bottom: 1.5rem;
  padding-bottom: 1rem;
  border-bottom: 1px solid var(--border);
}
h1 { margin: 0; font-size: 1.6rem; }
h2 { margin: 0 0 0.75rem; font-size: 1.15rem; }
.meta { color: var(--muted); font-size: 0.9rem; margin-top: 0.25rem; }
.badge {
  display: inline-block;
  padding: 0.2rem 0.6rem;
  border-radius: 999px;
  font-size: 0.78rem;
  font-weight: 600;
  letter-spacing: 0.02em;
}
.badge-ok { background: var(--ok-bg); color: var(--ok-fg); }
.badge-err { background: var(--err-bg); color: var(--err-fg); }
.badge-warn { background: var(--warn-bg); color: var(--warn-fg); }
section {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 1.25rem;
  margin-bottom: 1.25rem;
}
.kpi-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(145px, 1fr));
  gap: 0.75rem;
}
.kpi {
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 0.75rem;
}
.kpi-value { font-size: 1.45rem; font-weight: 700; }
.kpi-label { font-size: 0.8rem; color: var(--muted); }
.table-wrap { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; font-size: 0.88rem; }
th, td {
  text-align: left;
  padding: 0.5rem 0.65rem;
  border-bottom: 1px solid var(--border);
}
th { color: var(--muted); font-weight: 600; }
td.num, th.num { text-align: right; font-variant-numeric: tabular-nums; }
code {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 0.84em;
}
.progress {
  height: 12px;
  background: var(--bar-bg);
  border-radius: 999px;
  overflow: hidden;
  margin: 0.5rem 0 0.25rem;
}
.progress-fill { height: 100%; background: var(--accent); }
svg.chart { width: 100%; max-width: 560px; height: auto; display: block; margin: 0.75rem 0; }
footer { color: var(--muted); font-size: 0.8rem; text-align: center; margin-top: 1.5rem; }
""".strip()


def _esc(value: object) -> str:
    return escape(str(value), quote=True)


def _render_alert_svg(severity_counts: dict[str, int]) -> str:
    max_val = max((severity_counts.get(s, 0) for s in _SEVERITY_ORDER), default=0)
    scale_max = max(max_val, 1)
    chart_height = 140
    bar_width = 58
    gap = 28
    left_pad = 36
    top_pad = 16
    width = left_pad + len(_SEVERITY_ORDER) * (bar_width + gap) + 16
    svg_parts = [
        (
            f'<svg class="chart" viewBox="0 0 {width} {chart_height + 54}" '
            'role="img" aria-label="Triggered alerts by severity">'
        )
    ]
    baseline_y = top_pad + chart_height
    svg_parts.append(
        f'<line x1="{left_pad - 6}" y1="{baseline_y}" x2="{width - 12}" '
        f'y2="{baseline_y}" stroke="currentColor" stroke-opacity="0.25" />'
    )
    for idx, sev in enumerate(_SEVERITY_ORDER):
        count = severity_counts.get(sev, 0)
        bar_h = round((count / scale_max) * chart_height)
        x = left_pad + idx * (bar_width + gap)
        y = baseline_y - bar_h
        color = _SEVERITY_COLORS[sev]
        svg_parts.append(
            f'<rect x="{x}" y="{y}" width="{bar_width}" height="{bar_h}" '
            f'rx="4" fill="{color}" />'
        )
        svg_parts.append(
            f'<text x="{x + bar_width / 2:.1f}" y="{y - 5}" text-anchor="middle" '
            f'fill="currentColor" font-size="11">{count}</text>'
        )
        svg_parts.append(
            f'<text x="{x + bar_width / 2:.1f}" y="{baseline_y + 18}" '
            f'text-anchor="middle" fill="currentColor" font-size="11">{sev}</text>'
        )
    svg_parts.append("</svg>")
    return "\n".join(svg_parts)


def _severity_badge(severity: str) -> str:
    sev = severity.strip().lower()
    if sev in ("critical", "high"):
        cls = "badge badge-err"
    elif sev == "medium":
        cls = "badge badge-warn"
    else:
        cls = "badge badge-ok"
    return f'<span class="{cls}">{_esc(sev)}</span>'


def _render_kpis(digest: ExecutiveDigest) -> str:
    cat = digest.catalog
    items = [
        ("Total Runs", cat.total_runs),
        ("Healthy Runs", cat.healthy_runs),
        ("Unhealthy Runs", cat.unhealthy_runs),
        ("Tracks", cat.total_tracks),
        ("Events", cat.total_events),
        ("Insights", cat.total_insights),
        ("Transitions", cat.total_transitions),
        ("Journeys", cat.total_journeys),
        ("Video Clips", cat.total_clips),
        ("Audit Errors", cat.audit_error_count),
    ]
    cards = "".join(
        f'<div class="kpi"><div class="kpi-value">{_esc(val)}</div>'
        f'<div class="kpi-label">{_esc(label)}</div></div>'
        for label, val in items
    )
    return (
        f'<section><h2>Executive KPIs</h2><div class="kpi-grid">{cards}</div></section>'
    )


def _render_alerts_section(digest: ExecutiveDigest) -> str:
    al = digest.alerts
    if al is None:
        return ""
    rows = "".join(
        "<tr>"
        f"<td><code>{_esc(item['alert_id'])}</code></td>"
        f"<td>{_severity_badge(str(item['severity']))}</td>"
        f"<td><code>{_esc(item['rule_id'])}</code></td>"
        f"<td><code>{_esc(item['run_id'])}</code></td>"
        f'<td class="num">{_esc(item["hit_count"])}</td>'
        f"<td>{_esc(item['summary'])}</td>"
        "</tr>"
        for item in al.top_alerts
    )
    table_html = (
        '<div class="table-wrap"><table><thead><tr>'
        "<th>Alert ID</th><th>Severity</th><th>Rule</th><th>Run</th>"
        '<th class="num">Hits</th><th>Summary</th>'
        f"</tr></thead><tbody>{rows}</tbody></table></div>"
        if al.top_alerts
        else '<p class="meta">No alerts triggered.</p>'
    )
    chart_html = _render_alert_svg(al.severity_counts) if al.total_alerts > 0 else ""
    return (
        "<section>"
        "<h2>Alert Policy Triage</h2>"
        f'<p class="meta">Policy: <code>{_esc(al.policy_id)}</code> '
        f"({_esc(al.policy_name)}) &middot; Total alerts: <strong>{al.total_alerts}</strong></p>"
        f"{chart_html}{table_html}"
        "</section>"
    )


def _render_cases_section(digest: ExecutiveDigest) -> str:
    cs = digest.cases
    if cs is None:
        return ""
    rows = "".join(
        "<tr>"
        f"<td><code>{_esc(entry.case_id)}</code></td>"
        f'<td><span class="badge {"badge-ok" if entry.ok else "badge-err"}">'
        f"{'VERIFIED' if entry.ok else 'FAILED'}</span></td>"
        f'<td class="num">{entry.checked_count}</td>'
        f'<td class="num">{entry.error_count}</td>'
        f"<td><code>{_esc(entry.case_dir)}</code></td>"
        "</tr>"
        for entry in cs.cases
    )
    table_html = (
        '<div class="table-wrap"><table><thead><tr>'
        '<th>Case ID</th><th>Status</th><th class="num">Checked</th>'
        '<th class="num">Findings</th><th>Path</th>'
        f"</tr></thead><tbody>{rows}</tbody></table></div>"
        if cs.cases
        else '<p class="meta">No forensic cases discovered.</p>'
    )
    return (
        "<section>"
        "<h2>Forensic Case Integrity</h2>"
        f'<p class="meta">Root: <code>{_esc(cs.cases_root)}</code> &middot; '
        f"Verified: <strong>{cs.verified_cases}/{cs.total_cases}</strong> "
        f"(failed: {cs.failed_cases})</p>"
        f"{table_html}"
        "</section>"
    )


def _render_retention_section(digest: ExecutiveDigest) -> str:
    ret = digest.retention
    if ret is None:
        return ""
    pct = (
        min(100.0, (ret.reclaimable_bytes / ret.total_bytes) * 100.0)
        if ret.total_bytes > 0
        else 0.0
    )
    return (
        "<section>"
        "<h2>Retention Governance (Dry-Run)</h2>"
        f'<p class="meta">Policy: <code>{_esc(ret.policy_id)}</code> '
        f"({_esc(ret.policy_name)}) &middot; "
        f"Scanned: <strong>{ret.total_artifacts}</strong> "
        f"(keep: {ret.kept_count}, hold: {ret.held_count}, prunable: {ret.prunable_count})</p>"
        f'<div class="progress" aria-label="Reclaimable storage share">'
        f'<div class="progress-fill" style="width: {pct:.1f}%"></div></div>'
        f'<p class="meta"><strong>{ret.reclaimable_mb:.2f} MB</strong> reclaimable '
        f"of <strong>{ret.total_mb:.2f} MB</strong> total ({pct:.1f}%)</p>"
        "</section>"
    )


def _render_runs_section(digest: ExecutiveDigest) -> str:
    runs = digest.catalog.runs
    if not runs:
        return '<section><h2>Catalog Runs</h2><p class="meta">No pipeline runs discovered.</p></section>'
    rows = "".join(
        "<tr>"
        f"<td><code>{_esc(run.get('run_id', ''))}</code></td>"
        f'<td class="num">{_esc(run.get("camera_count", 0))}</td>'
        f'<td class="num">{_esc(run.get("event_count", 0))}</td>'
        f'<td class="num">{_esc(run.get("track_count", 0))}</td>'
        f'<td class="num">{_esc(run.get("insight_count", 0))}</td>'
        f'<td class="num">{_esc(run.get("journey_count", 0))}</td>'
        f'<td class="num">{_esc(run.get("clip_count", 0))}</td>'
        f'<td><span class="badge {"badge-ok" if run.get("schema_ok") else "badge-err"}">'
        f"{'ok' if run.get('schema_ok') else 'error'}</span></td>"
        "</tr>"
        for run in runs
    )
    return (
        "<section>"
        "<h2>Catalog Runs</h2>"
        '<div class="table-wrap"><table><thead><tr>'
        '<th>Run ID</th><th class="num">Cameras</th><th class="num">Events</th>'
        '<th class="num">Tracks</th><th class="num">Insights</th>'
        '<th class="num">Journeys</th><th class="num">Clips</th><th>Schema</th>'
        f"</tr></thead><tbody>{rows}</tbody></table></div>"
        "</section>"
    )


def generate_digest_html(digest: ExecutiveDigest) -> str:
    """Render an ``ExecutiveDigest`` as a self-contained HTML5 briefing."""
    status_label = "ISSUES DETECTED" if digest.has_issues else "HEALTHY"
    status_cls = "badge badge-err" if digest.has_issues else "badge badge-ok"
    roots_html = (
        ", ".join(f"<code>{_esc(r)}</code>" for r in digest.catalog.roots) or "(none)"
    )
    body = "".join(
        [
            "<main>",
            "<header>",
            (
                f"<div><h1>{_esc(digest.title)}</h1>"
                f'<div class="meta">Generated at <code>{_esc(digest.generated_at)}</code> '
                f"&middot; Roots: {roots_html}</div></div>"
            ),
            f'<span class="{status_cls}">{status_label}</span>',
            "</header>",
            _render_kpis(digest),
            _render_alerts_section(digest),
            _render_cases_section(digest),
            _render_retention_section(digest),
            _render_runs_section(digest),
            "<footer>Generated offline by Searchable Multi-Camera Event Intelligence.</footer>",
            "</main>",
        ]
    )
    return (
        "<!DOCTYPE html>\n"
        '<html lang="en">\n'
        "<head>\n"
        '<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>{_esc(digest.title)}</title>\n"
        f"<style>\n{_STYLESHEET}\n</style>\n"
        "</head>\n"
        f"<body>\n{body}\n</body>\n"
        "</html>\n"
    )
