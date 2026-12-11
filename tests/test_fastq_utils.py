
import gzip
from pathlib import Path

import pytest

from scripts.fastq_utils import (
    strip_fastq_ext,
    split_direction,
    clean_sample_name,
    find_pairs,
    check_fastq,
)


# --------------------------------------------------
# 1. strip_fastq_ext()
# --------------------------------------------------

@pytest.mark.parametrize(
    "filename, expected",
    [
        ("sample_R1.fastq.gz", ("sample_R1", ".fastq.gz")),
        ("sample_R2.fq.gz", ("sample_R2", ".fq.gz")),
        ("sample.fastq", ("sample", ".fastq")),
        ("sample.fq", ("sample", ".fq")),
        ("sample.txt", (None, None)),
    ],
)
def test_strip_fastq_ext(filename, expected):
    assert strip_fastq_ext(filename) == expected


# --------------------------------------------------
# 2. split_direction()
# --------------------------------------------------

@pytest.mark.parametrize(
    "filename, expected",
    [
        ("Sample_S1_L001_R1_001.fastq.gz", ("Sample_S1_L001", "1")),
        ("Sample_S1_L001_R2_001.fastq.gz", ("Sample_S1_L001", "2")),
        ("sample_1.fastq.gz", ("sample", "1")),
        ("sample.2.fq.gz", ("sample", "2")),
        ("sample_read1.fastq", ("sample", "1")),
        ("sample_read2.fastq", ("sample", "2")),
        ("sample.fastq.gz", None),
        ("sample.txt", None),
    ],
)
def test_split_direction(filename, expected):
    assert split_direction(filename) == expected


# --------------------------------------------------
# 3. clean_sample_name()
# --------------------------------------------------

@pytest.mark.parametrize(
    "name, expected",
    [
        ("Sample_01", "Sample_01"),
        ("sample one", "sample_one"),
        ("sample/one", "sample_one"),
        ("sample@2026", "sample_2026"),
        ("sample---one", "sample---one"),
    ],
)
def test_clean_sample_name(name, expected):
    assert clean_sample_name(name) == expected


# --------------------------------------------------
# 4. find_pairs()
# --------------------------------------------------

def test_find_pairs_valid_pair(tmp_path):
    (tmp_path / "sample_R1.fastq.gz").touch()
    (tmp_path / "sample_R2.fastq.gz").touch()

    pairs, problems = find_pairs(tmp_path)

    assert "sample" in pairs
    assert pairs["sample"]["1"].name == "sample_R1.fastq.gz"
    assert pairs["sample"]["2"].name == "sample_R2.fastq.gz"
    assert problems == []


def test_find_pairs_missing_reverse_read(tmp_path):
    (tmp_path / "sample_R1.fastq.gz").touch()

    pairs, problems = find_pairs(tmp_path)

    assert pairs == {}
    assert any("missing reverse" in reason for _, reason in problems)


def test_find_pairs_missing_forward_read(tmp_path):
    (tmp_path / "sample_R2.fastq.gz").touch()

    pairs, problems = find_pairs(tmp_path)

    assert pairs == {}
    assert any("missing forward" in reason for _, reason in problems)


def test_find_pairs_duplicate_read(tmp_path):
    (tmp_path / "sample_R1.fastq.gz").touch()
    (tmp_path / "sample_R1.fq.gz").touch()
    (tmp_path / "sample_R2.fastq.gz").touch()

    pairs, problems = find_pairs(tmp_path)

    assert "sample" in pairs
    assert any("duplicate 1" in reason for _, reason in problems)


def test_find_pairs_ignores_non_fastq_files(tmp_path):
    (tmp_path / "notes.txt").touch()

    pairs, problems = find_pairs(tmp_path)

    assert pairs == {}
    assert problems == []


# --------------------------------------------------
# 5. check_fastq()
# --------------------------------------------------

def write_fastq(path, content, compressed=False):
    if compressed:
        with gzip.open(path, "wt", encoding="ascii") as handle:
            handle.write(content)
    else:
        path.write_text(content, encoding="ascii")


def test_check_fastq_valid_plain_file(tmp_path):
    path = tmp_path / "valid.fastq"
    write_fastq(
        path,
        "@read1\nACGT\n+\nIIII\n"
        "@read2\nTGCA\n+\nIIII\n",
    )

    ok, n_reads, reason = check_fastq(path)

    assert ok is True
    assert n_reads == 2
    assert reason == ""


def test_check_fastq_valid_gzip_file(tmp_path):
    path = tmp_path / "valid.fastq.gz"
    write_fastq(path, "@read1\nACGT\n+\nIIII\n", compressed=True)

    ok, n_reads, reason = check_fastq(path)

    assert ok is True
    assert n_reads == 1
    assert reason == ""


def test_check_fastq_empty_file(tmp_path):
    path = tmp_path / "empty.fastq"
    path.write_text("", encoding="ascii")

    ok, n_reads, reason = check_fastq(path)

    assert ok is False
    assert n_reads == 0
    assert reason == "file is empty"


def test_check_fastq_invalid_header(tmp_path):
    path = tmp_path / "invalid.fastq"
    write_fastq(path, "read1\nACGT\n+\nIIII\n")

    ok, n_reads, reason = check_fastq(path)

    assert ok is False
    assert n_reads == 0
    assert "does not start with '@'" in reason


def test_check_fastq_invalid_separator(tmp_path):
    path = tmp_path / "invalid.fastq"
    write_fastq(path, "@read1\nACGT\n-\nIIII\n")

    ok, n_reads, reason = check_fastq(path)

    assert ok is False
    assert n_reads == 0
    assert "no '+' line" in reason


def test_check_fastq_truncated_file(tmp_path):
    path = tmp_path / "truncated.fastq"
    write_fastq(path, "@read1\nACGT\n+\n")

    ok, n_reads, reason = check_fastq(path)

    assert ok is False
    assert n_reads == 0
    assert "truncated" in reason


def test_check_fastq_missing_file(tmp_path):
    path = tmp_path / "missing.fastq"

    ok, n_reads, reason = check_fastq(path)

    assert ok is False
    assert n_reads == 0
    assert "unreadable" in reason


def test_check_fastq_sequence_quality_length_mismatch(tmp_path):
    path = tmp_path / "mismatch.fastq"
    write_fastq(path, "@read1\nACGT\n+\nIII\n")

    ok, n_reads, reason = check_fastq(path)

    # This test is expected to expose a validation gap in the current code.
    assert ok is False
