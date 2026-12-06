"""Reproduce an accepted task or score a user-supplied candidate patch."""
import json, sys, tempfile
from pathlib import Path
from .pipeline import sha, test_run, test_source, compare, dump
from .runner import git, run, native, probe


def replay(task:Path, patch:Path|None=None):
    task=task.resolve(); meta=json.loads((task/'metadata.json').read_text(encoding='utf-8'))
    for rel,expected in meta['sha256'].items():
        p=(task/rel).resolve()
        if not p.is_relative_to(task) or not p.is_file() or sha(p)!=expected: raise ValueError(f'artifact hash mismatch: {rel}')
    cfg=json.loads((task.parent/'adapter.json').read_text(encoding='utf-8'))
    bundle=task.parent/'baseline.bundle'; patch=(patch or task/meta['reference_patch']).resolve()
    with tempfile.TemporaryDirectory(prefix='bf-score-') as td:
        repo=Path(td)/'repo'
        result=run(['git','clone','--quiet',str(bundle),str(repo)],Path(td))
        if result['code']: raise RuntimeError(result)
        git(repo,'checkout','--detach',meta['base_commit'])
        if git(repo,'rev-parse','HEAD')!=meta['base_commit']: raise ValueError('base version mismatch')
        # Never allow candidate patches to alter the test harness or original tests.
        stat=run(['git','apply','--numstat',str(patch)],repo)
        if stat['code']: raise ValueError(f'invalid patch: {stat}')
        allowed={cfg['file'],*cfg.get('context_files',[])}
        for line in stat['stdout'].splitlines():
            if line.split('\t')[-1] not in allowed: raise ValueError('patch changes disallowed path: '+line)
        applied=run(['git','apply','--check',str(patch)],repo)
        if applied['code']: raise RuntimeError(applied)
        applied=run(['git','apply',str(patch)],repo)
        if applied['code']: raise RuntimeError(applied)
        witnesses=json.loads((task/'oracle/witnesses.json').read_text(encoding='utf-8'))['witness']
        actual=probe(repo,cfg,witnesses)
        groups={}
        for kind in ('change','preservation','interaction'):
            indices=[i for i,c in enumerate(witnesses) if c['kind']==kind]
            groups[kind]=compare([witnesses[i] for i in indices],[actual[i] for i in indices])
        n=native(repo,cfg); t=test_run(repo,(task/meta['test_file']).read_text(encoding='utf-8'))
        return {'task':meta['task_id'],'base_commit':meta['base_commit'],'patch_sha256':sha(patch),'pass':n['code']==t['code']==0,'native':n,'tests':t,'groups':groups}
