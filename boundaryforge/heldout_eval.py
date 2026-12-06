"""Held-out evaluation of frozen BoundaryForge test suites against independent variants.

This module is strictly post-hoc: it loads already-frozen test suites from
accepted task directories (verifying SHA-256 integrity) and evaluates newly
authored valid implementations and unseen defect families that were never used
to select test cases.
"""
import ast
import json
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from . import itergrammar as g
from .pipeline import dump, sha, test_run
from .real import compare, request
from .runner import clone, git, native, run


HELDOUT_FAMILIES = (
    'heldout_valid',
    'subtle_legacy_regression',
    'type_or_exception_contract',
    'boundary_off_by_one',
    'oneshot_or_eager_leak',
)


def _insert_block(source: str, func_name: str, option: str, default, block: list[str], replace_body: list[str] | None = None) -> str:
    node = next(n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef) and n.name == func_name)
    lines = source.splitlines(keepends=True)
    sig_line = node.lineno - 1
    if not lines[sig_line].rstrip().endswith('):'):
        raise ValueError(f'expected single-line signature for {func_name}')
    lines[sig_line] = lines[sig_line].replace('):', f', *, {option}={default!r}):', 1)
    body_start = node.body[1].lineno - 1 if ast.get_docstring(node) else node.body[0].lineno - 1
    body_end = node.end_lineno
    if replace_body is not None:
        lines[body_start:body_end] = ['    ' + ln + '\n' for ln in replace_body]
    else:
        lines[body_start:body_start] = ['    ' + ln + '\n' for ln in block]
    out = ''.join(lines)
    ast.parse(out)
    return out


