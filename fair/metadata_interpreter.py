
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

import yaml


def calculate_sha256(path: Path) -> str:
    """Calculate the SHA-256 checksum of a file."""
    digest = hashlib.sha256()

    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)

    return digest.hexdigest()


def _candidate_paths(
    filename: str,
    section: str,
    project_root: Path,
    run_id: str | None,
) -> list[Path]:
    """Return known locations in which a manifest file may be stored."""

    if Path(filename).name != filename:
        # The current manifest format stores filenames, not paths.
        # Prevent unexpected paths from escaping the project directory.
        return []

    if section == "input":
        directories = [
            project_root / "data" / "fastq",
        ]
    else:
        directories = [
            project_root / "results",
            project_root / "dnabarcoder_input",
        ]

        if run_id:
            directories.insert(
                0,
                project_root / "results" / run_id,
            )

    return [directory / filename for directory in directories]


def resolve_manifest_file(
    record: dict[str, Any],
    section: str,
    project_root: Path,
    run_id: str | None,
) -> dict[str, Any]:
    """
    Resolve a manifest file against known project directories.

    Prefer a candidate matching the recorded checksum. If none matches,
    return an existing candidate so that its integrity problem is visible.
    """

    filename = record.get("filename")

    result = {
        "filename": filename,
        "section": section,
        "recorded_exists": record.get("exists"),
        "recorded_size_bytes": record.get("size_bytes"),
        "recorded_sha256": record.get("sha256"),
        "resolved_path": None,
        "file_found": False,
        "size_matches": None,
        "sha256_matches": None,
        "integrity_status": "unresolved",
        "candidate_paths": [],
    }

    if not isinstance(filename, str) or not filename:
        result["integrity_status"] = "invalid_filename"
        return result

    candidates = _candidate_paths(
        filename,
        section,
        project_root,
        run_id,
    )

    existing = [
        path for path in candidates if path.is_file()
    ]

    result["candidate_paths"] = [
        str(path.relative_to(project_root))
        for path in existing
    ]

    if not existing:
        result["integrity_status"] = "file_missing"
        return result

    expected_hash = record.get("sha256")
    expected_size = record.get("size_bytes")

    selected = None

    # Prefer an exact checksum match when the manifest has one.
    if isinstance(expected_hash, str):
        for candidate in existing:
            if calculate_sha256(candidate) == expected_hash:
                selected = candidate
                break

    # If no checksum match exists, retain a candidate for diagnosis.
    if selected is None:
        selected = existing[0]

    actual_size = selected.stat().st_size
    actual_hash = calculate_sha256(selected)

    size_matches = (
        actual_size == expected_size
        if isinstance(expected_size, int)
        else None
    )

    hash_matches = (
        actual_hash == expected_hash
        if isinstance(expected_hash, str)
        else None
    )

    if hash_matches is True and size_matches is not False:
        integrity_status = "verified"
    elif hash_matches is False:
        integrity_status = "checksum_mismatch"
    elif size_matches is False:
        integrity_status = "size_mismatch"
    else:
        integrity_status = "not_verifiable"

    result.update({
        "resolved_path": str(selected.relative_to(project_root)),
        "file_found": True,
        "actual_size_bytes": actual_size,
        "actual_sha256": actual_hash,
        "size_matches": size_matches,
        "sha256_matches": hash_matches,
        "integrity_status": integrity_status,
    })

    return result


def _check_required_fields(
    manifest: dict[str, Any],
) -> list[dict[str, str]]:
    """Check whether essential manifest sections and fields are present."""

    required = {
        "manifest_schema_version": manifest.get(
            "manifest_schema_version"
        ),
        "study": manifest.get("study"),
        "researcher": manifest.get("researcher"),
        "run": manifest.get("run"),
        "software": manifest.get("software"),
        "input_data": manifest.get("input_data"),
        "configuration_selected": manifest.get(
            "configuration_selected"
        ),
        "execution": manifest.get("execution"),
        "results": manifest.get("results"),
    }

    missing = []

    for field, value in required.items():
        if value is None:
            missing.append({
                "field": field,
                "issue": "Required manifest field is missing or null.",
            })

    return missing


