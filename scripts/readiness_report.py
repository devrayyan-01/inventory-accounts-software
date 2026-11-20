"""Build an offline, evidence-based readiness report. No network or dependencies."""
import argparse
import html
import json
import math
from pathlib import Path

CATEGORIES = {'Functionality': 25, 'Security & permissions': 25, 'Data & real-time': 20,
              'Usability': 10, 'Operations': 10, 'Production deployment': 10}


def score_checks(checks):
    applicable = []
    for row in checks:
        status = row.get('status')
        if status == 'excluded':
            if not row.get('reason'):
                raise ValueError('An excluded check needs a reason')
            continue
        weight = row.get('weight', 1)
        if status not in ('pass', 'fail', 'blocked', 'untested') or not isinstance(weight, (int, float)) or not math.isfinite(weight) or weight <= 0:
            raise ValueError('Invalid check status or weight')
        applicable.append(row)
    total = sum(row.get('weight', 1) for row in applicable)
    tested = [row for row in applicable if row['status'] in ('pass', 'fail')]
    tested_weight = sum(row.get('weight', 1) for row in tested)
    passed = sum(row.get('weight', 1) for row in applicable if row['status'] == 'pass')
    return {'readiness': round(100 * passed / total, 1) if total else None,
            'tested_pass_rate': round(100 * passed / tested_weight, 1) if tested_weight else None,
            'coverage': round(100 * tested_weight / total, 1) if total else None,
            'applicable': len(applicable), 'tested': len(tested)}


def release_ready(checks):
    return bool(checks) and all(row['status'] in ('pass', 'excluded') for row in checks)