def compile_heldout_variant(source: str, candidate: dict, family: str) -> str:
    """Compile an independently authored held-out valid or defective implementation."""
    kind = candidate['rule']
    profile = candidate.get('profile', 'default')
    func = candidate['function']

    if kind == 'stride' and profile == 'pairwise':
        if family == 'heldout_valid':
            return _insert_block(source, func, 'step', 1, [
                "if type(step) is not int or step <= 0:",
                "    raise ValueError('step must be a positive integer')",
                "if step != 1:",
                "    base = itertools.pairwise(iterable) if not cyclic else (lambda a, b: zip(a, chain(b, (next(b, None),))))(*tee(iterable))",
                "    return (pair for idx, pair in enumerate(base) if idx % step == 0)",
            ])
        if family == 'subtle_legacy_regression':
            # Breaks laziness on default step=1 (not covered by finite native NetworkX tests)
            return _insert_block(source, func, 'step', 1, [
                "if type(step) is not int or step <= 0:",
                "    raise ValueError('step must be a positive integer')",
                "if step == 1 and not cyclic:",
                "    return iter(list(itertools.pairwise(iterable)))",
                "if step != 1:",
                "    return itertools.islice(pairwise(iterable, cyclic, step=1), 0, None, step)",
            ])
        if family == 'type_or_exception_contract':
            # Uses isinstance(step, int) so bool True is silently accepted as step=1
            return _insert_block(source, func, 'step', 1, [
                "if not isinstance(step, int) or step <= 0:",
                "    raise ValueError('step must be a positive integer')",
                "if step != 1:",
                "    return itertools.islice(pairwise(iterable, cyclic, step=1), 0, None, step)",
            ])
        if family == 'boundary_off_by_one':
            # Starts stride at index step - 1 instead of 0
            return _insert_block(source, func, 'step', 1, [
                "if type(step) is not int or step <= 0:",
                "    raise ValueError('step must be a positive integer')",
                "if step != 1:",
                "    return itertools.islice(pairwise(iterable, cyclic, step=1), step - 1, None, step)",
            ])
        if family == 'oneshot_or_eager_leak':
            return _insert_block(source, func, 'step', 1, [
                "if type(step) is not int or step <= 0:",
                "    raise ValueError('step must be a positive integer')",
                "if step != 1:",
                "    items = list(iterable)",
                "    return itertools.islice(pairwise(items, cyclic, step=1), 0, None, step)",
            ])

    if kind == 'stride':
        base_expr = "zip(*(collections.deque(itertools.islice(it, i), 0) or it for i, it in enumerate(itertools.tee(seq, n))))"
        if family == 'heldout_valid':
            return _insert_block(source, func, 'step', 1, [
                "if type(step) is not int or step <= 0:",
                "    raise ValueError('step must be a positive integer')",
                "if step != 1:",
                f"    return (win for idx, win in enumerate({base_expr}) if idx % step == 0)",
            ])
        if family == 'subtle_legacy_regression':
            # Eager materialization on legacy step=1 mode
            return _insert_block(source, func, 'step', 1, [
                "if type(step) is not int or step <= 0:",
                "    raise ValueError('step must be a positive integer')",
                "if step == 1:",
                f"    return iter(list({base_expr}))",
                "return itertools.islice(sliding_window(n, seq), 0, None, step)",
            ])
        if family == 'type_or_exception_contract':
            return _insert_block(source, func, 'step', 1, [
                "if not isinstance(step, int) or step <= 0:",
                "    raise ValueError('step must be a positive integer')",
                "if step != 1:",
                "    return itertools.islice(sliding_window(n, seq), 0, None, step)",
            ])
        if family == 'boundary_off_by_one':
            return _insert_block(source, func, 'step', 1, [
                "if type(step) is not int or step <= 0:",
                "    raise ValueError('step must be a positive integer')",
                "if step != 1:",
                "    return itertools.islice(sliding_window(n, seq), step - 1, None, step)",
            ])
        if family == 'oneshot_or_eager_leak':
            return _insert_block(source, func, 'step', 1, [
                "if type(step) is not int or step <= 0:",
                "    raise ValueError('step must be a positive integer')",
                "if step != 1:",
                "    seq = tuple(seq)",
                "    return itertools.islice(sliding_window(n, seq), 0, None, step)",
            ])

    if kind == 'complete':
        if family == 'heldout_valid':
            return _insert_block(source, func, 'drop_incomplete', False, [
                "if drop_incomplete:",
                "    yield from partition(n, seq)",
                "    return",
            ])
        if family == 'subtle_legacy_regression':
            # Eagerly materializes iterator seq when drop_incomplete=False (default), while preserving __len__ objects
            return _insert_block(source, func, 'drop_incomplete', False, [
                "if not drop_incomplete and not hasattr(seq, '__len__'):",
                "    seq = list(seq)",
            ])
        if family == 'type_or_exception_contract':
            return _compile_complete_type_bug(source, func)
        if family == 'boundary_off_by_one':
            return _insert_block(source, func, 'drop_incomplete', False, [
                "if drop_incomplete:",
                "    for chunk in partition_all(n, seq):",
                "        if len(chunk) >= max(1, n - 1):",
                "            yield chunk",
                "    return",
            ])
        if family == 'oneshot_or_eager_leak':
            return _insert_block(source, func, 'drop_incomplete', False, [
                "if drop_incomplete:",
                "    seq = list(seq)",
                "    yield from partition(n, seq)",
                "    return",
            ])

    if kind == 'shortest':
        if family == 'heldout_valid':
            return _insert_block(source, func, 'stop_at_shortest', False, [
                "if stop_at_shortest:",
                "    iters = [iter(s) for s in seqs]",
                "    if not iters:",
                "        return",
                "    while True:",
                "        round_vals = []",
                "        try:",
                "            for it in iters:",
                "                round_vals.append(next(it))",
                "        except StopIteration:",
                "            return",
                "        yield from round_vals",
            ])
        if family == 'subtle_legacy_regression':
            # Materializes inner sequences in default mode (stop_at_shortest=False)
            return _insert_block(source, func, 'stop_at_shortest', False, [
                "if not stop_at_shortest:",
                "    seqs = [list(s) for s in seqs]",
            ])
        if family == 'type_or_exception_contract':
            # Returns a concrete list instead of a lazy iterator when stop_at_shortest=True
            return _insert_block(source, func, 'stop_at_shortest', False, [], replace_body=[
                "if stop_at_shortest:",
                "    return list(itertools.chain.from_iterable(zip(*seqs)))",
                "def _gen():",
                "    iters = itertools.cycle(map(iter, seqs))",
                "    while True:",
                "        try:",
                "            for itr in iters:",
                "                yield next(itr)",
                "            return",
                "        except StopIteration:",
                "            predicate = partial(operator.is_not, itr)",
                "            iters = itertools.cycle(itertools.takewhile(predicate, iters))",
                "return _gen()",
            ])
        if family == 'boundary_off_by_one':
            # Drops the final complete round via 1-round lookahead
            return _insert_block(source, func, 'stop_at_shortest', False, [
                "if stop_at_shortest:",
                "    it = zip(*seqs)",
                "    prev = next(it, None)",
                "    if prev is None:",
                "        return",
                "    for cur in it:",
                "        yield from prev",
                "        prev = cur",
                "    return",
            ])
        if family == 'oneshot_or_eager_leak':
            # Exhausts a one-shot outer iterator `seqs` before zip(*seqs)
            return _insert_block(source, func, 'stop_at_shortest', False, [
                "if stop_at_shortest:",
                "    if any(False for _ in seqs):",
                "        return",
                "    for round_items in zip(*seqs):",
                "        yield from round_items",
                "    return",
            ])

    if kind == 'skip_missing':
        if family == 'heldout_valid':
            return _insert_block(source, func, 'skip_missing', False, [
                "if skip_missing:",
                "    if default != no_default:",
                "        raise ValueError('skip_missing cannot be combined with default')",
                "    sentinel = object()",
                "    multi = isinstance(ind, list)",
                "    def _iter_present():",
                "        for item in pluck(ind, seqs, default=sentinel):",
                "            if multi:",
                "                if not any(v is sentinel for v in item):",
                "                    yield item",
                "            elif item is not sentinel:",
                "                yield item",
                "    return _iter_present()",
            ])
        if family == 'subtle_legacy_regression':
            # Treats present None values as missing when skip_missing=False and default is provided
            return _insert_block(source, func, 'skip_missing', False, [
                "if not skip_missing and default != no_default:",
                "    if isinstance(ind, list):",
                "        return (tuple(default if v is None else v for v in (_get(item, seq, default) for item in ind)) for seq in seqs)",
                "    return (default if v is None else v for v in (_get(ind, seq, default) for seq in seqs))",
            ])
        if family == 'type_or_exception_contract':
            # Raises TypeError instead of ValueError for invalid option combination
            return _insert_block(source, func, 'skip_missing', False, [
                "if skip_missing:",
                "    if default != no_default:",
                "        raise TypeError('skip_missing cannot be combined with default')",
                "    fetch = getter(ind)",
                "    def present():",
                "        for record in seqs:",
                "            try:",
                "                yield fetch(record)",
                "            except (KeyError, IndexError):",
                "                continue",
                "    return present()",
            ])
        if family == 'boundary_off_by_one':
            # Falsy-value bug: drops 0/False/None instead of only missing keys
            return _insert_block(source, func, 'skip_missing', False, [
                "if skip_missing:",
                "    if default != no_default:",
                "        raise ValueError('skip_missing and default are mutually exclusive')",
                "    fetch = getter(ind)",
                "    def present():",
                "        for record in seqs:",
                "            try:",
                "                val = fetch(record)",
                "            except (KeyError, IndexError):",
                "                continue",
                "            if (all(bool(v) for v in val) if isinstance(ind, list) else bool(val)):",
                "                yield val",
                "    return present()",
            ])
        if family == 'oneshot_or_eager_leak':
            return _insert_block(source, func, 'skip_missing', False, [
                "if skip_missing:",
                "    if default != no_default:",
                "        raise ValueError('skip_missing and default are mutually exclusive')",
                "    fetch = getter(ind)",
                "    out = []",
                "    for record in seqs:",
                "        try:",
                "            out.append(fetch(record))",
                "        except (KeyError, IndexError):",
                "            continue",
                "    return iter(out)",
            ])

    if kind == 'occurrences':
        if family == 'heldout_valid':
            return _insert_block(source, func, 'max_occurrences', 1, [
                "if type(max_occurrences) is not int or max_occurrences <= 0:",
                "    raise ValueError('max_occurrences must be a positive integer')",
                "if max_occurrences != 1:",
                "    counts = collections.defaultdict(int)",
                "    for item in seq:",
                "        k = item if key is None else key(item)",
                "        if counts[k] < max_occurrences:",
                "            counts[k] += 1",
                "            yield item",
                "    return",
            ])
        if family == 'subtle_legacy_regression':
            # Eagerly materializes seq even in default max_occurrences=1 mode
            return _insert_block(source, func, 'max_occurrences', 1, [
                "if type(max_occurrences) is not int or max_occurrences <= 0:",
                "    raise ValueError('max_occurrences must be a positive integer')",
                "if max_occurrences == 1:",
                "    seq = list(seq)",
            ])
        if family == 'type_or_exception_contract':
            # Allows bool True via isinstance(..., int)
            return _insert_block(source, func, 'max_occurrences', 1, [
                "if not isinstance(max_occurrences, int) or max_occurrences <= 0:",
                "    raise ValueError('max_occurrences must be a positive integer')",
                "if max_occurrences != 1:",
                "    counts = {}",
                "    for item in seq:",
                "        k = item if key is None else key(item)",
                "        counts[k] = counts.get(k, 0) + 1",
                "        if counts[k] <= max_occurrences:",
                "            yield item",
                "    return",
            ])
        if family == 'boundary_off_by_one':
            # Off-by-one: allows max_occurrences + 1 items
            return _insert_block(source, func, 'max_occurrences', 1, [
                "if type(max_occurrences) is not int or max_occurrences <= 0:",
                "    raise ValueError('max_occurrences must be a positive integer')",
                "if max_occurrences != 1:",
                "    counts = {}",
                "    for item in seq:",
                "        k = item if key is None else key(item)",
                "        counts[k] = counts.get(k, 0) + 1",
                "        if counts[k] <= max_occurrences + 1:",
                "            yield item",
                "    return",
            ])
        if family == 'oneshot_or_eager_leak':
            return _insert_block(source, func, 'max_occurrences', 1, [
                "if type(max_occurrences) is not int or max_occurrences <= 0:",
                "    raise ValueError('max_occurrences must be a positive integer')",
                "if max_occurrences != 1:",
                "    seq = list(seq)",
                "    counts = {}",
                "    for item in seq:",
                "        k = item if key is None else key(item)",
                "        counts[k] = counts.get(k, 0) + 1",
                "        if counts[k] <= max_occurrences:",
                "            yield item",
                "    return",
            ])

    raise ValueError(f'Unsupported heldout variant {kind}/{profile}/{family}')


