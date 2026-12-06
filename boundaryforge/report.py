"""Self-contained static HTML report generated from actual JSON evidence."""
import html, json
from pathlib import Path

def esc(v): return html.escape(str(v),quote=True)

def render_report(run_dir:Path,output:Path):
    run_dir=run_dir.resolve(); data=json.loads((run_dir/'summary.json').read_text(encoding='utf-8'))
    sections=[]
    for task in data['tasks']:
        name=task['task']; status='Accepted' if task['accepted'] else 'Rejected'; folder=run_dir/name
        rows=[]
        has_unstructured=any('unstructured_pass' in v for v in task.get('matrix',[]))
        for v in task.get('matrix',[]):
            def cell(k): return 'PASS' if v.get(k) is True else 'FAIL' if v.get(k) is False else '—'
            cols=[v['variant'],v['label'],cell('native_pass'),cell('witness_pass'),cell('feature_only_pass'),cell('mixed_pass')]
            if has_unstructured: cols.append(cell('unstructured_pass'))
            cols.append(v.get('heldout_mismatches','—'))
            rows.append('<tr>'+''.join(f'<td>{esc(x)}</td>' for x in cols)+'</tr>')
        gates=''.join(f'<li>{esc(k)}: <b>{"PASS" if v else "FAIL"}</b></li>' for k,v in task.get('gates',{}).items())
        has_suite=any('suite_only_invalid_detected' in v for v in task.get('scores',{}).values())
        scores=''.join(f'<tr><td>{esc(k)}</td><td>{v["invalid_detected"]}/{v["invalid_total"]}</td>' + (f'<td>{v.get("suite_only_invalid_detected","—")}/{v["invalid_total"]}</td>' if has_suite else '') + f'<td>{v["valid_accepted"]}/{v["valid_total"]}</td></tr>' for k,v in task.get('scores',{}).items())
        details=[]
        for title,file in [('Requirements','requirements.md'),('Behavioral contract','behavioral_contract.json'),('Reference patch','reference/implementation.patch')]:
            p=folder/file
            if p.is_file(): details.append(f'<details><summary>{esc(title)}</summary><pre>{esc(p.read_text(encoding="utf-8"))}</pre></details>')
        unstruct_th='<th>Unstructured</th>' if has_unstructured else ''
        suite_th='<th>Suite-only rejected</th>' if has_suite else ''
        sections.append(f'<section><h2>{esc(name)} <span class="{"ok" if task["accepted"] else "bad"}">{status}</span></h2><p>{esc(task.get("error",""))}</p><h3>Admission gates</h3><ul>{gates}</ul><h3>Executed implementation matrix</h3><div class="scroll"><table><thead><tr><th>Variant</th><th>Observed label</th><th>Native</th><th>Witness</th><th>Feature-only</th><th>Mixed</th>{unstruct_th}<th>Held-out mismatches</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div><h3>Sampling comparison (actual counts)</h3><table><tr><th>Method</th><th>Invalid rejected (+native)</th>{suite_th}<th>Sampled valid accepted</th></tr>{scores}</table>{"".join(details)}</section>')
    body=f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>BoundaryForge | Execution evidence</title><style>
    *{{box-sizing:border-box}}body{{margin:0;background:#f4f6fa;color:#17253a;font:16px/1.55 system-ui,sans-serif}}main{{max-width:1100px;margin:auto;padding:32px 20px}}h1{{font-size:2.4rem;margin:0}}h2{{font-size:1.45rem;margin:0}}h3{{font-size:1.05rem;margin-top:24px}}header{{border-bottom:3px solid #2563eb;padding-bottom:20px}}.metrics{{display:flex;flex-wrap:wrap;gap:12px;margin:20px 0}}.metric{{flex:1;background:white;border:1px solid #dce2eb;border-radius:10px;padding:18px;min-width:130px}}.metric strong{{display:block;font-size:2rem}}section{{background:white;border:1px solid #dce2eb;border-radius:12px;padding:22px;margin:20px 0}}.ok{{color:#166534}}.bad{{color:#991b1b}}h2 span{{font-size:.85rem;margin-left:12px}}table{{border-collapse:collapse;width:100%;font-size:.86rem}}td,th{{text-align:left;padding:8px;border-bottom:1px solid #dce2eb}}th{{background:#eef2f8}}.scroll{{overflow:auto}}pre{{white-space:pre-wrap;overflow-wrap:anywhere;background:#eef2f8;padding:14px;border-radius:6px;font-size:.85rem}}details{{margin:10px 0}}summary{{cursor:pointer;font-weight:600}}code{{overflow-wrap:anywhere}}.note{{color:#4b5870;font-size:.93rem}}
    </style></head><body><main><header><h1>BoundaryForge</h1><p>Oracle-first feature task synthesis • executed evidence</p><code>Base commit: {esc(data['base_commit'])}</code></header><div class="metrics"><div class="metric">Attempted<strong>{data['attempted']}</strong></div><div class="metric">Accepted<strong>{data['accepted']}</strong></div><div class="metric">Rejected<strong>{data['attempted']-data['accepted']}</strong></div></div><p class="note">These are measured results on {esc(data.get("repository", "the included catalog fixture"))}, not frontier model performance or proof of research superiority. Variant labels are bounded observations; the mixed and feature-only comparisons share the same oracle.</p>{''.join(sections)}<footer class="note">See the JSON execution logs for reproduction details and counterexamples.</footer></main></body></html>'''
    output.parent.mkdir(parents=True,exist_ok=True); output.write_text(body,encoding='utf-8')
