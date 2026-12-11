
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


RO_CRATE_CONTEXT = "https://w3id.org/ro/crate/1.1/context"


def _safe_id(value: str) -> str:
    """Convert a value into a readable fragment identifier."""
    value = re.sub(r"[^A-Za-z0-9._-]+", "-", str(value))
    return value.strip("-") or "unknown"


def _json_safe(value: Any) -> Any:
    """Convert values into JSON-serializable structures."""
    if isinstance(value, Path):
        return value.as_posix()

    if isinstance(value, dict):
        return {str(k): _json_safe(v) for k, v in value.items()}

    if isinstance(value, (list, tuple)):
        return [_json_safe(v) for v in value]

    if isinstance(value, (str, int, float, bool)) or value is None:
        return value

    return str(value)


def _property(name: str, value: Any) -> dict | None:
    """Create a Schema.org PropertyValue for custom metadata."""
    if value is None:
        return None

    return {
        "@type": "PropertyValue",
        "name": name,
        "value": _json_safe(value),
    }


def _add_properties(entity: dict, properties: list[dict | None]) -> None:
    """Attach non-empty additionalProperty values without overwriting."""
    values = [item for item in properties if item is not None]

    if values:
        entity.setdefault("additionalProperty", []).extend(values)

def _file_entity(
    record: dict,
    category: str,
    run_id: str,
    index: int,
) -> dict:
    """
    Describe an input or output file.

    The file itself is not copied into this metadata-only crate.
    Its project-relative location and integrity information are recorded.
    """
    filename = str(record.get("filename") or f"unknown-{index}")

    if category == "input":
        relative_path = f"data/fastq/{filename}"
    else:
        resolved_path = record.get("resolved_path")
        relative_path = (
            Path(resolved_path).as_posix()
            if resolved_path
            else filename
        )

    integrity_status = record.get(
        "integrity_status",
        "not_assessed",
    )

    file_id = f"#{category}-{_safe_id(filename)}-{index}"

    entity = {
        "@id": file_id,
        "@type": "File",
        "name": filename,
        "identifier": relative_path,
        "description": (
            f"{category.capitalize()} file referenced by analysis run "
            f"{run_id}. The file is not included in this metadata-only crate."
        ),
    }

    _add_properties(
        entity,
        [
            _property("Integrity status", integrity_status),
            _property(
                "Recorded SHA-256",
                record.get("recorded_sha256"),
            ),
            _property(
                "Current SHA-256",
                record.get("actual_sha256"),
            ),
            _property(
                "Recorded size in bytes",
                record.get("recorded_size_bytes"),
            ),
            _property(
                "Current size in bytes",
                record.get("actual_size_bytes"),
            ),
            _property(
                "File found during verification",
                record.get("file_found"),
            ),
            _property(
                "SHA-256 matches recorded value",
                record.get("sha256_matches"),
            ),
            _property(
                "File size matches recorded value",
                record.get("size_matches"),
            ),
            _property(
                "Crate inclusion",
                "Not included; metadata reference only",
            ),
        ],
    )

    return entity


def _software_entities(software: dict, graph: list) -> list[dict]:
    """Create SoftwareApplication entities from interpreter metadata."""
    references = []

    python_packages = software.get("python_packages", {})

    if isinstance(python_packages, dict):
        for package, version in sorted(python_packages.items()):
            entity_id = f"#software-python-{_safe_id(package)}"

            graph.append(
                {
                    "@id": entity_id,
                    "@type": "SoftwareApplication",
                    "name": package,
                    "softwareVersion": str(version),
                    "applicationCategory": "Python package",
                }
            )

            references.append({"@id": entity_id})

    r_information = software.get("r", {})

    if isinstance(r_information, dict):
        r_version = r_information.get("r_version")

        if r_version:
            entity_id = "#software-r"

            graph.append(
                {
                    "@id": entity_id,
                    "@type": "SoftwareApplication",
                    "name": "R",
                    "softwareVersion": str(r_version).strip(),
                }
            )

            references.append({"@id": entity_id})

        r_packages = r_information.get("packages", {})

        if isinstance(r_packages, dict):
            for package, version in sorted(r_packages.items()):
                entity_id = f"#software-r-{_safe_id(package)}"

                graph.append(
                    {
                        "@id": entity_id,
                        "@type": "SoftwareApplication",
                        "name": package,
                        "softwareVersion": str(version),
                        "applicationCategory": "R package",
                    }
                )

                references.append({"@id": entity_id})

    return references