def _compile_complete_type_bug(source: str, func: str) -> str:
    """For generator function partition_all, return a list instead of iterator in enabled mode."""
    node = next(n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef) and n.name == func)
    lines = source.splitlines(keepends=True)
    sig_line = node.lineno - 1
    lines[sig_line] = lines[sig_line].replace('):', ', *, drop_incomplete=False):', 1)
    body_start = node.body[1].lineno - 1 if ast.get_docstring(node) else node.body[0].lineno - 1
    body_end = node.end_lineno
    orig_body = lines[body_start:body_end]
    new_body = [
        "    if drop_incomplete:\n",
        "        return list(partition(n, seq))\n",
        "    def _legacy():\n",
        *["    " + ln for ln in orig_body],
        "    return _legacy()\n",
    ]
    lines[body_start:body_end] = new_body
    out = ''.join(lines)
    ast.parse(out)
    return out


def evaluate_task(task_dir: Path, workers: int = 2) -> dict:
    task_dir = Path(task_dir).resolve()
    meta = json.loads((task_dir / 'metadata.json').read_text(encoding='utf-8'))
    if not meta.get('accepted') or meta.get('provider') != 'iterator-grammar':
        raise ValueError(f'Task {task_dir} is not an accepted iterator-grammar package')
    for rel, expected_sha in meta['sha256'].items():
        p = (task_dir / rel).resolve()
        if not p.is_relative_to(task_dir) or not p.is_file() or sha(p) != expected_sha:
            raise ValueError(f'Frozen hash mismatch in {task_dir.name}: {rel}')
    cfg = json.loads((task_dir.parent / 'adapter.json').read_text(encoding='utf-8'))
    contract = json.loads((task_dir / 'behavioral_contract.json').read_text(encoding='utf-8'))
    candidate = contract['candidate']
    heldout_inputs = json.loads((task_dir / 'validation/heldout_inputs.json').read_text(encoding='utf-8'))
    plans = json.loads((task_dir / 'oracle/witnesses.json').read_text(encoding='utf-8'))

    suites = {
        'witness': (task_dir / 'tests/test_generated.py').read_text(encoding='utf-8'),
        'feature_only': (task_dir / 'validation/test_feature_only.py').read_text(encoding='utf-8'),
        'mixed': (task_dir / 'validation/test_mixed.py').read_text(encoding='utf-8'),
    }
    unstructured_path = task_dir / 'validation/test_unstructured.py'
    if unstructured_path.is_file():
        suites['unstructured'] = unstructured_path.read_text(encoding='utf-8')

    bundle = task_dir.parent / 'baseline.bundle'
    base_commit = meta['base_commit']

    def run_family(family: str) -> dict:
        with tempfile.TemporaryDirectory(prefix='bf-heldout-') as td:
            repo = Path(td) / 'repo'
            clone(bundle, repo)
            git(repo, 'checkout', '--detach', base_commit)
            src_path = repo / cfg['file']
            src_text = src_path.read_text(encoding='utf-8')
            if candidate['rule'] == 'complete' and family == 'type_or_exception_contract':
                patched = _compile_complete_type_bug(src_text, candidate['function'])
            else:
                patched = compile_heldout_variant(src_text, candidate, family)
            src_path.write_text(patched, encoding='utf-8')
            if candidate.get('companion'):
                target = (repo / candidate['companion']).resolve()
                text = target.read_text(encoding='utf-8')
                marker = '    ' + candidate['function'] + ',\n'
                text = text.replace(marker, '', 1)
                text = text.replace('\ndel toolz\n', f"\n{candidate['function']} = toolz.curry(toolz.{candidate['function']})\n\ndel toolz\n", 1)
                target.write_text(text, encoding='utf-8')
            diff = run(['git', 'diff', '--binary', 'HEAD'], repo)
            if diff['code'] or not diff['stdout'].strip():
                raise RuntimeError(f'Failed to build held-out diff for {candidate["id"]}/{family}')
            n_res = native(repo, {**cfg, 'timeout': max(cfg.get('timeout', 60), 90)})
            if n_res['code'] not in (0, 1):
                raise RuntimeError(f"Native test infrastructure failure ({n_res['code']}) on {candidate['id']}/{family}: {n_res['stderr'][-300:]}")
            suite_res = {k: test_run(repo, src) for k, src in suites.items()}
            for sname, sres in suite_res.items():
                if sres['code'] not in (0, 1):
                    raise RuntimeError(f"Suite {sname} infrastructure failure ({sres['code']}) on {candidate['id']}/{family}")
            held_cmp = compare(heldout_inputs, request(repo, cfg, candidate, heldout_inputs))
            wit_cmp = compare(plans['witness'], request(repo, cfg, candidate, plans['witness']))
            expected_valid = (family == 'heldout_valid')
            native_ok = (n_res['code'] == 0)
            return {
                'task': candidate['id'],
                'rule': candidate['rule'],
                'repository': cfg['name'],
                'family': family,
                'expected_valid': expected_valid,
                'native_pass': native_ok,
                'heldout_mismatches': held_cmp['mismatches'],
                'witness_mismatches': wit_cmp['mismatches'],
                **{f'{k}_pass': (v['code'] == 0) for k, v in suite_res.items()},
                'patch_sha256': sha_bytes(diff['stdout'].encode('utf-8')),
            }

    with ThreadPoolExecutor(max_workers=workers) as ex:
        rows = list(ex.map(run_family, HELDOUT_FAMILIES))
    return {'task': candidate['id'], 'repository': cfg['name'], 'rule': candidate['rule'], 'rows': rows}