def interpret_manifest(
    manifest_path: str | Path,
    project_root: str | Path,
) -> dict[str, Any]:
    """
    Interpret an existing run_manifest.yaml.

    This function is read-only: it does not modify the manifest,
    input files, output files, or pipeline configuration.
    """

    manifest_path = Path(manifest_path).resolve()
    project_root = Path(project_root).resolve()

    if not manifest_path.is_file():
        raise FileNotFoundError(
            f"Manifest not found: {manifest_path}"
        )

    try:
        with manifest_path.open("r", encoding="utf-8") as file:
            manifest = yaml.safe_load(file)
    except yaml.YAMLError as exc:
        raise ValueError(
            f"Invalid YAML manifest: {exc}"
        ) from exc

    if not isinstance(manifest, dict):
        raise ValueError(
            "The manifest must contain a YAML mapping."
        )

    run = manifest.get("run") or {}
    input_data = manifest.get("input_data") or {}
    execution = manifest.get("execution") or {}
    results = manifest.get("results") or {}

    run_id = run.get("run_id")

    issues: list[dict[str, str]] = []

    # Check required manifest fields.
    for missing in _check_required_fields(manifest):
        issues.append({
            "severity": "warning",
            **missing,
        })

    # Resolve and verify input files.
    inputs = [
        resolve_manifest_file(
            record,
            "input",
            project_root,
            run_id,
        )
        for record in input_data.get("files", [])
        if isinstance(record, dict)
    ]

    # Resolve and verify output files.
    outputs = [
        resolve_manifest_file(
            record,
            "output",
            project_root,
            run_id,
        )
        for record in results.get("output_files", [])
        if isinstance(record, dict)
    ]

    # Assess file integrity.
    # Missing files are informational; integrity mismatches are warnings.
    for section_name, records in (
        ("input", inputs),
        ("output", outputs),
    ):
        for record in records:
            status = record["integrity_status"]

            if status != "verified":
                severity = (
                    "info"
                    if status == "file_missing"
                    else "warning"
                )

                issues.append({
                    "severity": severity,
                    "field": (
                        f"{section_name}.{record['filename']}"
                    ),
                    "issue": f"File integrity status: {status}",
                })

    # Preserve the original execution status.
    run_status = run.get("status")

    if run_status == "failed":
        issues.append({
            "severity": "info",
            "field": "run.status",
            "issue": (
                "This execution failed; it must not be represented "
                "as completed."
            ),
        })

    elif run_status == "running":
        issues.append({
            "severity": "warning",
            "field": "run.status",
            "issue": (
                "The manifest describes a run that is still marked "
                "as running."
            ),
        })

    elif run_status != "completed":
        issues.append({
            "severity": "warning",
            "field": "run.status",
            "issue": "Run status is missing or unrecognized.",
        })

    # Assess selected and actual execution settings.
    # Selected settings are not independently verified actual settings.
    selected_settings = (
        manifest.get("configuration_selected") or {}
    )

    actual_settings = (
        execution.get("actual_settings") or {}
    )

    settings_assessment = {
        "selected": selected_settings,
        "recorded_actual": actual_settings,
        "independently_verified": False,
        "note": (
            "The manifest records actual_settings, but the current "
            "application assigns the selected configuration to that "
            "field. Independent verification is not established."
        ),
    }

    if not actual_settings:
        if run_status == "failed":
            issues.append({
                "severity": "info",
                "field": "execution.actual_settings",
                "issue": (
                    "Actual execution settings are unavailable because "
                    "the run failed before they could be recorded."
                ),
            })
        else:
            issues.append({
                "severity": "warning",
                "field": "execution.actual_settings",
                "issue": (
                    "Actual execution settings are missing from "
                    "the manifest."
                ),
            })

    elif selected_settings != actual_settings:
        issues.append({
            "severity": "warning",
            "field": "execution.actual_settings",
            "issue": (
                "Recorded actual settings differ from selected settings. "
                "The difference should be reviewed."
            ),
        })

    # Preserve unknown counts as unknown.
    counts = {
        "sample_count": results.get("sample_count"),
        "asv_count": results.get("asv_count"),
    }

    return {
        "interpreter_version": "0.1.0",
        "source_manifest": str(manifest_path),
        "project_root": str(project_root),
        "manifest_schema_version": manifest.get(
            "manifest_schema_version"
        ),
        "study": manifest.get("study") or {},
        "researcher": manifest.get("researcher") or {},
        "run": run,
        "software": manifest.get("software") or {},
        "inputs": inputs,
        "configuration": settings_assessment,
        "execution": {
            "warnings": execution.get("warnings") or [],
            "errors": execution.get("errors") or [],
        },
        "outputs": outputs,
        "counts": counts,
        "quality_assessment": {
            "input_files_total": len(inputs),
            "input_files_verified": sum(
                item["integrity_status"] == "verified"
                for item in inputs
            ),
            "output_files_total": len(outputs),
            "output_files_verified": sum(
                item["integrity_status"] == "verified"
                for item in outputs
            ),
            "issues": issues,
        },
    }
