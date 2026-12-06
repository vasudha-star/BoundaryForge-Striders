import argparse, json, sys
from pathlib import Path
from .pipeline import factory

def main():
    p=argparse.ArgumentParser(prog='boundaryforge',description='Oracle-first feature task factory')
    sub=p.add_subparsers(dest='command',required=True)
    demo=sub.add_parser('demo',help='Run offline bundled catalog example')
    generate=sub.add_parser('generate',help='Generate for an explicitly configured trusted Git repository')
    generate.add_argument('--repo',type=Path,required=True); generate.add_argument('--adapter',type=Path,required=True)
    generate.add_argument('--trust-repo',action='store_true',help='Acknowledge local code execution and provider source disclosure')
    for s in (demo,generate):
        s.add_argument('--out',type=Path,required=True); s.add_argument('--seed',type=int,default=7); s.add_argument('--budget',type=int,default=36); s.add_argument('--limit',type=int,default=4)
    replay_cmd=sub.add_parser('replay',help='Replay packaged reference or evaluate a candidate patch')
    replay_cmd.add_argument('task',type=Path); replay_cmd.add_argument('--patch',type=Path); replay_cmd.add_argument('--trust-repo',action='store_true')
    replay_cmd.add_argument('--report',type=Path)
    export_cmd=sub.add_parser('export',help='Export accepted task using explicit file mapping')
    export_cmd.add_argument('task',type=Path); export_cmd.add_argument('--mapping',type=Path,required=True); export_cmd.add_argument('--out',type=Path,required=True)
    report_cmd=sub.add_parser('report',help='Generate static HTML report from an executed run')
    report_cmd.add_argument('run',type=Path); report_cmd.add_argument('--out',type=Path,required=True)
    real_cmd=sub.add_parser('real',help='Generate iterator tasks from Toolz or a compatible Git checkout')
    real_cmd.add_argument('--preset',choices=['toolz','networkx'],default='toolz'); real_cmd.add_argument('--repo',type=Path); real_cmd.add_argument('--adapter',type=Path)
    real_cmd.add_argument('--out',type=Path,required=True); real_cmd.add_argument('--seed',type=int,default=7)
    real_cmd.add_argument('--budget',type=int,default=96); real_cmd.add_argument('--limit',type=int,default=5)
    real_cmd.add_argument('--workers',type=int,default=2); real_cmd.add_argument('--trust-repo',action='store_true')
    real_cmd.add_argument('--functions',nargs='+',help='Optional subset of capability function names to synthesize')
    model_cmd=sub.add_parser('model-eval',help='Optional live model attempt on an accepted real task')
    model_cmd.add_argument('task',type=Path);model_cmd.add_argument('--out',type=Path,required=True);model_cmd.add_argument('--trust-repo',action='store_true');model_cmd.add_argument('--allow-source-disclosure',action='store_true')
    click_cmd=sub.add_parser('click',help='Generate 5 Click tasks from official pallets/click checkout')
    click_cmd.add_argument('--repo',type=Path);click_cmd.add_argument('--adapter',type=Path)
    click_cmd.add_argument('--out',type=Path,required=True);click_cmd.add_argument('--seed',type=int,default=2026)
    click_cmd.add_argument('--rules',nargs='+',help='Optional subset of Click rule IDs to synthesize')
    click_cmd.add_argument('--harbor-out',type=Path,help='Optional tasks/ directory for Harbor v0.25.0 export')
    harbor_cmd=sub.add_parser('harbor-export',help='Export accepted Click run or task to Harbor v0.25.0 format')
    harbor_cmd.add_argument('source',type=Path);harbor_cmd.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    if args.command=='click':
        from .click_factory import generate_click_tasks
        from .harbor_exporter import export_harbor_run
        root=Path(__file__).resolve().parent.parent
        source=args.repo or root/'real_sources'/'click_upstream'
        adapter=args.adapter or root/'adapters'/'click.json'
        summary=generate_click_tasks(source,adapter,args.out,seed=args.seed,only_rules=args.rules)
        if args.harbor_out:
            export_harbor_run(args.out,args.harbor_out,force=True)
        print(json.dumps({k:summary[k] for k in ('attempted','accepted','base_commit')},indent=2))
        return 0 if summary['accepted'] else 2
    if args.command=='harbor-export':
        from .harbor_exporter import export_harbor_run, export_harbor_task
        if (args.source/'summary.json').is_file():
            paths=export_harbor_run(args.source,args.out,force=True)
            print(json.dumps({'exported':[str(x) for x in paths]},indent=2))
        else:
            path=export_harbor_task(args.source,args.out,force=True)
            print(json.dumps({'exported':str(path)},indent=2))
        return 0
    if args.command=='model-eval':
        if not (args.trust_repo and args.allow_source_disclosure):p.error('requires --trust-repo and --allow-source-disclosure')
        from .model_eval import evaluate
        try:
            result=evaluate(args.task,args.out);print(json.dumps(result,indent=2));return 0 if result['pass'] else 2
        except Exception as e:
            print(f'BoundaryForge model evaluation error: {e}',file=sys.stderr);return 1
    if args.command=='real':
        from .real import factory as real_factory
        if args.repo and (not args.trust_repo or not args.adapter): p.error('external repository requires --adapter and --trust-repo')
        try:
            root=Path(__file__).resolve().parent.parent
            source=args.repo or root/'real_sources'/f'{args.preset}_snapshot'
            adapter=args.adapter or root/'adapters'/f'{args.preset}.json'
            result=real_factory(args.out,source,adapter,args.seed,args.budget,args.limit,args.workers,args.functions)
            print(json.dumps({k:result[k] for k in ('attempted','accepted','base_commit')},indent=2))
            return 0 if result['accepted'] else 2
        except Exception as e:
            print(f'BoundaryForge error: {e}',file=sys.stderr);return 1
    if args.command=='report':
        from .report import render_report
        render_report(args.run,args.out); return 0
    if args.command=='export':
        from .exporter import export
        export(args.task,args.mapping,args.out); return 0
    if args.command=='replay':
        from .replay import replay
        if not args.trust_repo: p.error('replay executes repository code; use --trust-repo only for trusted artifacts')
        meta=json.loads((args.task/'metadata.json').read_text(encoding='utf-8'))
        if meta.get('provider')=='iterator-grammar':
            from .real import replay
        result=replay(args.task,args.patch)
        if args.report: args.report.write_text(json.dumps(result,indent=2),encoding='utf-8')
        print(json.dumps(result,indent=2)); return 0 if result['pass'] else 2
    if args.command=='generate' and not args.trust_repo: p.error('external code execution requires --trust-repo (local checkout is NOT a sandbox)')
    if args.budget<12 or args.limit<1: p.error('budget >= 12 and limit >= 1 required')
    demo_path=Path(__file__).resolve().parent.parent/'demo_repo'
    try:
        summary=factory(demo_path if args.command=='demo' else args.repo,demo_path/'adapter.json' if args.command=='demo' else args.adapter,args.out,'demo' if args.command=='demo' else 'llm',args.seed,args.budget,args.limit)
    except Exception as e:
        print(f'BoundaryForge error: {e}',file=sys.stderr); return 1
    print(json.dumps({k:summary[k] for k in ('attempted','accepted','base_commit')},indent=2)); return 0 if summary['accepted'] else 2

if __name__=='__main__': raise SystemExit(main())
