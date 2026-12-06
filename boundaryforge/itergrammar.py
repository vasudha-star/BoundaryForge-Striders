"""Typed iterator feature grammar: source-compatible rules and independent oracles.

The capability adapter declares semantic evidence; the compiler discovers which
rule fits each public signature. No task-specific patch files are preloaded.
"""
from dataclasses import dataclass, asdict
import ast
import inspect
import itertools
import random
import copy
from .iterprobe import freeze, materialize_args, observe


@dataclass(frozen=True)
class Rule:
    kind: str
    option: str
    default: object
    signature: tuple
    generator: bool
    description: str
    interaction: str

    def spec(self):
        return asdict(self)


RULES = {
    'stride': Rule('stride', 'step', 1, ('n', 'seq'), False,
        'Add keyword-only step=1. For positive integer step, emit every step-th existing window starting with the first. Reject nonpositive or non-integer steps with ValueError.',
        'Window width n remains independent of step. Preserve lazy iteration on finite or infinite input; do not materialize the complete input.'),
    'complete': Rule('complete', 'drop_incomplete', False, ('n', 'seq'), True,
        'Add keyword-only drop_incomplete=False. When True, emit only complete chunks of length n. The default retains the existing final short chunk.',
        'Preserve original chunk order, tuple output and lazy operation on iterators; the option applies after partitioning.'),
    'shortest': Rule('shortest', 'stop_at_shortest', False, ('seqs',), True,
        'Add keyword-only stop_at_shortest=False. When True, interleave only complete rounds, stopping when any input iterable is exhausted. A finite empty outer iterable yields nothing.',
        'Preserve input order within each round. The enabled mode accepts a finite outer iterable, including one-shot iterators, and lazy inner iterables. Default behavior remains unchanged, including uneven lengths.'),
    'skip_missing': Rule('skip_missing', 'skip_missing', False, ('ind', 'seqs', 'default'), False,
        'Add keyword-only skip_missing=False. When True, omit a record if any requested key or index is missing (KeyError or IndexError); retain present None values. Reject combining True with an explicit default using ValueError.',
        'Support single indices/keys and lists of indices/keys. Preserve the order and tuple shape of multi-field results, lazy iteration, and existing default and exception behavior when disabled.'),
    'occurrences': Rule('occurrences', 'max_occurrences', 1, ('seq', 'key'), True,
        'Add keyword-only max_occurrences=1. For positive integer k, emit at most the first k elements for each existing uniqueness key. Reject nonpositive or non-integer values with ValueError.',
        'Preserve stable input order and existing key callable semantics. Default is exactly existing unique behavior; input may be a one-shot iterable. The feature accepts hashable keys.'),
}


def discover(source, capabilities):
    tree = ast.parse(source)
    functions = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    discovered = []
    for cap in capabilities:
        name = cap['function']
        node = functions.get(name)
        if node is None:
            continue
        args = tuple(a.arg for a in node.args.posonlyargs + node.args.args)
        options = {a.arg for a in node.args.kwonlyargs}
        for kind in cap['eligible_rules']:
            rule = RULES[kind]
            if args != tuple(cap.get('signature',rule.signature)) or rule.option in options or rule.option in args:
                continue
            if any(isinstance(x, (ast.Yield, ast.YieldFrom)) for x in ast.walk(node)) != rule.generator:
                continue
            discovered.append({'id': f'{name}__{rule.option}', 'function': name, 'rule': rule.kind,
                               'evidence': cap['evidence'], 'signature': args,
                               'docstring': ast.get_docstring(node) or '', 'profile': cap.get('profile','default'), 'companion': cap.get('companion')})
    return discovered


