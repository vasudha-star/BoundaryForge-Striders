"""Repository-native iterator feature factory. Trusted repositories only."""
import json, random, shutil, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from . import itergrammar as g, iterprobe
from .pipeline import dump, sha, test_run
from .runner import run, git, clone, native
ROOT=Path(__file__).resolve().parent.parent
PROBE=Path(iterprobe.__file__).read_text(encoding='utf-8')


def request(repo,cfg,candidate,cases,oracle=False):
    data={'module':cfg['module'],'function':candidate['function'],'kind':candidate['rule'],'cases':cases}
    program=PROBE if not oracle else f'''import sys,json
sys.path.append({str(ROOT)!r})
from boundaryforge.itergrammar import oracle
r=json.load(sys.stdin)
print(json.dumps([oracle(r['module'],r['function'],r['kind'],c) for c in r['cases']],ensure_ascii=False))'''
    res=run([sys.executable,'-c',program],repo,timeout=30,input_text=json.dumps(data,ensure_ascii=False))
    if res['code']: raise RuntimeError(f"probe infrastructure failure {res['code']}: {res['stderr'][:500]}")
    v=json.loads(res['stdout'])
    if len(v)!=len(cases):raise ValueError('probe response count')
    return v


def frozen(base,cfg,c,seed):
    cases=g.cases_for(c['rule'],seed,c.get('profile','default'))
    if c.get('companion'):
        cases += [{**case,'public_module':'toolz.curried'} for case in cases]
    a=request(base,cfg,c,cases,True);b=request(base,cfg,c,cases,True)
    if a!=b:raise ValueError('unstable baseline oracle')
    return [{**x,'expected':y} for x,y in zip(cases,a,strict=True)]


def key(c):return json.dumps({k:v for k,v in c.items() if k not in ('kind','expected')},sort_keys=True)
def uniq(cases):
    seen=set();out=[]
    for c in cases:
        k=key(c)
        if k not in seen:seen.add(k);out.append(c)
    return out


