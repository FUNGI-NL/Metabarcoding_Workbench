"""
Shared helpers for the FASTQ input scripts (01b_import_local.py, 02b_qiime2.py).

Standard layout used by the whole workbench (what 02_dada2.R expects):
    data/fastq/<sample>_1.fastq.gz   (forward reads)
    data/fastq/<sample>_2.fastq.gz   (reverse reads)
"""
import gzip
import re
from pathlib import Path

FASTQ_EXTS = (".fastq.gz", ".fq.gz", ".fastq", ".fq")

# Read-direction tags, most specific first. Group 1 = sample prefix, group 2 = direction.
_DIRECTION_PATTERNS = [
    re.compile(r"^(?P<sample>.+?)[._-]R(?P<dir>[12])(?:[._-]\d{3})?$", re.IGNORECASE),  # S1_R1, S1_R1_001
    re.compile(r"^(?P<sample>.+?)[._-](?P<dir>[12])$"),                                  # S1_1, S1.2
    re.compile(r"^(?P<sample>.+?)[._-]read(?P<dir>[12])$", re.IGNORECASE),               # S1_read1
]


def strip_fastq_ext(name):
    """Return (stem, extension) for a FASTQ file name, or (None, None) if not FASTQ."""
    lower = name.lower()
    for ext in FASTQ_EXTS:
        if lower.endswith(ext):
            return name[: -len(ext)], ext
    return None, None


def split_direction(filename):
    """'Sample_S1_L001_R1_001.fastq.gz' -> ('Sample_S1_L001', '1'). None if no R1/R2 tag."""
    stem, _ = strip_fastq_ext(filename)
    if stem is None:
        return None
    for pat in _DIRECTION_PATTERNS:
        m = pat.match(stem)
        if m:
            return m.group("sample"), m.group("dir")
    return None


def clean_sample_name(name):
    """Keep letters, digits, '.', '-' and '_' only (safe for R, QIIME 2 and file names)."""
    return re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("_")


def find_pairs(folder, recursive=False):
    """
    Find forward/reverse FASTQ pairs in a folder.
    Returns (pairs, problems):
      pairs    = {sample: {"1": Path, "2": Path}}
      problems = list of (file_or_sample, reason)
    """
    folder = Path(folder)
    files = sorted(folder.rglob("*") if recursive else folder.glob("*"))
    found = {}
    problems = []
    for f in files:
        if not f.is_file() or strip_fastq_ext(f.name)[0] is None:
            continue
        parsed = split_direction(f.name)
        if parsed is None:
            problems.append((f.name, "no R1/R2 (or _1/_2) tag in the file name"))
            continue
        sample, direction = parsed
        sample = clean_sample_name(sample)
        slot = found.setdefault(sample, {})
        if direction in slot:
            problems.append((f.name, f"duplicate {direction} read file for sample '{sample}' "
                                     f"(also {slot[direction].name}); are there several lanes?"))
            continue
        slot[direction] = f
    pairs = {}
    for sample, slot in found.items():
        if "1" in slot and "2" in slot:
            pairs[sample] = slot
        else:
            missing = "reverse (R2)" if "1" in slot else "forward (R1)"
            problems.append((sample, f"missing {missing} file"))
    return pairs, problems


def check_fastq(path, max_records=None):
    """
    Check that a (gzipped or plain) FASTQ file is readable and well formed.
    Returns (ok, n_reads, reason). Reads the whole file unless max_records is set.
    """
    path = Path(path)
    opener = gzip.open if path.name.lower().endswith(".gz") else open
    n_lines = 0
    try:
        with opener(path, "rt", encoding="ascii", errors="strict") as fh:
            for i, line in enumerate(fh):
                n_lines += 1
                pos = i % 4
                if pos == 0 and not line.startswith("@"):
                    return False, 0, f"record {i // 4 + 1} does not start with '@'"
                if pos == 2 and not line.startswith("+"):
                    return False, 0, f"record {i // 4 + 1} has no '+' line"
                if max_records and n_lines >= 4 * max_records:
                    break
    except (OSError, EOFError, UnicodeDecodeError) as exc:
        return False, 0, f"unreadable ({type(exc).__name__}: {exc})"
    if n_lines == 0:
        return False, 0, "file is empty"
    if n_lines % 4 != 0 and not max_records:
        return False, 0, "truncated (line count is not a multiple of 4)"
    return True, n_lines // 4, ""
