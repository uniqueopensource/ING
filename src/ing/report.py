"""Escaped, standalone reports. No remote resources, scripts, or execution."""
from __future__ import annotations

from difflib import SequenceMatcher
from html import escape


def text_report(plan: dict) -> str:
    counts = plan["counts"]
    lines = [f"ING | {plan['title']}",
             f"Reuse: {counts['reuse']} | Redo: {counts['redo']} | Review: {counts['review']}"]
    if "baseline_label" in plan:
        lines.append(f"Baseline: {plan['baseline_label']}")
    lines.extend(["Plan only. No task has been run.", ""])
    for t in plan["tasks"]:
        lines.append(f"{t['status'].upper():6s} {t['id']}  {t['title']}")
        lines.extend(f"       {reason}" for reason in t["reasons"])
    if plan["removed_tasks"]:
        lines.append("\nRemoved tasks (files not deleted): " + ", ".join(plan["removed_tasks"]))
    return "\n".join(lines) + "\n"


def graph_svg(tasks: list[dict]) -> str:
    """Small static dependency graph; the list is the scalable fallback."""
    if len(tasks) > 80 or sum(len(t["depends_on"]) for t in tasks) > 150:
        return '<p class="muted">Large graph: use the complete task list below.</p>'
    layers: dict[int, list[dict]] = {}
    rank: dict[str, int] = {}
    for t in tasks:
        level = max((rank[d]+1 for d in t["depends_on"]), default=0)
        rank[t["id"]] = level
        layers.setdefault(level, []).append(t)
    widest=max((len(items) for items in layers.values()),default=0)
    if len(layers)>9 or widest>10:
        return '<p class="muted">Wide or deep graph: use the complete dependency-ordered list below.</p>'
    node_w,node_h,xgap,ygap=174,62,34,25
    width=max(210,len(layers)*(node_w+xgap)+16)
    height=max(110,widest*(node_h+ygap)+16)
    positions={t["id"]:(18+i*(node_w+xgap),18+j*(node_h+ygap)) for i,items in sorted(layers.items()) for j,t in enumerate(items)}
    parts=[f'<svg class="graph" viewBox="0 0 {width} {height}" role="img" aria-label="Task dependency graph, read left to right" xmlns="http://www.w3.org/2000/svg"><title>Task dependency graph</title>']
    parts.append('<defs><marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path fill="#858990" d="M0 0L10 5L0 10Z"/></marker></defs>')
    for t in tasks:
        x,y=positions[t["id"]]
        for d in t["depends_on"]:
            sx,sy=positions[d]; x1=sx+node_w; y1=sy+node_h/2; y2=y+node_h/2
            bend=(x+x1)/2
            parts.append(f'<path d="M{x1} {y1} C{bend} {y1},{bend} {y2},{x-4} {y2}" fill="none" stroke="#858990" stroke-width="1.4" marker-end="url(#arrow)"/>')
    colors={"reuse":"#b5e9c7","redo":"#ffd392","review":"#f7b8b9"}
    for t in tasks:
        x,y=positions[t["id"]];status=t["status"];color=colors[status]
        name=escape(t["title"][:20]+("…" if len(t["title"])>20 else ""),quote=True)
        parts.append(f'<g><title>{escape(t["title"],quote=True)}: {status}</title><rect x="{x}" y="{y}" width="{node_w}" height="{node_h}" rx="10" fill="#202224" stroke="{color}" stroke-width="1.2"/><text x="{x+11}" y="{y+25}" fill="#fafafa" font-size="13">{name}</text><text x="{x+11}" y="{y+46}" fill="{color}" font-size="12" font-weight="700">{status.upper()}</text></g>')
    parts.append("</svg>")
    return "".join(parts)


def _marked(before: str, after: str, side: str) -> str:
    """One side of a requirement change, changed words wrapped and escaped."""
    old_words, new_words = before.split(), after.split()
    words = old_words if side == "before" else new_words
    tag = "del" if side == "before" else "ins"
    parts = []
    for op, i1, i2, j1, j2 in SequenceMatcher(None, old_words, new_words).get_opcodes():
        chunk = words[i1:i2] if side == "before" else words[j1:j2]
        if not chunk:
            continue
        text = escape(" ".join(chunk), quote=True)
        parts.append(text if op == "equal" else f"<{tag}>{text}</{tag}>")
    return " ".join(parts)