def render(data):
    checks = data['checks']
    score_checks(checks)
    ids = [row.get('id') for row in checks]
    if any(row.get('category') not in CATEGORIES for row in checks) or len(ids) != len(set(ids)):
        raise ValueError('Every scored requirement needs a known category and unique ID')
    grouped = {name: score_checks([c for c in checks if c.get('category') == name]) for name in CATEGORIES}
    total = round(sum((grouped[name]['readiness'] or 0) * weight / 100 for name, weight in CATEGORIES.items()), 1)
    esc = lambda value: html.escape(str(value), quote=True)
    def percent(value):
        return 'Not tested' if value is None else f'{value:g}%'
    categories_complete = all(grouped[name]['applicable'] for name in CATEGORIES)
    verdict = 'Local checks complete — deployment approval required' if categories_complete and release_ready(checks) else 'Not cleared for production'
    cards = ''.join(f'<article class="score"><span>{esc(name)}</span><strong>{percent(scores["readiness"])}</strong><progress aria-label="{esc(name)} readiness" max="100" value="{scores["readiness"] or 0}"></progress><small>{scores["tested"]} / {scores["applicable"]} checks exercised · {percent(scores["tested_pass_rate"])} tested pass rate</small></article>' for name, scores in grouped.items())
    users = data.get('users', {})
    counts = {s: sum(c['status'] == s for c in checks) for s in ['pass', 'fail', 'blocked', 'untested', 'excluded']}
    limitations = ''.join(f'<li>{esc(text)}</li>' for text in data.get('limitations', []))
    rows = [{**row, 'scoring': 'Scored requirement'} for row in checks] + [{**row, 'scoring': 'Supporting observation — not separately scored'} for row in data.get('observations', [])]
    payload = json.dumps(rows, ensure_ascii=True).replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')
    return '''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ERP System · Readiness report</title>
<style>
:root{color-scheme:light;--ink:#202328;--muted:#58616d;--line:#dde2e8;--paper:#f5f7fa;--accent:#ba4700;--green:#146b45;--red:#b02c36;--amber:#865600}*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif}aside{position:fixed;inset:16px auto 16px 16px;width:210px;padding:28px 22px;background:#1b1e23;color:#fff;border-radius:24px;display:flex;flex-direction:column;gap:28px}aside strong{display:block;font-size:20px;letter-spacing:-.4px}aside a{color:#d5dbe3;text-decoration:none;display:block;padding:11px 0}aside a:hover{color:#ffad75}aside small{margin-top:auto;color:#b4bdc8}main{max-width:1500px;margin-left:248px;padding:32px 36px 72px}header{display:flex;justify-content:space-between;align-items:flex-start;gap:24px;margin:0 0 26px}h1{font-size:34px;letter-spacing:-1px;line-height:1.15;margin:9px 0 14px}h2{font-size:23px;letter-spacing:-.5px;margin:0 0 18px}p{margin:8px 0 16px}.eyebrow{font-size:12px;font-weight:700;letter-spacing:1.5px;text-transform:uppercase;color:var(--accent)}.muted,small{color:var(--muted)}button,select,input{font:inherit;border:1px solid var(--line);border-radius:10px;background:#fff;color:var(--ink);padding:10px 13px}button{cursor:pointer}button:hover{background:#f0f2f5}:focus-visible{outline:2px solid var(--accent);outline-offset:3px}.hero{border:1px solid var(--line);background:#fff;border-radius:22px;padding:26px 30px;display:grid;grid-template-columns:180px 1fr;gap:25px;margin-bottom:22px}.overall strong{font-size:58px;line-height:1.1;letter-spacing:-2px;display:block}.overall small{display:block;margin-top:8px}.badge{display:inline-block;border-radius:7px;padding:3px 9px;font-size:12px;font-weight:700}.pass{background:#e5f5ec;color:var(--green)}.fail{background:#fce9eb;color:var(--red)}.blocked{background:#fff1d8;color:var(--amber)}.untested,.excluded{background:#edf0f4;color:#4d5665}.stats{display:flex;gap:15px;flex-wrap:wrap;margin-top:18px}.stats span{font-size:13px}.cards{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:15px;margin:20px 0 32px}.score{border:1px solid var(--line);background:#fff;border-radius:17px;padding:21px}.score span{font-weight:600}.score strong{display:block;font-size:30px;margin:10px 0}.score small{font-size:12px}progress{width:100%;height:6px;border:0;border-radius:20px;overflow:hidden;appearance:none;display:block;margin:12px 0;background:#e9edf1}progress::-webkit-progress-bar{background:#e9edf1}progress::-webkit-progress-value{background:var(--accent)}progress::-moz-progress-bar{background:var(--accent)}section.panel{border:1px solid var(--line);background:#fff;border-radius:20px;padding:26px;margin-top:24px}.filters{display:flex;gap:10px;flex-wrap:wrap;margin-bottom:18px}.filters label{font-size:12px;font-weight:600;display:grid;gap:5px}.filters input{min-width:230px}.table-wrap{overflow:auto}table{border-collapse:collapse;width:100%;font-size:13px}th{text-align:left;background:#f6f7f9;color:#4e5865;font-size:12px;text-transform:uppercase;letter-spacing:.6px;padding:12px}td{border-bottom:1px solid #e8ecf1;padding:15px 12px;vertical-align:top}td:first-child{min-width:230px}td:nth-child(3){min-width:280px}td small{display:block;margin-top:5px}details summary{cursor:pointer;font-weight:600}details p{margin:9px 0}ul{padding-left:20px}li{padding:5px 0}.metadata{font-size:12px;word-break:break-all}.callout{border-left:1px solid #d35a13;padding-left:16px;margin:18px 0}.empty{padding:25px;text-align:center;color:var(--muted)}footer{margin-top:30px;font-size:12px;color:var(--muted)}a{color:#235bb2}.status-row{margin:12px 0}.no-print{white-space:nowrap}@media(max-width:1100px){aside{width:175px}main{margin-left:195px;padding:26px 20px}.cards{grid-template-columns:repeat(2,minmax(0,1fr))}}@media(max-width:700px){aside{position:static;margin:12px;width:auto;display:block;padding:18px;border-radius:16px}aside>span{display:block;margin-top:6px}aside nav{display:flex;gap:20px;flex-wrap:wrap}aside small{display:none}main{margin:0;padding:15px}.hero{grid-template-columns:1fr;padding:22px}.cards{grid-template-columns:1fr}h1{font-size:29px}header{flex-wrap:wrap}.panel{padding:18px!important}.filters label,.filters input,.filters select{width:100%}.overall strong{font-size:48px}}@media print{aside,.no-print,.filters{display:none}main{margin:0;padding:0;max-width:none}body{background:#fff;font-size:12px}.cards{grid-template-columns:repeat(3,1fr)}.hero,.score,.panel{break-inside:avoid}td{font-size:12px}progress{print-color-adjust:exact}.table-wrap{overflow:visible}}
</style></head><body><aside><strong>ERP System</strong><span>Readiness review</span><nav aria-label="Report sections"><a href="#overview">Overview</a><a href="#checks">Test evidence</a><a href="#limits">Release gaps</a><a href="#method">Scoring method</a></nav><small>Local verification<br>Evidence before release</small></aside><main>
''' + f'''<header id="overview"><div><h1>{esc(data.get('title', 'Production readiness'))}</h1><p class="muted">{esc(data.get('subtitle', 'Native inventory and accounting application · multi-user functional review'))}</p></div><button class="no-print" onclick="window.print()">Print / Save PDF</button></header>
<div class="hero"><div class="overall"><strong>{total:g}<span style="font-size:22px;letter-spacing:0"> / 100</span></strong><small>Evidence-based readiness index</small></div><div><span class="badge blocked">{verdict}</span><p>{esc(data.get('summary', 'Checks are still being collected. Unverified requirements do not earn readiness credit.'))}</p><div class="stats"><span><b>{users.get('created',0)}</b> synthetic users created</span><span><b>{users.get('login_tested',0)}</b> logins verified</span><span><b>{users.get('concurrent_sessions',0)}</b> simultaneous sessions verified</span></div><div class="stats">''' + ''.join(f'<span class="badge {status}">{count} {status}</span>' for status,count in counts.items()) + f'''</div></div></div><div class="cards">{cards}</div>
<section class="panel" id="checks"><h2>What was actually tested</h2><p class="muted">Opening a page is separate from completing its workflow. Scored requirements determine the index. Supporting observations provide detail without inflating that score. {len(checks)} scored requirements and {len(data.get("observations", []))} supporting observations are listed below.</p><div class="filters"><label>Search evidence<input id="search" type="search" placeholder="Feature, role or finding"></label><label>Result<select id="status"><option value="">All results</option><option>pass</option><option>fail</option><option>blocked</option><option>untested</option><option>excluded</option></select></label><label>Category<select id="category"><option value="">All categories</option>{''.join(f'<option>{esc(c)}</option>' for c in CATEGORIES)}</select></label><label>Role<select id="role"><option value="">All roles</option></select></label></div><p id="shown" class="muted" aria-live="polite"></p><div class="table-wrap"><table><thead><tr><th>Feature / action</th><th>Result</th><th>Observation and evidence</th></tr></thead><tbody id="rows"></tbody></table></div></section>
<section class="panel" id="limits"><h2>Release gaps and limits</h2><ul>{limitations}</ul></section><section class="panel" id="method"><h2>How to read the scores</h2><p>Readiness is passed weight divided by all applicable requirement weight. Failed, blocked and untested checks earn zero. Tested pass rate excludes untested and blocked checks, so it must be read alongside coverage.</p><p>Category weights: functionality 25%, security and permissions 25%, data and real-time 20%, usability 10%, operations 10%, production deployment 10%. A category without evidence earns zero in the overall index. Exclusions require an explicit reason. The rubric uses equal weight for the listed requirements within each category; it is an assessment of this scope, not an exhaustive universal standard.</p><div class="callout">This is a test-readiness index, not a security certification or a probability that software is safe. Missing client-role enforcement, broken accounting invariants, unresolved serious security issues, or unverified production recovery prevent release regardless of the score.</div><details><summary>Tested source and environment</summary><p class="metadata">Image: {esc(data.get('image','Not recorded'))}</p><p class="metadata">Source: {esc(data.get('source','Not recorded'))}</p><p>Local synthetic scenarios. Administrator/operator checks are identified separately from staff checks. Browser sessions are not a load-capacity benchmark.</p></details></section><footer>Generated from the retained JSON evidence. No credentials are included. Deferred provider dashboard and payroll/HR are excluded from the agreed product scope.</footer>
<script id="check-data" type="application/json">{payload}</script>''' + '''
<script>
const checks=JSON.parse(document.getElementById('check-data').textContent), $=id=>document.getElementById(id);
const roles=[...new Set(checks.map(c=>c.role||'Operator'))].sort();for(const role of roles){const o=document.createElement('option');o.textContent=role;$('role').append(o)}
function text(tag,value,cls){const e=document.createElement(tag);e.textContent=value||'';if(cls)e.className=cls;return e}
function draw(){const q=$('search').value.toLowerCase();const selected=checks.filter(c=>(!$('status').value||c.status===$('status').value)&&(!$('category').value||c.category===$('category').value)&&(!$('role').value||(c.role||'Operator')===$('role').value)&&(!q||JSON.stringify(c).toLowerCase().includes(q)));$('rows').replaceChildren();for(const c of selected){const row=document.createElement('tr'),a=document.createElement('td'),b=document.createElement('td'),d=document.createElement('td');a.append(text('strong',c.action||c.title),text('small',`${c.area||c.category} · ${c.role||'Operator'}`),text('small',c.id),text('small',c.scoring));b.append(text('span',c.status,'badge '+c.status));d.append(text('div',c.observed||c.reason||'Not exercised'));const details=document.createElement('details');details.append(text('summary','Expected result & evidence'));details.append(text('p',c.expected||'See scenario specification'));for(const evidence of(Array.isArray(c.evidence)?c.evidence:[c.evidence]).filter(Boolean))details.append(text('small',typeof evidence==='string'?evidence:JSON.stringify(evidence)));d.append(details);row.append(a,b,d);$('rows').append(row)}$('shown').textContent=`Showing ${selected.length} of ${checks.length} evidence rows`;if(!selected.length){const row=document.createElement('tr'),td=text('td','No checks match these filters.','empty');td.colSpan=3;row.append(td);$('rows').append(row)}}
for(const id of ['search','status','category','role'])$(id).addEventListener('input',draw);draw();
</script></main></body></html>'''


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('input', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    data = json.loads(args.input.read_text(encoding='utf-8'))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(render(data), encoding='utf-8')
    print(f'Report written: {args.output}')
