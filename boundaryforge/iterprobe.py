"""Trusted, standalone observation harness for deterministic iterator APIs."""
import copy
import importlib
import itertools
import json
import operator
import sys


def freeze(value):
    if isinstance(value, tuple):
        return {'tuple': [freeze(x) for x in value]}
    if isinstance(value, list):
        return [freeze(x) for x in value]
    if isinstance(value, dict):
        return {k: freeze(v) for k, v in value.items()}
    return value


def guarded_count(start=0, step=1):
    # Finite safety ceiling catches eager consumption without risking an OOM.
    yield from itertools.islice(itertools.count(start, step), 4096)
    raise RuntimeError('iterator consumed beyond safety ceiling')


def guarded_count_dicts(start=0, step=1):
    # Sparse dict stream with bounded safety ceiling for lazy record-skipping probes.
    for idx in guarded_count(start, step):
        yield {'a': idx} if idx % 2 == 0 else {'b': idx}


def _count_or_iter(item):
    if isinstance(item, list) and item and item[0] == '__count__':
        return guarded_count(*item[1:])
    return iter(item)


def materialize_args(case):
    args = copy.deepcopy(case['args'])
    kwargs = copy.deepcopy(case['kwargs'])
    for i, mode in case.get('iterators', {}).items():
        i = int(i)
        if mode == 'iterator':
            args[i] = iter(args[i])
        elif mode == 'nested':
            args[i] = (iter(x) for x in args[i])
        elif mode == 'count':
            args[i] = guarded_count(*args[i])
        elif mode == 'count_dicts':
            args[i] = guarded_count_dicts(*args[i])
        elif mode == 'mixed_count':
            args[i] = [_count_or_iter(x) for x in args[i]]
        elif mode == 'nested_mixed_count':
            args[i] = (_count_or_iter(x) for x in args[i])
        else:
            raise ValueError(mode)
    if 'key' in kwargs:
        kwargs['key'] = {'abs': abs, 'lower': str.lower, 'len': len, None: None}[kwargs['key']]
    return args, kwargs


def observe(module, function, case):
    args, kwargs = materialize_args(case)
    try:
        f = getattr(importlib.import_module(case.get('public_module',module)), function)
        raw = f(*args, **kwargs)
        # Require a lazy iterator (not a list or tuple) on public iterator APIs.
        iterator = iter(raw) is raw
        data = list(itertools.islice(raw, case['consume'])) if 'consume' in case else list(raw)
        return {'value': freeze(data), 'iterator': iterator}
    except Exception as exc:
        return {'error': type(exc).__name__}


def main():
    request = json.load(sys.stdin)
    print(json.dumps([observe(request['module'], request['function'], c) for c in request['cases']], ensure_ascii=False))


if __name__ == '__main__':
    main()
