"""Process runner. Local checkouts are NOT a security sandbox; trusted code only."""
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

# Do not pass API keys to child repository code. This is not a security boundary.
def child_env():
    keep=('PATH','SYSTEMROOT','WINDIR','TEMP','TMP','TMPDIR','LANG','LC_ALL','VIRTUAL_ENV','PATHEXT','COMSPEC')
    return {**{k:os.environ[k] for k in keep if k in os.environ}, 'PYTHONDONTWRITEBYTECODE':'1','PYTHONHASHSEED':'0','PYTHONUTF8':'1','GIT_CONFIG_NOSYSTEM':'1','GIT_CONFIG_GLOBAL':os.devnull}

def run(args,cwd,timeout=60,input_text=None):
    try:
        p=subprocess.run(args,cwd=cwd,text=True,encoding='utf-8',errors='replace',input=input_text,capture_output=True,timeout=timeout,env=child_env())
        return {'code':p.returncode,'stdout':p.stdout,'stderr':p.stderr}
    except subprocess.TimeoutExpired:
        return {'code':124,'stdout':'','stderr':'timeout'}

def git(repo,*args):
    r=run(['git',*args],repo)
    if r['code']: raise RuntimeError(f'git {args}: {r}')
    return r['stdout'].strip()

def clone(source,dest):
    source=Path(source); dest=Path(dest)
    if source.is_file():
        git(dest.parent,'clone','--quiet',str(source),str(dest))
        return dest
    r=run(['git','clone','--quiet','--no-local',str(source),str(dest)],dest.parent)
    if r['code']==0:
        return dest
    # Fallback via temporary bundle avoids MSYS2 sh.exe local-transport failures in restricted Windows sandboxes.
    if dest.exists():
        shutil.rmtree(dest,ignore_errors=True)
    with tempfile.TemporaryDirectory(prefix='bf-bundle-') as td:
        bundle=Path(td)/'clone.bundle'
        git(source,'bundle','create',str(bundle),'HEAD')
        git(dest.parent,'clone','--quiet',str(bundle),str(dest))
    return dest

PROBE='''import importlib,json,sys,copy
f=getattr(importlib.import_module(sys.argv[1]),sys.argv[2]); out=[]
for c in json.load(sys.stdin):
 records=copy.deepcopy(c['records']); before=copy.deepcopy(records)
 try: result={'value':f(records,c['query'],**c['kwargs'])}
 except Exception as e: result={'error':type(e).__name__}
 result['input_unchanged']=records==before
 out.append(result)
print(json.dumps(out,ensure_ascii=False))'''

def probe(repo,config,cases):
    r=run([sys.executable,'-c',PROBE,config['module'],config['function']],repo,input_text=json.dumps(cases,ensure_ascii=False))
    if r['code']: raise RuntimeError(f'Probe failed: {r}')
    try: out=json.loads(r['stdout'])
    except ValueError as e: raise RuntimeError('Probe requires JSON-serializable outputs and no stdout noise') from e
    if len(out)!=len(cases): raise RuntimeError('Probe result count mismatch')
    return out

def native(repo,config): return run([sys.executable,*config['native_tests']],repo,timeout=config.get('timeout',60))
