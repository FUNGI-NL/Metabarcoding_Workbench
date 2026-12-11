from pathlib import Path
import gzip
import pytest

FASTQ_DIR = Path("data/fastq")

CONTROL_SAMPLES = [
    "SRR5314317",
    "SRR5314332",
    "SRR5314336",
]


def normalize_read_id(header):
    return header.split()[0].removesuffix("/1").removesuffix("/2")


def test_read_pairs_match():

    for run in CONTROL_SAMPLES:

        r1_path = FASTQ_DIR / f"{run}_1.fastq.gz"
        r2_path = FASTQ_DIR / f"{run}_2.fastq.gz"

        assert r1_path.exists()
        assert r2_path.exists()

        with gzip.open(r1_path, "rt") as r1, \
             gzip.open(r2_path, "rt") as r2:

            while True:

                h1 = r1.readline()
                h2 = r2.readline()

                if not h1 and not h2:
                    break

                assert h1 and h2, f"Unequal read counts: {run}"

                assert normalize_read_id(h1) == normalize_read_id(h2), (
                    f"Read pair mismatch in {run}"
                )

                for fastq in (r1, r2):
                    fastq.readline()
                    fastq.readline()
                    fastq.readline()