"""In-memory ZIP and artifact export builders with public/private isolation."""
import io
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def build_full_task_zip(run_key: str, task_id: str) -> bytes | None:
    """Package full maintainer bundle (includes reference patch, oracle, and tests)."""
    task_dir = (ROOT / run_key / task_id).resolve()
    if not task_dir.is_relative_to(ROOT.resolve()) or not task_dir.is_dir():
        return None
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for file in sorted(task_dir.rglob("*")):
            if file.is_file():
                zf.write(file, arcname=f"{task_id}/{file.relative_to(task_dir).as_posix()}")
        bundle = task_dir.parent / "baseline.bundle"
        if bundle.is_file():
            zf.write(bundle, arcname=f"{task_id}/baseline.bundle")
        manifest = {
            "task_id": task_id,
            "bundle_type": "maintainer_full_package",
            "contains_private_reference_and_oracle": True,
            "official_schema_verified": False,
        }
        zf.writestr(f"{task_id}/export_manifest.json", json.dumps(manifest, indent=2))
    return buf.getvalue()


def build_public_eval_zip(run_key: str, task_id: str) -> bytes | None:
    """Package public model-evaluation bundle (excludes reference patch, oracle, private tests)."""
    task_dir = (ROOT / run_key / task_id).resolve()
    if not task_dir.is_relative_to(ROOT.resolve()) or not task_dir.is_dir():
        return None
    meta_file = task_dir / "metadata.json"
    req_file = task_dir / "requirements.md"
    contract_file = task_dir / "behavioral_contract.json"
    if not req_file.is_file():
        return None

    meta = json.loads(meta_file.read_text(encoding="utf-8")) if meta_file.is_file() else {}
    contract = json.loads(contract_file.read_text(encoding="utf-8")) if contract_file.is_file() else {}
    public_meta = {
        "task_id": task_id,
        "base_commit": meta.get("base_commit"),
        "provider": meta.get("provider"),
        "bundle_type": "public_evaluation_prompt_bundle",
        "private_artifacts_excluded": ["reference/", "oracle/", "tests/", "validation/"],
        "official_schema_verified": False,
    }
    public_contract = {
        "candidate": {
            "id": contract.get("candidate", {}).get("id", task_id),
            "function": contract.get("candidate", {}).get("function"),
            "rule": contract.get("candidate", {}).get("rule"),
            "signature": contract.get("candidate", {}).get("signature"),
        },
        "scope": contract.get("scope"),
    }

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.write(req_file, arcname=f"{task_id}_public/requirements.md")
        zf.writestr(f"{task_id}_public/public_contract.json", json.dumps(public_contract, indent=2))
        zf.writestr(f"{task_id}_public/export_manifest.json", json.dumps(public_meta, indent=2))
        bundle = task_dir.parent / "baseline.bundle"
        if bundle.is_file():
            zf.write(bundle, arcname=f"{task_id}_public/baseline.bundle")
    return buf.getvalue()


def build_harbor_package_zip(task_id: str, *, public_only: bool = False) -> bytes | None:
    """Package official Harbor v0.25.0 directory from ``tasks/<task_id>``."""
    task_dir = (ROOT / "tasks" / task_id).resolve()
    if not task_dir.is_relative_to((ROOT / "tasks").resolve()) or not task_dir.is_dir():
        return None
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for file in sorted(task_dir.rglob("*")):
            if not file.is_file():
                continue
            rel = file.relative_to(task_dir).as_posix()
            if public_only and (rel.startswith("solution/") or rel.startswith("tests/")):
                continue
            arc = f"{task_id}_agent/{rel}" if public_only else f"{task_id}/{rel}"
            zf.write(file, arcname=arc)
    return buf.getvalue()

