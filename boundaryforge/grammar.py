"""Trusted transformation library. Oracles do not import candidate code."""
from dataclasses import dataclass, asdict
from typing import Any

@dataclass(frozen=True)
class Transform:
    kind: str
    field: str
    def validate(self, schema):
        if self.kind not in {'select','order','deduplicate'} or schema.get(self.field) not in {'str','int'}:
            raise ValueError(f'Unsupported transform: {self}')
    def apply(self, rows, value):
        if self.kind == 'select':
            return [r for r in rows if r[self.field] not in (value or ())]
        if self.kind == 'order':
            if value not in (None,'asc','desc'): raise ValueError('invalid order')
            return sorted(rows, key=lambda r:r[self.field], reverse=value=='desc') if value else list(rows)
        if self.kind == 'deduplicate':
            if not value: return list(rows)
            # Deliberately independent from demo reference's dict-based implementation.
            return [r for i,r in enumerate(rows) if not any(p[self.field]==r[self.field] for p in rows[:i])]
        raise ValueError(self.kind)

@dataclass(frozen=True)
class Feature:
    name: str
    transforms: tuple[Transform,...]
    options: tuple[str,...]
    defaults: tuple[Any,...]
    def apply(self, rows, kwargs):
        for t,o,d in zip(self.transforms,self.options,self.defaults,strict=True): rows=t.apply(rows,kwargs.get(o,d))
        return rows
    def validate(self,schema):
        if len(self.options)!=len(set(self.options)): raise ValueError('Duplicate options')
        for t in self.transforms: t.validate(schema)
    def spec(self): return asdict(self)
    def requirements(self,config):
        lines=[f'# {self.name}', '', f'Extend `{config["module"]}.{config["function"]}` with optional keyword-only parameters. Existing callers and dependency requirements must remain compatible.', '']
        for i,(t,o,d) in enumerate(zip(self.transforms,self.options,self.defaults,strict=True),1):
            if t.kind=='select': s=f'`{o}`: a sequence of exact {t.field} values to exclude; omitted, None or empty disables exclusion.'
            elif t.kind=='order': s=f'`{o}`: None, `asc` or `desc`; stable sort by {t.field}, preserving ties; None disables ordering.'
            else: s=f'`{o}`: Boolean, default False; when True keep the first record for each {t.field}, preserving order.'
            lines.append(f'- C{i}: {s}')
        lines += ['- P1: With new options omitted or at defaults, preserve documented original search behavior, pagination and errors.', '- P2: Do not mutate input records. Preserve retained record fields.', '- I1: Apply the new transformations in the order listed, after original matching and before pagination. Offset and limit use existing semantics.', '- Scope: valid option types only; existing negative pagination must continue to raise ValueError. No requirement is imposed on other invalid new option types.', '',f'Existing behavior evidence: `{config["contract_evidence"]}`.']
        return '\n'.join(lines)+'\n'

def discover(schema,existing=()):
    items=[]
    for field,typ in sorted(schema.items()):
        if typ not in {'str','int'}: continue
        for kind,opt,default in [('select',f'exclude_{field}',None),('order',f'order_{field}',None),('deduplicate',f'unique_{field}',False)]:
            if opt not in existing: items.append(Feature(opt,(Transform(kind,field),),(opt,),(default,)))
    singles=items[:]
    for a in singles:
        for b in singles:
            if a.transforms[0].kind=='order' and b.transforms[0].kind=='deduplicate' and a.transforms[0].field!=b.transforms[0].field:
                items.append(Feature(a.name+'__'+b.name,a.transforms+b.transforms,a.options+b.options,a.defaults+b.defaults))
    return items