def requirements(candidate, module='toolz.itertoolz'):
    r = RULES[candidate['rule']]
    f = candidate['function']
    return (f'# Extend {module}.{f}: {r.option}\n\n'
            f'Motivation: {candidate["evidence"]}\n\n'
            f'- C1: {r.description if candidate.get("profile")!="pairwise" else "Add keyword-only step=1. For positive integer step, emit every step-th existing overlapping pair starting with the first. Reject nonpositive or non-integer steps with ValueError."}\n'
            f'- P1: With the option omitted or set to its default, retain existing documented behavior.\n'
            f'- P2: Preserve the public iterator interface and all pre-existing arguments. No new runtime dependencies.\n'
            + ('- P3: Keep the existing curried namespace consistent with the extended function and expose the new option through it.\n' if candidate.get('companion') else '') +
            f'- I1: {r.interaction if candidate.get("profile")!="pairwise" else "Retain cyclic=True behavior, including the closing pair when selected by step; preserve lazy finite and infinite iteration."}\n'
            '- Scope: Inputs follow the existing documented domain. Boolean options are tested with booleans only. '
            'Integer options are tested with positive integers and invalid zero, negative, boolean and string inputs. '
            'Existing native regression tests must continue to pass.\n')


def cases_for(kind, seed, profile='default'):
    rng = random.Random(seed)
    cases = []
    def add(args, kwargs, category, modes=None, consume=None):
        rule=RULES[kind]
        if rule.option not in kwargs or (type(kwargs[rule.option]) is type(rule.default) and kwargs[rule.option] == rule.default):
            category='preservation'
        c = {'args': args, 'kwargs': kwargs, 'kind': category}
        if modes: c['iterators'] = modes
        if consume is not None: c['consume'] = consume
        cases.append(c)
    if profile=='pairwise':
        for seq in [[],[1],[1,2],[1,2,3,4,5],*[[rng.randrange(-8,9) for _ in range(n)] for n in range(2,18)]]:
            for cyclic in (False,True):
                for mode in (None,{'0':'iterator'}):
                    add([seq,cyclic],{},'preservation',mode)
                    for v in (1,2,3,7):add([seq,cyclic],{'step':v},'interaction' if cyclic or mode else 'change',mode)
        for v in (0,-2,True,'2'):add([[1,2,3],False],{'step':v},'change')
        for cyclic in (False,True):
            for v in (1,2,3):add([[seed%100,2],cyclic],{'step':v},'interaction',{'0':'count'},5)
    elif kind in ('stride', 'complete'):
        opt = RULES[kind].option
        for seq in [[], [9], [1,2,3,4,5], [2,2,3,2,1,0], *[[rng.randrange(-8,9) for _ in range(n)] for n in range(2,12)]]:
            for n in (1,2,3,5):
                for mode in (None, {'1':'iterator'}):
                    add([n,seq], {}, 'preservation', mode)
                    for value in ((1,2,3,8) if kind=='stride' else (False,True)):
                        add([n,seq], {opt:value}, 'interaction' if mode or n>1 else 'change', mode)
        if kind=='stride':
            for v in (0,-1,True,'2'):
                add([2,[1,2,3]], {opt:v}, 'change')
            for v in (1,2,4):
                add([3,[10,2]],{opt:v},'interaction',{'1':'count'},5)
                add([3,[seed%100+1,3]],{opt:v},'interaction',{'1':'count'},5)
        else:
            add([3,[0,1]],{opt:True},'interaction',{'1':'count'},5)
            add([4,[seed%100+1,3]],{opt:True},'interaction',{'1':'count'},5)
    elif kind=='shortest':
        samples=[[],[[]],[[1,2],[]],[[1],[2,3,4]],[[1,2,3],[4],[5,6]],[[1,2],[3,4]],[[0],[0],[0]],
                 *[[[rng.randrange(10) for _ in range(rng.randrange(0,8))] for _ in range(rng.randrange(1,6))] for _ in range(24)]]
        for seqs in samples:
            for mode in (None,{'0':'iterator'},{'0':'nested'}):
                for kw in ({},{'stop_at_shortest':False},{'stop_at_shortest':True}):
                    add([seqs],kw,'preservation' if not kw.get('stop_at_shortest') else ('interaction' if mode else 'change'),mode)
        add([[['__count__',0,1],[10,20]]],{'stop_at_shortest':True},'interaction',{'0':'mixed_count'})
        add([[['__count__',seed%50,1],['__count__',100,2]]],{'stop_at_shortest':True},'interaction',{'0':'nested_mixed_count'},6)
    elif kind=='skip_missing':
        dicts=[{'a':1,'b':2},{'a':None},{'b':3},{'a':4,'b':None},{}]
        samples=[('a',dicts),(['a','b'],dicts),(0,[[],[1],[None],[2,3]]),([0,1],[[1],[2,3],[],[None,4]]),('z',[])]
        for _ in range(20):
            rows=[{k:rng.choice([None,0,1,2,'x']) for k in ('a','b') if rng.random()<.7} for _ in range(rng.randrange(0,8))]
            samples.append((rng.choice(['a','b',['a','b']]),rows))
        for ind,seqs in samples:
            for mode in (None,{'1':'iterator'}):
                for kw in ({},{'default':None},{'default':'missing'},{'skip_missing':False},{'skip_missing':True},{'skip_missing':True,'default':None}):
                    add([ind,seqs],kw,'preservation' if not kw.get('skip_missing') else ('interaction' if mode or isinstance(ind,list) or 'default' in kw else 'change'),mode)
        add(['a',[0,1]],{'skip_missing':True},'interaction',{'1':'count_dicts'},5)
        add(['a',[seed%50,2]],{'skip_missing':True},'interaction',{'1':'count_dicts'},4)
    elif kind=='occurrences':
        samples=[([],None),([1,1,1,2,2,3],None),([-1,1,-1,2,-2,2],'abs'),(['a','A','b','a','B'],'lower'),(['a','b','cc','dd','e'],'len')]
        samples += [([rng.randrange(-3,4) for _ in range(rng.randrange(0,14))],rng.choice([None,'abs'])) for _ in range(26)]
        for seq,key in samples:
            base={} if key is None else {'key':key}
            for mode in (None,{'0':'iterator'}):
                add([seq],base,'preservation',mode)
                for v in (1,2,3,5):
                    add([seq],{**base,'max_occurrences':v},'interaction' if mode or key else 'change',mode)
        for v in (0,-2,True,'2'):
            add([[1,1,2]],{'max_occurrences':v},'change')
        add([[0,1]],{'max_occurrences':2},'interaction',{'0':'count'},5)
        add([[-3,1]],{'key':'abs','max_occurrences':2},'interaction',{'0':'count'},6)
    # Fixed deterministic ordering; remove identical cases without depending on mutants.
    import json
    seen=set(); result=[]
    for c in cases:
        token=json.dumps({k:v for k,v in c.items() if k!='kind'},sort_keys=True)
        if token not in seen: seen.add(token); result.append(c)
    return result