def html_report(plan: dict) -> str:
    def e(x: object) -> str:
        return escape(str(x), quote=True)
    rows = []
    for t in plan["tasks"]:
        status = t["status"]
        if status not in {"reuse", "redo", "review"}:
            raise ValueError("Unknown status")
        deps = ", ".join(t["depends_on"]) or "None"
        reasons = "".join(f"<li>{e(r.replace('_', ' '))}</li>" for r in t["reasons"])
        changes = "".join(
            f'<div class="req-change"><p class="muted">Requirement {e(c["id"])} changed</p>'
            f'<div class="req-cols"><div><span class="overline">BEFORE</span><p>{_marked(c["before"] or "", c["after"], "before") or "—"}</p></div>'
            f'<div><span class="overline">AFTER</span><p>{_marked(c["before"] or "", c["after"], "after")}</p></div></div></div>'
            for c in t.get("requirement_changes", []))
        evidence = t["current_evidence"]
        artifact = evidence["artifact"]
        if artifact["status"] == "available":
            artifact_summary = (f'Artifact: {e(artifact["bytes"])} bytes; '
                                f'SHA-256 (first 12): <code>{e(artifact["sha256"][:12])}</code>')
        else:
            artifact_summary = f'Artifact unavailable: {e(artifact["reason"].replace("_", " "))}'
        checks = "".join(
            f'<li>Check {e(c["index"] + 1)}: {e(c["kind"])} — {"PASS" if c["passed"] else "FAIL"}'
            + (f' ({e(c["reason"].replace("_", " "))})' if c["reason"] is not None else "") + '</li>'
            for c in evidence["checks"])
        check_list = f'<ul>{checks}</ul>' if checks else '<p>Checks not evaluated.</p>'
        details = (f'<details><summary>Artifact evidence</summary><p>{artifact_summary}</p>'
                   f'{check_list}</details>')
        rows.append(f'<article class="{status}"><div class="badge">{status.upper()}</div>'
                    f'<div><h3>{e(t["title"])}</h3><p class="muted">{e(t["id"])} · {e(t["artifact"])}</p>'
                    f'<p>Prerequisites: {e(deps)}</p><ul>{reasons}</ul>{details}{changes}</div></article>')
    counts = plan["counts"]
    removed = ", ".join(plan["removed_tasks"]) or "None"
    notes = "".join(
        f'<li><strong>{e(n["kind"].capitalize())} {e(n["id"])}</strong> · {e(n["text"])}</li>'
        for n in plan.get("notes", []))
    if notes:
        notes = f'<h2>Manifest notes</h2><ul>{notes}</ul>'
    baseline_label = f'<br>Baseline label: {e(plan["baseline_label"])}' if "baseline_label" in plan else ""
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>ING | {e(plan['title'])}</title>
<style>
:root{{color-scheme:dark;--bg:#101111;--panel:#1d1e20;--fg:#f5f5f5;--muted:#b7bac1;--line:#383b3e;--reuse:#b5e9c7;--redo:#ffd392;--review:#f7b8b9}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--fg);font:16px/1.55 system-ui,sans-serif}}
main{{max-width:1080px;padding:40px 24px 56px;margin:auto}}header{{display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid var(--line);padding-bottom:18px}}
.brand{{letter-spacing:.08em;font-size:25px;font-weight:800}}.muted{{color:var(--muted)}}.overline{{font:13px/1.3 ui-monospace,monospace;letter-spacing:.09em;color:var(--muted)}}
h1{{font-size:clamp(30px,5vw,52px);line-height:1.08;margin:32px 0 12px;overflow-wrap:anywhere}}h2{{font-size:20px;margin:24px 0 12px}}.graph{{display:block;width:100%;height:auto;border:1px solid var(--line);border-radius:12px;background:#171819}}h3{{font-size:18px;margin:0;overflow-wrap:anywhere}}p{{margin:4px 0 10px;overflow-wrap:anywhere}}
.summary{{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:28px 0}}
.summary section{{border:1px solid var(--line);background:var(--panel);border-radius:16px;padding:18px}}
.summary strong{{font-size:42px;display:block;line-height:1.2}}.summary span{{font-size:13px;color:var(--muted)}}.reuse{{--accent:var(--reuse)}}.redo{{--accent:var(--redo)}}.review{{--accent:var(--review)}}
.summary strong,.badge{{color:var(--accent)}}article{{margin-bottom:10px;display:grid;grid-template-columns:104px 1fr;gap:16px;background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:17px}}
.badge{{font-size:13px;font-weight:800;letter-spacing:.07em;border:1px solid var(--line);border-radius:8px;align-self:start;text-align:center;padding:8px}}
ul{{padding-left:22px;margin:0;color:var(--muted);overflow-wrap:anywhere}}li{{margin:4px 0}}
.req-change{{border-top:1px solid var(--line);margin-top:12px;padding-top:10px}}.req-cols{{display:grid;grid-template-columns:1fr 1fr;gap:16px}}del{{color:var(--review);text-decoration:line-through}}ins{{color:var(--reuse);text-decoration:none;font-weight:700}}@media(max-width:590px){{.req-cols{{grid-template-columns:1fr}}}}
.detail{{border-top:1px solid var(--line);padding-top:16px;color:var(--muted);font:13px/1.5 ui-monospace,monospace;overflow-wrap:anywhere}}
@media(max-width:590px){{main{{padding:20px 14px}}.summary{{gap:6px}}.summary section{{padding:11px}}.summary strong{{font-size:28px}}article{{display:block}}.badge{{display:inline-block;margin-bottom:12px}}}}
</style></head><body><main>
<header><div class="brand">ING</div><span class="overline">CHANGE IMPACT REPORT / ING 1</span></header>
<h1>{e(plan['title'])}</h1><p class="muted">A plan for reviewing and updating work; no tasks have been executed. Reuse requires unchanged declared dependencies and matching local evidence.</p>
<div class="summary"><section class="reuse"><span>REUSE</span><strong>{counts['reuse']}</strong><span>Unchanged evidence</span></section>
<section class="redo"><span>REDO</span><strong>{counts['redo']}</strong><span>Change detected</span></section><section class="review"><span>REVIEW</span><strong>{counts['review']}</strong><span>Unresolved evidence</span></section></div>
<h2>Dependency map</h2>{graph_svg(plan["tasks"])}<h2>Tasks in dependency order</h2>{''.join(rows)}
{notes}<h2>Removed tasks</h2><p>{e(removed)}. No files were deleted.</p>
<p class="muted">A checksum detects changes to a trusted baseline or record; it is not an authentication or correctness guarantee. Undeclared dependencies cannot be checked.</p>
<footer class="detail">Desired manifest: {e(plan['desired_sha256'])}<br>Baseline: {e(plan['baseline_sha256'])}{baseline_label}<br>Plan: {e(plan['plan_sha256'])}</footer>
</main></body></html>"""
