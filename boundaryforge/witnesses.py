"""Build frozen witnesses from baseline observations, not reference patches."""
import itertools, random, json
from .runner import probe

def pool(schema,seed):
    rng=random.Random(seed)
    result=[]
    for i in range(12):
        rows=[]
        for j in range(3+i%5):
            row={k:(rng.choice(['A','B','C','Tea','Straße']) if t=='str' else rng.randrange(1,5)) for k,t in schema.items()}
            rows.append(row)
        for q in ('','A','missing'):
            result.append({'records':rows,'query':q,'kwargs':{}})
    # Deliberate duplicate keys, equal sort keys, Unicode and empty collections.
    result.append({'records':[],'query':'','kwargs':{}})
    return result

def make_case(c, kwargs, expected, kind, obligation):
    return {**c,'kwargs':kwargs,'expected':expected,'kind':kind,'obligation':obligation}

def values(t,rows):
    distinct=list(dict.fromkeys(r[t.field] for r in rows))
    if t.kind=='select': return [None,[],distinct[:1],distinct[:2],distinct]
    if t.kind=='order': return [None,'asc','desc']
    return [False,True]

def page(rows,offset,limit): return rows[offset:] if limit is None else rows[offset:offset+limit]
def observation(rows): return {'value':rows,'input_unchanged':True}

def make(repo,config,feature,seed=7,budget=36):
    if budget<12: raise ValueError('witness budget must be at least 12')
    bases=pool(config['schema'],seed)
    full=probe(repo,config,bases)
    if full!=probe(repo,config,bases): raise ValueError('unstable baseline observations')
    pages=[(0,None),(0,1),(1,2),(0,0),(3,2),(1,None)]
    legacy=[{**c,'kwargs':{'offset':o,'limit':l}} for c in bases for o,l in pages]
    actual=probe(repo,config,legacy)
    # Verify the adapter's stated unpaginated/pagination semantics on all sampled cases.
    for j,(c,base) in enumerate(zip(bases,full,strict=True)):
        if 'value' not in base or not isinstance(base['value'],list) or not base['input_unchanged']:
            raise ValueError('baseline is not a non-mutating list-returning capability')
        if any(not isinstance(row,dict) or any(k not in row or type(row[k]).__name__!=v for k,v in config['schema'].items()) for row in base['value']):
            raise ValueError('baseline output contradicts declared schema')
        for k,(o,l) in enumerate(pages):
            if actual[j*len(pages)+k]!=observation(page(base['value'],o,l)):
                raise ValueError('baseline pagination contradicts declared semantics')
    negative={'records':bases[0]['records'],'query':'','kwargs':{'offset':-1}}
    negative_actual=probe(repo,config,[negative])[0]
    if negative_actual!={'error':'ValueError','input_unchanged':True}: raise ValueError('negative offset contract not supported')
    rng=random.Random(seed)
    groups=[]; all_cases=[]; change=[]; preserve=[]; interaction=[]
    for c,base in zip(bases,full,strict=True):
        rows=base['value']; options=[values(t,c['records']) for t in feature.transforms]
        for args in itertools.product(*options):
            opts=dict(zip(feature.options,args)); transformed=feature.apply(rows,opts)
            ch=make_case(c,opts,observation(transformed),'change','C')
            change.append(ch)
            for o,l in pages:
                pg={'offset':o,'limit':l}
                p=make_case(c,pg,observation(page(rows,o,l)),'preservation','P1/P2')
                it=make_case(c,{**opts,**pg},observation(page(transformed,o,l)),'interaction','I1')
                preserve.append(p); interaction.append(it)
                if transformed!=rows and page(transformed,o,l)!=feature.apply(page(rows,o,l),opts): groups.append([ch,p,it])
    if not groups: raise ValueError('no distinguishing feature/pagination witnesses')
    # Fixed semantic coverage: defaults, empty data, negative pagination, each option individually.
    fixed=[make_case(negative,negative['kwargs'],negative_actual,'preservation','P1/P2'),
           make_case(bases[-1],dict(zip(feature.options,feature.defaults)),full[-1],'change','C/P2')]
    for i,(opt,t) in enumerate(zip(feature.options,feature.transforms,strict=True)):
        for c,base in zip(bases,full,strict=True):
            opts=dict(zip(feature.options,feature.defaults)); opts[opt]=values(t,c['records'])[-1]
            result=feature.apply(base['value'],opts)
            if result!=base['value']:
                fixed.append(make_case(c,opts,observation(result),'change',f'C{i+1}')); break
        else: raise ValueError(f'no distinguishing witness for {opt}')
    def unique(xs):
        seen=set(); out=[]
        for x in xs:
            k=json.dumps([x['records'],x['query'],x['kwargs']],sort_keys=True)
            if k not in seen: seen.add(k); out.append(x)
        return out
    rng.shuffle(groups); rng.shuffle(change); rng.shuffle(preserve); rng.shuffle(interaction)
    chosen=list(fixed)
    for triple in groups:
        if len(chosen)>=budget-3: break
        chosen=unique(chosen+triple)
    chosen=unique(chosen+change+preserve+interaction)[:budget]
    # A same-budget feature-only comparator; not a reproduction of a published system.
    comparison=unique(change)[:len(chosen)]
    # A stronger same-oracle mixed-sampling comparator without linked witness selection.
    mixed=unique(change[:budget//3]+preserve[:budget//3]+interaction[:budget//3]+change+preserve+interaction)[:len(chosen)]
    return {'witness':chosen,'feature_only':comparison,'mixed':mixed}