def generate_rocrate(
    interpreted_metadata: dict,
    output_dir: str | Path,
    crate_name: str | None = None,
) -> Path:
    """
    Generate an RO-Crate 1.1 metadata-only crate.

    Parameters
    ----------
    interpreted_metadata:
        Dictionary returned by interpret_manifest().
    output_dir:
        Directory in which ro-crate-metadata.json is created.
    crate_name:
        Optional display name for the crate.

    Returns
    -------
    Path
        Path to the generated metadata JSON file.
    """
    if not isinstance(interpreted_metadata, dict):
        raise TypeError("interpreted_metadata must be a dictionary.")

    run = interpreted_metadata.get("run") or {}
    study = interpreted_metadata.get("study") or {}
    researcher = interpreted_metadata.get("researcher") or {}
    software = interpreted_metadata.get("software") or {}
    configuration = interpreted_metadata.get("configuration") or {}
    execution = interpreted_metadata.get("execution") or {}
    counts = interpreted_metadata.get("counts") or {}
    quality = interpreted_metadata.get("quality_assessment") or {}

    if not isinstance(run, dict):
        run = {}

    run_id = str(run.get("run_id") or "unknown-run")
    run_status = str(run.get("status") or "unknown")

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    graph = [
        {
            "@id": "ro-crate-metadata.json",
            "@type": "CreativeWork",
            "conformsTo": {
                "@id": "https://w3id.org/ro/crate/1.1"
            },
            "about": {"@id": "./"},
        }
    ]

    root_dataset = {
        "@id": "./",
        "@type": "Dataset",
        "name": (
            crate_name
            or study.get("study_name")
            or f"Metabarcoding analysis {run_id}"
        ),
        "description": (
            study.get("description")
            or "Metadata-only fungal ITS metabarcoding analysis crate."
        ),
        "datePublished": datetime.now(timezone.utc).isoformat(),
    }

    graph.append(root_dataset)

    # Study information
    study_id = None

    if study:
        study_id = "#study"

        study_entity = {
            "@id": study_id,
            "@type": "Dataset",
            "name": study.get("study_name", "Unnamed study"),
        }

        if study.get("description"):
            study_entity["description"] = study["description"]

        graph.append(study_entity)
        root_dataset.setdefault("hasPart", []).append(
            {"@id": study_id}
        )

    # Researcher information
    researcher_id = None

    if researcher:
        researcher_id = "#researcher"

        researcher_entity = {
            "@id": researcher_id,
            "@type": "Person",
        }

        if researcher.get("name"):
            researcher_entity["name"] = researcher["name"]

        if researcher.get("institution"):
            institution_id = "#institution"

            graph.append(
                {
                    "@id": institution_id,
                    "@type": "Organization",
                    "name": researcher["institution"],
                }
            )

            researcher_entity["affiliation"] = {
                "@id": institution_id
            }

        if researcher.get("department"):
            _add_properties(
                researcher_entity,
                [
                    _property(
                        "Department",
                        researcher["department"],
                    )
                ],
            )

        graph.append(researcher_entity)

    # Analysis run
    run_entity = {
        "@id": f"#run-{_safe_id(run_id)}",
        "@type": "CreateAction",
        "name": f"Metabarcoding analysis run {run_id}",
        "actionStatus": (
            "CompletedActionStatus"
            if run_status.lower() == "completed"
            else "FailedActionStatus"
            if run_status.lower() == "failed"
            else "PotentialActionStatus"
        ),
    }

    if run.get("started_utc"):
        run_entity["startTime"] = run["started_utc"]

    if run.get("finished_utc"):
        run_entity["endTime"] = run["finished_utc"]

    if researcher_id:
        run_entity["agent"] = {"@id": researcher_id}

    if study_id:
        run_entity["object"] = [{"@id": study_id}]

    _add_properties(
        run_entity,
        [
            _property("Run identifier", run_id),
            _property("Run status", run_status),
            _property(
                "Operating system",
                run.get("operating_system"),
            ),
            _property(
                "Python interpreter version",
                run.get("python_version"),
            ),
            _property(
                "Manifest schema version",
                interpreted_metadata.get("manifest_schema_version"),
            ),
            _property(
                "Interpreter version",
                interpreted_metadata.get("interpreter_version"),
            ),
            _property(
                "Source manifest",
                interpreted_metadata.get("source_manifest"),
            ),
        ],
    )

    # Selected and recorded execution settings
    selected_settings = configuration.get("selected")
    recorded_actual = configuration.get("recorded_actual")

    _add_properties(
        run_entity,
        [
            _property("Selected configuration", selected_settings),
            _property("Recorded actual settings", recorded_actual),
            _property(
                "Actual settings independently verified",
                configuration.get("independently_verified"),
            ),
            _property(
                "Configuration verification note",
                configuration.get("note"),
            ),
            _property("Execution errors", execution.get("errors")),
            _property("Execution warnings", execution.get("warnings")),
            _property("Sample count", counts.get("sample_count")),
            _property("ASV count", counts.get("asv_count")),
        ],
    )

    graph.append(run_entity)
    root_dataset.setdefault("hasPart", []).append(
        {"@id": run_entity["@id"]}
    )

    # Software and versions
    software_references = _software_entities(software, graph)

    if software_references:
        run_entity["instrument"] = software_references

    # Input and output files
    for category, records in (
        ("input", interpreted_metadata.get("inputs", [])),
        ("output", interpreted_metadata.get("outputs", [])),
    ):
        if not isinstance(records, list):
            continue

        for index, record in enumerate(records):
            if not isinstance(record, dict):
                continue

            entity = _file_entity(
                record,
                category,
                run_id,
                index,
            )

            graph.append(entity)

            root_dataset["hasPart"].append(
                {"@id": entity["@id"]}
            )

            relation = "object" if category == "input" else "result"

            run_entity.setdefault(relation, [])

            run_entity[relation].append(
                {"@id": entity["@id"]}
            )

    # Overall quality assessment
    _add_properties(
        run_entity,
        [
            _property(
                "Input files total",
                quality.get("input_files_total"),
            ),
            _property(
                "Input files verified",
                quality.get("input_files_verified"),
            ),
            _property(
                "Output files total",
                quality.get("output_files_total"),
            ),
            _property(
                "Output files verified",
                quality.get("output_files_verified"),
            ),
            _property(
                "Quality assessment issues",
                quality.get("issues"),
            ),
        ],
    )

    crate = {
        "@context": RO_CRATE_CONTEXT,
        "@graph": graph,
    }

    metadata_file = output_path / "ro-crate-metadata.json"

    metadata_file.write_text(
        json.dumps(
            _json_safe(crate),
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    return metadata_file
