
import hashlib
import importlib.metadata
import os
import platform
import shutil
import subprocess
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

import yaml


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def package_version(name):
    try:
        return importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        return None


def r_versions():
    rscript = shutil.which("Rscript")
    result = {"rscript_found": bool(rscript), "r_version": None, "packages": {}}

    if not rscript:
        return result

    packages = ["dada2", "ShortRead", "Biostrings"]
    expression = (
        "cat(R.version.string, '\\n'); "
        "for (p in c('dada2','ShortRead','Biostrings')) "
        "{v <- tryCatch(as.character(packageVersion(p)), "
        "error=function(e) NA); cat(p, '\\t', v, '\\n', sep='')}"
    )

    try:
        output = subprocess.run(
            [rscript, "--vanilla", "-e", expression],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        lines = output.stdout.splitlines()
        if lines:
            result["r_version"] = lines[0]
        for line in lines[1:]:
            if "\t" in line:
                name, version = line.split("\t", 1)
                result["packages"][name] = (
                    None if version == "NA" else version
                )
        if output.returncode != 0:
            result["error"] = output.stderr[-2000:]
    except Exception as exc:
        result["error"] = str(exc)

    return result


def start_run(project_root, study, researcher, configuration, input_files):
    root = Path(project_root).resolve()
    run_id = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + uuid.uuid4().hex[:6]
    run_dir = root / "results" / run_id
    run_dir.mkdir(parents=True, exist_ok=False)

    files = []
    for item in input_files:
        path = Path(item)
        record = {"filename": path.name, "exists": path.is_file()}
        if path.is_file():
            record["size_bytes"] = path.stat().st_size
            record["sha256"] = sha256_file(path)
        files.append(record)

    manifest = {
        "manifest_schema_version": "1.0",
        "study": dict(study),
        "researcher": dict(researcher),
        "run": {
            "run_id": run_id,
            "started_utc": now(),
            "finished_utc": None,
            "status": "running",
            "operating_system": platform.platform(),
            "python_version": platform.python_version(),
        },
        "software": {
            "python_packages": {
                name: package_version(name)
                for name in ["streamlit", "pandas", "numpy", "biopython", "PyYAML"]
            },
            "r": r_versions(),
        },
        "input_data": {
            "file_count": len(files),
            "files": files,
        },
        "configuration_selected": dict(configuration),
        "execution": {
            "actual_settings": {},
            "warnings": [],
            "errors": [],
        },
        "results": {
            "output_files": [],
            "sample_count": None,
            "asv_count": None,
        },
    }

    manifest_path = run_dir / "run_manifest.yaml"
    save_manifest(manifest, manifest_path)

    return {
        "run_id": run_id,
        "run_dir": run_dir,
        "manifest_path": manifest_path,
        "manifest": manifest,
    }


def finish_run(
    run,
    project_root,
    actual_settings=None,
    output_files=None,
    status="completed",
    sample_count=None,
    asv_count=None,
    warnings=None,
    errors=None,
):
    root = Path(project_root).resolve()
    manifest = run["manifest"]

    manifest["run"]["finished_utc"] = now()
    manifest["run"]["status"] = status
    manifest["execution"]["actual_settings"] = actual_settings or {}
    manifest["execution"]["warnings"] = warnings or []
    manifest["execution"]["errors"] = errors or []

    for item in output_files or []:
        path = Path(item)
        record = {"filename": path.name, "exists": path.is_file()}
        if path.is_file():
            record["size_bytes"] = path.stat().st_size
            record["sha256"] = sha256_file(path)
        manifest["results"]["output_files"].append(record)

    manifest["results"]["sample_count"] = sample_count
    manifest["results"]["asv_count"] = asv_count

    save_manifest(manifest, run["manifest_path"])
    return run["manifest_path"]


def save_manifest(manifest, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".yaml.tmp")
    with temporary.open("w", encoding="utf-8") as f:
        yaml.safe_dump(
            manifest,
            f,
            sort_keys=False,
            allow_unicode=True,
        )
    temporary.replace(path)
