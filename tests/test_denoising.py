from pathlib import Path
import pandas as pd
import pytest

RESULTS_DIR = Path("results")


@pytest.fixture
def asv_table():
    path = RESULTS_DIR / "asv_table.tsv"

    assert path.exists(), "ASV table is missing"

    return pd.read_csv(path, sep="\t", index_col=0)


def test_asv_table_not_empty(asv_table):
    assert not asv_table.empty


def test_asv_table_has_samples(asv_table):
    assert asv_table.shape[0] > 0


def test_asv_table_has_asvs(asv_table):
    assert asv_table.shape[1] > 0


def test_asv_abundances_are_non_negative(asv_table):
    assert (asv_table >= 0).all().all()


def test_asv_abundances_are_integers(asv_table):
    assert (asv_table % 1 == 0).all().all()