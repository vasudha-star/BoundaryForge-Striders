"""Explicit file mapping for organizer integration. Not an assumed official schema."""
import json, shutil
from pathlib import Path


def export(task:Path, mapping:Path, output:Path):
    task=task.resolve(); output=output.resolve()
    meta=json.loads((task/'metadata.json').read_text(encoding='utf-8'))
    if not meta['accepted']: raise ValueError('only accepted packages can be exported')
    spec=json.loads(mapping.read_text(encoding='utf-8'))
    if output.exists(): raise ValueError('output exists')
    output.mkdir(parents=True)
    for src,dst in spec['files'].items():
        source=(task/src).resolve(); target=(output/dst).resolve()
        if not source.is_relative_to(task) or not source.is_file() or not target.is_relative_to(output): raise ValueError('invalid export mapping')
        target.parent.mkdir(parents=True,exist_ok=True); shutil.copyfile(source,target)
    if spec.get('include_baseline_bundle'): shutil.copyfile(task.parent/'baseline.bundle',output/'baseline.bundle')
    (output/'export_manifest.json').write_text(json.dumps({'task':meta['task_id'],'base_commit':meta['base_commit'],'mapping':spec,'official_schema_verified':False},indent=2),encoding='utf-8')