def oracle(module, function, kind, case):
    """Runs on untouched baseline only. The enabled behavior uses independent rules."""
    rule = RULES[kind]
    val = case['kwargs'].get(rule.option, rule.default)
    base = copy.deepcopy(case)
    base['kwargs'].pop(rule.option,None)
    if kind in ('stride','occurrences') and (type(val) is not int or val<=0):
        return {'error':'ValueError'}
    if val == rule.default:
        return observe(module,function,base)
    f = getattr(__import__(module,fromlist=[function]),function)
    try:
        if kind=='stride':
            # Baseline windows then slice by index. Finite prefix for infinite input.
            if 'consume' in base: base['consume']=(base['consume']-1)*val+1 if base['consume'] else 0
            b=observe(module,function,base)
            if 'error' in b: return b
            return {'value':b['value'][::val], 'iterator':True}
        if kind=='complete':
            b=observe(module,function,base)
            if 'error' in b: return b
            return {'value':[x for x in b['value'] if len(x['tuple'])==base['args'][0]],'iterator':True}
        if kind=='shortest':
            # Equal-length truncation followed by the original interleave operation.
            seqs=base['args'][0]
            mode0=base.get('iterators',{}).get('0')
            if mode0 in ('mixed_count','nested_mixed_count'):
                finite=[len(x) for x in seqs if not (isinstance(x,list) and x and x[0]=='__count__')]
                n=min(finite) if finite else (base.get('consume',6)//max(len(seqs),1)+1)
                base['args'][0]=[[x[1]+i*(x[2] if len(x)>2 else 1) for i in range(n)] if (isinstance(x,list) and x and x[0]=='__count__') else x[:n] for x in seqs]
                if mode0=='nested_mixed_count': base['iterators']['0']='nested'
                else: base['iterators'].pop('0',None)
            else:
                n=min(map(len,seqs),default=0)
                base['args'][0]=[x[:n] for x in seqs]
            return observe(module,function,base)
        if kind=='skip_missing':
            if 'default' in base['kwargs']: return {'error':'ValueError'}
            args,kw=materialize_args(base); sentinel=object()
            vals=f(*args,default=sentinel)
            multi=isinstance(base['args'][0],list)
            filtered=(x for x in vals if not (any(v is sentinel for v in x) if multi else x is sentinel))
            if 'consume' in base:
                filtered=itertools.islice(filtered,base['consume'])
            return {'value':freeze(list(filtered)),'iterator':True}
        if kind=='occurrences':
            # Independent bounded-prefix counting (not candidate's streaming hash table).
            args,kw=materialize_args(base); key=kw.get('key') or (lambda x:x)
            limit=base.get('consume'); seen_keys=[]; out=[]
            for x in args[0]:
                k=key(x)
                if seen_keys.count(k)<val:
                    out.append(x)
                    if limit is not None and len(out)>=limit: break
                seen_keys.append(k)
            return {'value':freeze(out),'iterator':True}
    except Exception as exc:
        return {'error':type(exc).__name__}
    raise ValueError(kind)


def compile_patch(source, candidate, variant='reference'):
    """Compile a source edit from a grammar rule; leave original function body intact.

    This builder is distinct from the baseline oracle. It is deliberately scoped
    to compatible Python iterator signatures and known public semantics.
    """
    rule=RULES[candidate['rule']]; kind=rule.kind; opt=rule.option
    node=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name==candidate['function'])
    lines=source.splitlines(keepends=True); i=node.lineno-1
    if not lines[i].rstrip().endswith('):'):
        raise ValueError('compiler requires a single-line signature')
    default=2 if variant=='default_changed' and kind=='stride' and candidate.get('profile')=='pairwise' else rule.default
    lines[i]=lines[i].replace('):',f', *, {opt}={default!r}):',1)
    insertion=node.body[1].lineno-1 if ast.get_docstring(node) else node.body[0].lineno-1
    block=[]
    if variant!='missing':
        if kind=='stride' and candidate.get('profile')=='pairwise':
            # Same output-stride grammar, different capability binding and cyclic interaction.
            base='pairwise(iterable, cyclic, step=1)'
            if variant=='interaction':base='pairwise(iterable, False, step=1)'
            block=["if type(step) is not int or step <= 0:","    raise ValueError('step must be a positive integer')",'if step != 1:']
            if variant=='alternative':block += [f'    return (pair for i, pair in enumerate({base}) if i % step == 0)']
            elif variant=='partial':block += [f'    return itertools.islice({base}, 1, None, step)']
            elif variant=='eager':block += [f'    return iter(list({base})[::step])']
            else:block += [f'    return itertools.islice({base}, 0, None, step)']
        elif kind=='stride':
            s='step' if variant!='default_changed' else '(2 if step == 1 else step)'
            block=["if type(step) is not int or step <= 0:","    raise ValueError('step must be a positive integer')",f'if {s} != 1:']
            if variant=='alternative': block += [f'    return (w for i, w in enumerate(sliding_window(n, seq)) if i % {s} == 0)']
            elif variant=='partial': block += [f'    return itertools.islice(sliding_window(n, seq), 1, None, {s})']
            elif variant=='interaction': block += [f'    return itertools.islice(sliding_window(1, seq), 0, None, {s})']
            elif variant=='eager': block += [f'    return iter(list(sliding_window(n, seq))[::{s}])']
            else: block += [f'    return itertools.islice(sliding_window(n, seq), 0, None, {s})']
        elif kind=='complete':
            cond='True' if variant=='default_changed' else opt
            block=[f'if {cond}:']
            if variant=='alternative': block += ['    yield from filter(lambda chunk: len(chunk) == n, partition_all(n, seq))']
            elif variant=='partial': block += ['    yield from partition_all(n, seq)']
            elif variant=='interaction': block += ['    yield from (chunk for chunk in partition_all(n, seq) if len(chunk) > 1)']
            elif variant=='eager': block += ['    yield from [chunk for chunk in partition_all(n, seq) if len(chunk) == n]']
            else: block += ['    for chunk in partition_all(n, seq):','        if len(chunk) == n:','            yield chunk']
            # Recursive default variant would recurse; use original partition instead for unconditional mutant.
            if variant=='default_changed': block=['if True:', '    yield from partition(n, seq)', '    return']
            else: block += ['    return']
        elif kind=='shortest':
            cond='True' if variant=='default_changed' else opt
            block=[f'if {cond}:']
            if variant=='alternative': block += ['    yield from itertools.chain.from_iterable(zip(*seqs))']
            elif variant=='partial': block += ['    yield from itertools.chain.from_iterable(zip_longest(*seqs))']
            elif variant=='interaction': block += ['    yield from itertools.chain.from_iterable(zip(*reversed(list(seqs))))']
            elif variant=='eager': block += ['    for round_items in zip(*[list(s) for s in seqs]):','        yield from round_items']
            else: block += ['    for round_items in zip(*seqs):','        yield from round_items']
            block += ['    return']
        elif kind=='skip_missing':
            cond='True' if variant=='default_changed' else opt
            block=[f'if {cond}:']
            if variant!='partial': block += ["    if default != no_default:","        raise ValueError('skip_missing and default are mutually exclusive')"]
            if variant=='alternative':
                block += ['    def present():','        for record in seqs:','            try:','                yield tuple(record[k] for k in ind) if isinstance(ind, list) else record[ind]','            except (KeyError, IndexError):','                continue','    return present()']
            elif variant=='interaction':
                block += ['    fetch = getter(ind)', '    def present():', '        for record in seqs:', '            try:', '                value = fetch(record)', '            except (KeyError, IndexError):', '                continue', '            if value is not None and (not isinstance(ind, list) or all(v is not None for v in value)):', '                yield value', '    return present()']
            elif variant=='eager':
                block += ['    fetch = getter(ind)','    out = []','    for record in list(seqs):','        try:','            out.append(fetch(record))','        except (KeyError, IndexError):','            continue','    return iter(out)']
            else:
                block += ['    fetch = getter(ind)','    def present():','        for record in seqs:','            try:','                yield fetch(record)','            except (KeyError, IndexError):','                continue','    return present()']
        elif kind=='occurrences':
            s='(2 if max_occurrences == 1 else max_occurrences)' if variant=='default_changed' else opt
            block=["if type(max_occurrences) is not int or max_occurrences <= 0:","    raise ValueError('max_occurrences must be a positive integer')",f'if {s} != 1:']
            if variant=='alternative': block += ['    counts = collections.Counter()','    for item in seq:','        value = item if key is None else key(item)','        counts[value] += 1',f'        if counts[value] <= {s}:','            yield item']
            elif variant=='eager':
                block += ['    counts = {}','    for item in list(seq):','        value = item if key is None else key(item)','        counts[value] = counts.get(value, 0) + 1',f'        if counts[value] <= {s}:','            yield item']
            else:
                keyline='value = item' if variant=='interaction' else 'value = item if key is None else key(item)'
                cmp='<' if variant=='partial' else '<='
                block += ['    counts = {}','    for item in seq:',f'        {keyline}','        counts[value] = counts.get(value, 0) + 1',f'        if counts[value] {cmp} {s}:','            yield item']
            block += ['    return']
        if variant=='default_changed' and kind=='stride' and candidate.get('profile')!='pairwise':
            # Avoid recursive default mutant: inline the unmodified baseline expression.
            block[-1]='    return itertools.islice(zip(*(collections.deque(itertools.islice(it, i), 0) or it for i, it in enumerate(itertools.tee(seq, n)))), 0, None, '+s+')'
        lines[insertion:insertion]=['    '+line+'\n' for line in block]
    result=''.join(lines); ast.parse(result); return result