def choose(cases,budget,seed):
    rng=random.Random(seed); shuffled=list(cases);rng.shuffle(shuffled)
    groups={k:[c for c in shuffled if c['kind']==k] for k in ('change','preservation','interaction')}
    if not all(groups.values()):raise ValueError('missing witness category')
    important=[c for c in cases if 'consume' in c or c['expected']=={'error':'ValueError'} or any('count' in str(m) for m in c.get('iterators',{}).values())]
    public={}
    for c in cases:
        if c.get('public_module'):
            public.setdefault((c['kind'],tuple(sorted(c['kwargs'])),bool(c['expected'].get('value'))),c)
    important+=list(public.values())
    shape={}
    for c in shuffled:
        k=(c['kind'],c.get('public_module'),tuple(sorted(c.get('iterators',{}).items())),tuple((k,str(v)) for k,v in sorted(c['kwargs'].items())),tuple(type(a).__name__ for a in c['args']),'error' in c['expected'],bool(c['expected'].get('value')))
        shape.setdefault(k,c)
    # Independent of candidate implementations and mutation results.
    chosen=uniq(important+sum([v[:budget//5] for v in groups.values()],[])+list(shape.values())+shuffled)[:budget]
    feat=[c for c in shuffled if c['kind']!='preservation']
    n=min(len(chosen),len(feat),len(shuffled))
    if n<24:raise ValueError('insufficient comparative cases')
    # Balanced mixed sampling across categories without guard/shape prioritization.
    quota=max(1,n//3)
    mixed=uniq(sum([v[:quota] for v in groups.values()],[])+shuffled)[:n]
    return {'witness':chosen[:n],'feature_only':feat[:n],'mixed':mixed,'unstructured':shuffled[:n]}


def compare(cases,values):
    bad=[{'index':i,'kind':c['kind'],'input':{k:v for k,v in c.items() if k!='expected'},'expected':c['expected'],'actual':v} for i,(c,v) in enumerate(zip(cases,values,strict=True)) if c['expected']!=v]
    return {'cases':len(cases),'mismatches':len(bad),'examples':bad[:8]}


def test_source(cfg,c,cas):
    helper=PROBE.rsplit("if __name__ == '__main__':",1)[0]
    return helper+f'''\nimport unittest
CASES=json.loads({json.dumps(cas,ensure_ascii=False)!r})
class FeatureTests(unittest.TestCase):
    def test_contract(self):
        for i,c in enumerate(CASES):
            with self.subTest(case=i,kind=c['kind']):
                self.assertEqual(observe({cfg['module']!r},{c['function']!r},c),c['expected'])
if __name__=='__main__':
    unittest.main()
'''


def variant(base,out,cfg,c,name,plans,held,tests):
    with tempfile.TemporaryDirectory(prefix='bf-real-variant-') as td:
        repo=clone(base,Path(td)/'repo');p=repo/cfg['file'];p.write_text(g.compile_patch(p.read_text(encoding='utf-8'),c,name),encoding='utf-8')
        # A signature extension can require companion changes in the native public API.
        if c.get('companion'):
            target=(repo/c['companion']).resolve()
            if not target.is_relative_to(repo.resolve()) or not target.is_file():raise ValueError('invalid companion source')
            text=target.read_text(encoding='utf-8');marker='    '+c['function']+',\n'
            if marker not in text:raise ValueError('native curried import not found')
            text=text.replace(marker,'',1)
            if '\ndel toolz\n' not in text:raise ValueError('native curried namespace cleanup not found')
            text=text.replace('\ndel toolz\n',f"\n{c['function']} = toolz.curry(toolz.{c['function']})\n\ndel toolz\n",1)
            target.write_text(text,encoding='utf-8')
        diff=run(['git','diff','--binary','HEAD'],repo)
        if diff['code']:raise RuntimeError(diff['stderr'])
        patch=diff['stdout']
        if not patch.strip():raise ValueError('empty patch')
        p=out/('reference/implementation.patch' if name=='reference' else f'validation/variants/{name}.patch');p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(patch.encode('utf-8'))
        n=native(repo,cfg)
        if n['code'] not in (0,1):raise RuntimeError(f"native infrastructure failure {n['code']}: {n['stdout'][-1500:]} {n['stderr'][-500:]}")
        h=compare(held,request(repo,cfg,c,held)); cs={k:compare(v,request(repo,cfg,c,v)) for k,v in plans.items()};ts={k:test_run(repo,src) for k,src in tests.items()}
        if any(t['code'] not in (0,1) for t in ts.values()) or any((ts[k]['code']==0)!=(cs[k]['mismatches']==0) for k in plans):raise RuntimeError('test/probe infrastructure disagreement')
        mismatch=h['mismatches']+sum(x['mismatches'] for x in cs.values())
        label='invalid_sampled' if mismatch else ('valid_sampled' if n['code']==0 else 'unknown')
        row={'variant':name,'phase':'reserved_operator' if name in ('interaction','eager') else 'development','label':label,'native_pass':n['code']==0,'heldout_mismatches':h['mismatches'],'sample_mismatches':cs['witness']['mismatches'],**{k+'_pass':v['code']==0 for k,v in ts.items()}}
        logs={'native':n,'tests':ts,'heldout':h,'comparisons':cs}
        if name=='reference':
            logs['repeats']=[test_run(repo,tests['witness']) for _ in range(2)]
            with tempfile.TemporaryDirectory(prefix='bf-real-reapply-') as rt:
                fresh=clone(base,Path(rt)/'repo');a=run(['git','apply',str(p.resolve())],fresh);logs['patch_replay']={'apply':a,'native':native(fresh,cfg) if a['code']==0 else None,'tests':test_run(fresh,tests['witness']) if a['code']==0 else None}
        return row,logs


def synthesize(base,out,cfg,c,seed,budget,workers):
    started=time.monotonic();out.mkdir(parents=True,exist_ok=False);rule=g.RULES[c['rule']]
    (out/'requirements.md').write_text(g.requirements(c,cfg['module']),encoding='utf-8')
    pool=frozen(base,cfg,c,seed);dev_keys={key(x) for x in pool};held=[x for x in frozen(base,cfg,c,seed+100003) if key(x) not in dev_keys]
    if not held:raise ValueError('no distinct holdout cases')
    plans=choose(pool,budget,seed)
    dump(out/'behavioral_contract.json',{'candidate':c,'rule':rule.spec(),'scope':'public iterator API; finite fixtures and bounded guarded-lazy probes','oracle_source':'pinned baseline + independently implemented transformation semantics','limitations':'adapter-declared semantic eligibility; sampled, not formal verification'})
    dump(out/'oracle/witnesses.json',plans);dump(out/'oracle/development_pool.json',pool);dump(out/'validation/heldout_inputs.json',held)
    tests={k:test_source(cfg,c,v) for k,v in plans.items()}
    for k,src in tests.items():
        p=out/('tests/test_generated.py' if k=='witness' else f'validation/test_{k}.py');p.parent.mkdir(parents=True,exist_ok=True);p.write_text(src,encoding='utf-8')
    freeze={str(p.relative_to(out)):sha(p) for p in [out/'requirements.md',out/'behavioral_contract.json',out/'oracle/witnesses.json',out/'tests/test_generated.py',out/'validation/heldout_inputs.json']};dump(out/'oracle/frozen_hashes.json',freeze)
    b=compare(plans['witness'],request(base,cfg,c,plans['witness']));bt=test_run(base,tests['witness'])
    preserved=[x for x in pool if x['kind']=='preservation' and rule.option not in x['kwargs']];legacy=compare(preserved,request(base,cfg,c,preserved))
    enabled=[x for x in pool if x['kind']!='preservation' and rule.option in x['kwargs'] and x['expected']!={'error':'ValueError'}]
    original=[{**x,'kwargs':{k:v for k,v in x['kwargs'].items() if k!=rule.option}} for x in enabled];delta=compare(enabled,request(base,cfg,c,original))
    names=['reference','alternative','missing','partial','default_changed','interaction','eager']
    def work(name):
        try:return variant(base,out,cfg,c,name,plans,held,tests)
        except Exception as e:return {'variant':name,'label':'unknown','error':str(e)},{'infrastructure_error':str(e)}
    with ThreadPoolExecutor(max_workers=workers) as ex:results=list(ex.map(work,names))
    matrix=[r for r,_ in results];logs={r['variant']:l for r,l in results};logs['baseline']={'witness':bt,'comparison':b,'legacy':legacy,'feature_delta':delta};by={r['variant']:r for r in matrix};ref=by['reference'];alt=by['alternative'];invalid=[r for r in matrix if r['label']=='invalid_sampled' and r['variant'] not in ('reference','alternative')];valid=[r for r in (ref,alt) if r['label']=='valid_sampled']
    def acc(r,k):return r.get('native_pass',False) and r.get(k+'_pass',False)
    def suite_acc(r,k):return r.get(k+'_pass',False)
    scores={k:{'invalid_detected':sum(not acc(r,k) for r in invalid),'invalid_total':len(invalid),'valid_accepted':sum(acc(r,k) for r in valid),'valid_total':len(valid),'reserved_detected':sum(not acc(r,k) for r in invalid if r.get('phase')=='reserved_operator'),'reserved_total':sum(r.get('phase')=='reserved_operator' for r in invalid),'suite_only_invalid_detected':sum(not suite_acc(r,k) for r in invalid),'suite_only_valid_accepted':sum(suite_acc(r,k) for r in valid),'suite_only_reserved_detected':sum(not suite_acc(r,k) for r in invalid if r.get('phase')=='reserved_operator')} for k in plans}
    replay=logs.get('reference',{}).get('patch_replay',{})
    gates={'baseline_legacy_pass':legacy['mismatches']==0,'baseline_feature_rejected':b['mismatches']>0 and bt['code']==1,'nontrivial_feature_delta':delta['mismatches']>0,'reference_pass':ref.get('label')=='valid_sampled' and acc(ref,'witness'),'alternative_pass':alt.get('label')=='valid_sampled' and acc(alt,'witness'),'missing_rejected':by['missing'].get('label')=='invalid_sampled' and not acc(by['missing'],'witness'),'no_infrastructure_failures':all(r['label']!='unknown' for r in matrix),'verified_faults_rejected':len(invalid)>0 and scores['witness']['invalid_detected']==len(invalid),'repeatable':len(logs.get('reference',{}).get('repeats',[]))==2 and all(x['code']==0 for x in logs['reference']['repeats']),'patch_replay':all(replay.get(k) and replay[k]['code']==0 for k in ('apply','native','tests')),'frozen_oracle_unchanged':all(sha(out/p)==h for p,h in freeze.items())}
    report={'task':c['id'],'accepted':all(gates.values()),'rule':rule.kind,'gates':gates,'matrix':matrix,'scores':scores,'development_pool':len(pool),'distinct_heldout_inputs':len(held),'test_budget':len(plans['witness']),'elapsed_seconds':round(time.monotonic()-started,3),'limitations':['adapter-declared eligibility','constructed variants and oracle-bounded labels; no independent human review','reserved operators not used to select tests, but authors know them','same-oracle sampling comparison, not external task factory reproduction']}
    dump(out/'validation/execution_logs.json',logs);dump(out/'validation/quality_report.json',report)
    dump(out/'metadata.json',{'task_id':c['id'],'base_commit':git(base,'rev-parse','HEAD'),'python':sys.version,'provider':'iterator-grammar','seed':seed,'format':'boundaryforge-internal-v2 (not organizer-certified)','reference_patch':'reference/implementation.patch','test_file':'tests/test_generated.py','baseline_bundle':'../baseline.bundle','bundle_sha256':sha(out.parent/'baseline.bundle'),'adapter_sha256':sha(out.parent/'adapter.json'),'native_test_command':[sys.executable,*cfg['native_tests']],'accepted':report['accepted'],'sha256':{str(p.relative_to(out)):sha(p) for p in sorted(out.rglob('*')) if p.is_file()}})
    return report


def factory(out,source=None,adapter=None,seed=7,budget=96,limit=5,workers=2,only_functions=None):
    out=Path(out).resolve();source=Path(source or ROOT/'real_sources/toolz_snapshot').resolve();adapter=Path(adapter or ROOT/'adapters/toolz.json').resolve();cfg=json.loads(adapter.read_text(encoding='utf-8'))
    if out.exists() or out.is_relative_to(source):raise ValueError('choose a new output outside the repository')
    if budget<32 or workers<1 or limit<1:raise ValueError('budget >=32, workers >=1, limit >=1')
    out.mkdir(parents=True)
    with tempfile.TemporaryDirectory(prefix='bf-real-base-') as td:
        base=Path(td)/'repo'
        if (source/'.git').exists():
            if git(source,'status','--porcelain'):raise ValueError('dirty Git checkout')
            clone(source,base);git(base,'checkout','--detach',git(source,'rev-parse','HEAD'));provenance={'source':'user supplied Git checkout','base_kind':'provided_git_commit'}
        elif source in (ROOT/'real_sources/toolz_snapshot',ROOT/'real_sources/networkx_snapshot'):
            name=source.name.removesuffix('_snapshot')
            provenance=json.loads((ROOT/f'real_sources/{name}_provenance.json').read_text(encoding='utf-8'))
            for item in provenance['files']:
                if sha(source/item['path'])!=item['sha256']:raise ValueError('source hash mismatch '+item['path'])
            shutil.copytree(source,base,ignore=shutil.ignore_patterns('__pycache__','.pytest_cache','*.pyc'));git(base,'init','-q');git(base,'add','.');git(base,'-c','user.name=BoundaryForge','-c','user.email=snapshot@example.invalid','commit','-qm',f"Unmodified {provenance['name']} {provenance['version']} release snapshot");provenance['base_kind']='local_release_snapshot_commit'
        else:raise ValueError('external source must be a clean Git checkout')
        f=(base/cfg['file']).resolve()
        if not f.is_relative_to(base) or not f.is_file():raise ValueError('invalid adapter file')
        if not cfg['native_tests'] or not all(isinstance(x,str) for x in cfg['native_tests']):raise ValueError('invalid test command')
        importcheck=run([sys.executable,'-c',f'import importlib; print(importlib.import_module({cfg["module"]!r}).__file__)'],base)
        if importcheck['code'] or not Path(importcheck['stdout'].strip()).resolve().is_relative_to(base.resolve()):raise RuntimeError('target module did not import from pinned repository')
        dump(out/'import_check.json',{'module':cfg['module'],'source_relative':Path(importcheck['stdout'].strip()).resolve().relative_to(base.resolve()).as_posix()})
        baseline=native(base,cfg);dump(out/'baseline_native.json',baseline)
        if baseline['code']:raise RuntimeError('native baseline failed; inspect baseline_native.json')
        git(base,'bundle','create',str(out/'baseline.bundle'),'HEAD');provenance['snapshot_commit']=git(base,'rev-parse','HEAD');provenance['bundle_sha256']=sha(out/'baseline.bundle');dump(out/'provenance.json',provenance);dump(out/'adapter.json',cfg)
        candidates=g.discover(f.read_text(encoding='utf-8'),cfg['capabilities'])
        if only_functions:
            wanted=set(only_functions)
            candidates=[c for c in candidates if c['function'] in wanted or c['id'] in wanted]
            if not candidates:raise ValueError('no matching capabilities discovered for selection')
        dump(out/'capability_registry.json',{'repository':cfg['name'],'candidates':candidates});reports=[]
        for c in candidates[:limit]:
            try:r=synthesize(base,out/c['id'],cfg,c,seed,budget,workers)
            except Exception as e:r={'task':c['id'],'accepted':False,'error':str(e)};dump(out/c['id']/'validation/error.json',r)
            reports.append(r);print(f"{c['id']}: {'ACCEPTED' if r['accepted'] else 'REJECTED'}",flush=True)
        summary={'base_commit':git(base,'rev-parse','HEAD'),'repository':cfg['name'],'provider':'iterator-grammar','attempted':len(reports),'accepted':sum(r['accepted'] for r in reports),'tasks':reports,'baseline_tests':baseline['stdout']};dump(out/'summary.json',summary);return summary


def replay(task,patch=None):
    task=Path(task).resolve();meta=json.loads((task/'metadata.json').read_text(encoding='utf-8'))
    for rel,h in meta['sha256'].items():
        p=(task/rel).resolve()
        if not p.is_relative_to(task) or not p.is_file() or sha(p)!=h:raise ValueError('artifact hash mismatch '+rel)
    for f,k in [('baseline.bundle','bundle_sha256'),('adapter.json','adapter_sha256')]:
        if sha(task.parent/f)!=meta[k]:raise ValueError('bundle/adapter hash mismatch')
    cfg=json.loads((task.parent/'adapter.json').read_text(encoding='utf-8'));c=json.loads((task/'behavioral_contract.json').read_text(encoding='utf-8'))['candidate'];patch=Path(patch or task/meta['reference_patch']).resolve()
    with tempfile.TemporaryDirectory(prefix='bf-real-replay-') as td:
        repo=Path(td)/'repo';git(repo.parent,'clone','--quiet',str(task.parent/'baseline.bundle'),str(repo));git(repo,'checkout','--detach',meta['base_commit']);stat=run(['git','apply','--numstat',str(patch)],repo)
        allowed={cfg['file']} | ({c['companion']} if c.get('companion') else set())
        if stat['code'] or not stat['stdout'].strip() or any(x.split('\t')[-1] not in allowed for x in stat['stdout'].splitlines()):raise ValueError('patch modifies disallowed path')
        git(repo,'apply','--check',str(patch));git(repo,'apply',str(patch));cases=json.loads((task/'oracle/witnesses.json').read_text(encoding='utf-8'))['witness'];vals=request(repo,cfg,c,cases);groups={}
        for kind in ('change','preservation','interaction'):
            ix=[i for i,x in enumerate(cases) if x['kind']==kind];groups[kind]=compare([cases[i] for i in ix],[vals[i] for i in ix])
        n=native(repo,cfg);t=test_run(repo,(task/meta['test_file']).read_text(encoding='utf-8'));return {'task':meta['task_id'],'base_commit':meta['base_commit'],'pass':n['code']==t['code']==0,'patch_sha256':sha(patch),'groups':groups,'native':n,'tests':t}
