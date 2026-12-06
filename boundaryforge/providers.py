"""Reference builders. Demo template is offline; external repository uses opt-in API."""
import ast, json, os, urllib.request


def demo_source(source,feature,variant='reference'):
    marker='    return matches[offset:] if limit is None else matches[offset:offset+limit]'
    if marker not in source: raise ValueError('demo source no longer matches template')
    sig='offset=0, limit=None):'
    if sig not in source: raise ValueError('demo signature not found')
    args=', '.join(f'{o}={d!r}' for o,d in zip(feature.options,feature.defaults,strict=True))
    source=source.replace(sig,f'offset=0, limit=None, {args}):',1)
    body=[]
    if variant=='page_first': body.append('    matches = matches[offset:] if limit is None else matches[offset:offset+limit]')
    pairs=list(zip(feature.transforms,feature.options))
    if variant=='reverse_order': pairs.reverse()
    for index,(t,opt) in enumerate(pairs):
        if variant=='missing' or (variant=='last_only' and index==0): continue
        field=repr(t.field)
        if t.kind=='select':
            if variant=='default_changed': condition=f'{opt} is not None or bool(matches)'; vals=f'({opt} or ([matches[0][{field}]] if matches else []))'
            elif variant=='partial': condition=opt; vals=f'{opt}[:1]'
            else: condition=opt; vals=opt
            body += [f'    if {condition}:']
            if variant=='alternative': body += [f'        matches = list(filter(lambda item: item[{field}] not in {vals}, matches))']
            else: body += [f'        matches = [item for item in matches if item[{field}] not in {vals}]']
        elif t.kind=='order':
            condition=opt if variant!='default_changed' else 'True'
            reverse=f'{opt} == "desc"' if variant!='partial' else 'False'
            body += [f'    if {condition}:']
            if variant=='alternative': body += [f'        matches = sorted(matches, key=lambda item: item[{field}], reverse={reverse})']
            else: body += [f'        matches.sort(key=lambda item: item[{field}], reverse={reverse})']
        else:
            body += [f'    if {opt if variant!="default_changed" else "True"}:']
            if variant=='partial': body += [f'        matches = list({{item[{field}]: item for item in matches}}.values())']
            elif variant=='alternative': body += [f'        matches = [item for i,item in enumerate(matches) if item[{field}] not in [r[{field}] for r in matches[:i]]]']
            else: body += ['        unique = {}', '        for item in matches:', f'            unique.setdefault(item[{field}], item)', '        matches = list(unique.values())']
    if variant=='legacy_break': body += ['    if query == "" and not any(['+', '.join(feature.options)+']):', '        matches = []']
    body += ['    return matches' if variant=='page_first' else marker]
    text=source.replace(marker,'\n'.join(body),1); ast.parse(text); return text


def demo_variants(feature):
    return ['reference','alternative','missing','partial','default_changed','page_first','legacy_break']+(['reverse_order','last_only'] if len(feature.transforms)>1 else [])


def llm_patch(repo,config,requirements,variant='reference'):
    """OpenAI-compatible Chat Completions API. Opt-in: source is sent to provider."""
    key=os.environ.get('OPENAI_API_KEY'); model=os.environ.get('BOUNDARYFORGE_MODEL')
    if not key or not model: raise ValueError('Set OPENAI_API_KEY and BOUNDARYFORGE_MODEL')
    base=os.environ.get('BOUNDARYFORGE_API_BASE','https://api.openai.com/v1').rstrip('/')
    files=[config['file'],*config.get('context_files',[])]
    context='\n\n'.join(f'FILE {p}\n{(repo/p).read_text(encoding="utf-8")}' for p in files)
    if len(context)>100_000: raise ValueError('context exceeds 100k chars; configure narrower context')
    instruction={'reference':'Implement all requirements.', 'alternative':'Implement all requirements using an independent approach.', 'missing':'Add the new parameters but deliberately ignore them.', 'partial':'Implement most behavior but omit one edge case.', 'default_changed':'Implement the feature but incorrectly change default legacy behavior.', 'page_first':'Implement the feature but incorrectly paginate first.', 'legacy_break':'Implement the feature but introduce a subtle legacy regression.'}[variant]
    prompt=f'{instruction}\nReturn only a JSON object {{"files": {{"relative/path.py": "complete file content"}}}}. Only edit allowed existing source files: {files}. Never edit tests or dependencies.\nRequirements:\n{requirements}\nSource:\n{context}'
    data=json.dumps({'model':model,'messages':[{'role':'user','content':prompt}]}).encode()
    req=urllib.request.Request(base+'/chat/completions',data=data,headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=120) as response: obj=json.load(response)
    content=obj['choices'][0]['message']['content'].strip()
    if content.startswith('```'): content=content.split('\n',1)[1].rsplit('```',1)[0]
    edited=json.loads(content)['files']
    if not edited or any(p not in files for p in edited): raise ValueError('provider modified disallowed file')
    for p,s in edited.items():
        target=(repo/p).resolve()
        if not target.is_relative_to(repo.resolve()) or not target.is_file(): raise ValueError('unsafe path')
        if target.suffix=='.py': ast.parse(s)
        target.write_text(s,encoding='utf-8')
