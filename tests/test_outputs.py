from pathlib import Path
import pytest

OUTPUT_FILES = [
    Path("results/asv_table.tsv"),
    Path("results/read_tracking.tsv"),
    Path("results/seqtab_nochim.rds"),
    Path("dnabarcoder_input/asvs.fasta"),
]


@pytest.mark.parametrize("path", OUTPUT_FILES)
def test_output_exists(path):
    assert path.exists(), f"Missing output: {path}"


@pytest.mark.parametrize("path", OUTPUT_FILES)
def test_output_not_empty(path):
    assert path.stat().st_size > 0, f"Empty output: {path}"