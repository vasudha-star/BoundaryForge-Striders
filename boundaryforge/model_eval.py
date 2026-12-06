"""Optional live coding-agent evaluation. No API is called unless explicitly requested."""
import ast,json,os,sys,tempfile,urllib.request
from pathlib import Path
from .runner import git,run
from .real import replay
from .pipeline import dump,sha


def prompt_for(task,repo,allowed):
    # Never include frozen expected outputs, hidden tests, or reference patch.
    return ("Implement the following public feature requirements in the existing source. "
            "Return only JSON: {\"files\": {\"relative/path.py\": \"complete file contents\"}}. "
            "Edit only the provided source files. Do not edit tests or dependencies.\n\n"
            +(task/'requirements.md').read_text(encoding='utf-8')+'\n\n'
            +'\n\n'.join('FILE '+p+'\n'+(repo/p).read_text(encoding='utf-8') for p in allowed))


def evaluate(task,out):
    task=Path(task).resolve();out=Path(out).resolve()
    if out.exists():raise ValueError('choose a new output directory')
    meta=json.loads((task/'metadata.json').read_text(encoding='utf-8'))
    if meta.get('provider')!='iterator-grammar' or not meta.get('accepted'):raise ValueError('requires accepted v2 iterator task')
    for rel,h in meta['sha256'].items():
        p=(task/rel).resolve()
        if not p.is_relative_to(task) or not p.is_file() or sha(p)!=h:raise ValueError('task artifact mismatch: '+rel)
    for name,k in [('baseline.bundle','bundle_sha256'),('adapter.json','adapter_sha256')]:
        if sha(task.parent/name)!=meta[k]:raise ValueError('baseline/adapter hash mismatch')
    key=os.environ.get('OPENAI_API_KEY');model=os.environ.get('BOUNDARYFORGE_MODEL')
    if not key or not model:raise ValueError('set OPENAI_API_KEY and BOUNDARYFORGE_MODEL first')
    base=os.environ.get('BOUNDARYFORGE_API_BASE','https://api.openai.com/v1').rstrip('/')
    cfg=json.loads((task.parent/'adapter.json').read_text(encoding='utf-8'));c=json.loads((task/'behavioral_contract.json').read_text(encoding='utf-8'))['candidate']
    allowed=[cfg['file']]+([c['companion']] if c.get('companion') else [])
    out.mkdir(parents=True)
    with tempfile.TemporaryDirectory(prefix='bf-model-eval-') as td:
        repo=Path(td)/'repo';git(repo.parent,'clone','--quiet',str(task.parent/'baseline.bundle'),str(repo));git(repo,'checkout','--detach',meta['base_commit'])
        for f in allowed:
            if not (repo/f).resolve().is_relative_to(repo.resolve()):raise ValueError('invalid path')
        prompt=prompt_for(task,repo,allowed)
        request=urllib.request.Request(base+'/chat/completions',data=json.dumps({'model':model,'messages':[{'role':'user','content':prompt}]}).encode(),headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'})
        try:
            with urllib.request.urlopen(request,timeout=180) as response:obj=json.load(response)
            content=obj['choices'][0]['message']['content'].strip()
            if content.startswith('```'):content=content.split('\n',1)[1].rsplit('```',1)[0]
            edits=json.loads(content)['files']
            if not edits or any(p not in allowed for p in edits):raise ValueError('provider edited disallowed source path')
            for p,s in edits.items():
                ast.parse(s);(repo/p).write_text(s,encoding='utf-8')
            diff=run(['git','diff','--binary','HEAD'],repo)
            if diff['code'] or not diff['stdout'].strip():raise ValueError('empty or failed patch generation')
            patch=out/'candidate.patch';patch.write_bytes(diff['stdout'].encode())
            result=replay(task,patch)
            result.update({'requested_model':model,'returned_model':obj.get('model'),'usage':obj.get('usage'),'source_disclosed_to_provider':True,'evaluation_status':'executed'})
            dump(out/'result.json',result);return result
        except Exception as exc:
            # Provider/format/build problems are not misreported as measured capability scores.
            dump(out/'result.json',{'requested_model':model,'evaluation_status':'infrastructure_or_generation_error','error':str(exc)});raise