def sha_bytes(b: bytes) -> str:
    import hashlib
    return hashlib.sha256(b).hexdigest()


def aggregate_heldout(run_dirs: list[Path], out_path: Path, workers: int = 2) -> dict:
    started = time.monotonic()
    task_results = []
    all_rows = []
    for rdir in run_dirs:
        rdir = Path(rdir).resolve()
        summary = json.loads((rdir / 'summary.json').read_text(encoding='utf-8'))
        for t in summary['tasks']:
            if t.get('accepted'):
                res = evaluate_task(rdir / t['task'], workers=workers)
                task_results.append(res)
                all_rows.extend(res['rows'])

    valid_rows = [r for r in all_rows if r['expected_valid']]
    invalid_rows = [r for r in all_rows if not r['expected_valid']]
    methods = ['native_only', 'feature_only', 'mixed', 'witness']
    if all('unstructured_pass' in r for r in all_rows):
        methods.insert(3, 'unstructured')

    summary_scores = {}
    for m in methods:
        if m == 'native_only':
            inv_rej = sum(not r['native_pass'] for r in invalid_rows)
            val_acc = sum(r['native_pass'] for r in valid_rows)
            summary_scores[m] = {
                'invalid_rejected': inv_rej,
                'invalid_total': len(invalid_rows),
                'valid_accepted': val_acc,
                'valid_total': len(valid_rows),
                'false_acceptance_rate': round((len(invalid_rows) - inv_rej) / len(invalid_rows), 4) if invalid_rows else 0.0,
                'false_rejection_rate': round((len(valid_rows) - val_acc) / len(valid_rows), 4) if valid_rows else 0.0,
            }
        else:
            key = f'{m}_pass'
            comb_rej = sum(not (r['native_pass'] and r[key]) for r in invalid_rows)
            comb_acc = sum(r['native_pass'] and r[key] for r in valid_rows)
            suite_rej = sum(not r[key] for r in invalid_rows)
            suite_acc = sum(r[key] for r in valid_rows)
            summary_scores[m] = {
                'combined_invalid_rejected': comb_rej,
                'suite_only_invalid_rejected': suite_rej,
                'invalid_total': len(invalid_rows),
                'combined_valid_accepted': comb_acc,
                'suite_only_valid_accepted': suite_acc,
                'valid_total': len(valid_rows),
                'combined_far': round((len(invalid_rows) - comb_rej) / len(invalid_rows), 4) if invalid_rows else 0.0,
                'suite_only_far': round((len(invalid_rows) - suite_rej) / len(invalid_rows), 4) if invalid_rows else 0.0,
                'combined_frr': round((len(valid_rows) - comb_acc) / len(valid_rows), 4) if valid_rows else 0.0,
            }

    by_family = {}
    for fam in HELDOUT_FAMILIES:
        frows = [r for r in all_rows if r['family'] == fam]
        by_family[fam] = {
            'total': len(frows),
            'native_only_pass': sum(r['native_pass'] for r in frows),
            **{f'{m}_pass': sum(r[f'{m}_pass'] for r in frows) for m in methods if m != 'native_only'},
            **{f'{m}_combined_pass': sum(r['native_pass'] and r[f'{m}_pass'] for r in frows) for m in methods if m != 'native_only'},
        }

    report = {
        'run_dirs': [str(Path(d)) for d in run_dirs],
        'tasks_evaluated': len(task_results),
        'total_candidates': len(all_rows),
        'valid_candidates': len(valid_rows),
        'invalid_candidates': len(invalid_rows),
        'methods': summary_scores,
        'by_family': by_family,
        'rows': all_rows,
        'elapsed_seconds': round(time.monotonic() - started, 3),
        'limitations': [
            'Held-out variants are project-authored Python implementations/defects rather than external human or LLM submissions.',
            'Subtle legacy regressions target eager materialization in legacy/default paths not covered by finite native tests.',
            'Native regression tests and frozen witness suites were never edited or re-selected during held-out evaluation.',
        ],
    }
    dump(out_path, report)
    return report
