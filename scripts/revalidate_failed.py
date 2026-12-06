"""Revalidate a rejected task on its exact bundled base. Preserve old evidence."""
import argparse,json,shutil,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from boundaryforge.real import synthesize
from boundaryforge.pipeline import dump,sha
from boundaryforge.runner import git,native

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('run',type=Path);p.add_argument('task');p.add_argument('--workers',type=int,default=2);p.add_argument('--seed',type=int,default=7);p.add_argument('--budget',type=int,default=96);p.add_argument('--trust-repo',action='store_true');a=p.parse_args()
    if not a.trust_repo:p.error('explicitly acknowledge trusted repository execution')
    root=a.run.resolve();summary=json.loads((root/'summary.json').read_text());prior=next(x for x in summary['tasks'] if x['task']==a.task)
    if prior['accepted']:p.error('refusing to overwrite accepted task')
    cfg=json.loads((root/'adapter.json').read_text());registry=json.loads((root/'capability_registry.json').read_text());candidate=next(x for x in registry['candidates'] if x['id']==a.task)
    archive=Path(__file__).resolve().parents[1]/'verification'/'preflight'/f'{root.name}_{a.task}_before_retry'
    if archive.exists():p.error('archive exists; choose fresh run')
    with tempfile.TemporaryDirectory(prefix='bf-retry-') as td:
        repo=Path(td)/'repo';git(repo.parent,'clone','--quiet',str(root/'baseline.bundle'),str(repo));git(repo,'checkout','--detach',summary['base_commit'])
        if git(repo,'rev-parse','HEAD')!=summary['base_commit']:raise ValueError('baseline mismatch')
        if native(repo,cfg)['code']:raise RuntimeError('native baseline failed')
        old=root/a.task;archive.mkdir(parents=True);shutil.copytree(old/'validation',archive/'validation',ignore=shutil.ignore_patterns('variants'));shutil.copyfile(root/'summary.json',archive/'summary_before.json');shutil.rmtree(old)
        try:report=synthesize(repo,old,cfg,candidate,a.seed,a.budget,a.workers)
        except Exception as exc:
            report={'task':a.task,'accepted':False,'error':str(exc)};dump(old/'validation/error.json',report)
        summary['tasks']=[report if x['task']==a.task else x for x in summary['tasks']];summary['accepted']=sum(x['accepted'] for x in summary['tasks']);summary.setdefault('revalidations',[]).append({'task':a.task,'prior_accepted':False,'new_accepted':report['accepted'],'archive':str(archive.relative_to(Path(__file__).resolve().parents[1]))});dump(root/'summary.json',summary)
        print(json.dumps({'task':a.task,'accepted':report['accepted'],'gates':report.get('gates',{}),'error':report.get('error')},indent=2));return 0 if report['accepted'] else 2
if __name__=='__main__':raise SystemExit(main())
