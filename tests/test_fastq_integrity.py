from pathlib import Path
import gzip
import pytest

FASTQ_DIR = Path("data/fastq")

CONTROL_SAMPLES = {
    "SRR5314317": "negative",
    "SRR5314332": "positive",
    "SRR5314336": "positive",
}


def count_and_validate_fastq(path):
    """Validate FASTQ structure and return the number of reads."""

    count = 0

    with gzip.open(path, "rt") as fastq:
        while True:
            header = fastq.readline()

            if not header:
                break

            sequence = fastq.readline().strip()
            separator = fastq.readline()
            quality = fastq.readline().strip()

            if not sequence or not separator or not quality:
                raise ValueError(f"Incomplete FASTQ record: {path}")

            if not header.startswith("@"):
                raise ValueError(f"Invalid FASTQ header: {path}")

            if not separator.startswith("+"):
                raise ValueError(f"Invalid FASTQ separator: {path}")

            if len(sequence) != len(quality):
                raise ValueError(f"Sequence/quality length mismatch: {path}")

            count += 1

    return count


@pytest.mark.parametrize("run_accession", CONTROL_SAMPLES)
@pytest.mark.parametrize("direction", ["1", "2"])
def test_fastq_integrity(run_accession, direction):

    path = FASTQ_DIR / f"{run_accession}_{direction}.fastq.gz"

    assert path.exists(), f"Missing FASTQ file: {path}"

    reads = count_and_validate_fastq(path)

    assert reads > 0, f"FASTQ file contains no reads: {path}"