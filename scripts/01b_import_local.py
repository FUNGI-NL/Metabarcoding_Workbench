#!/usr/bin/env python
"""
Step 1 (alternative): use your OWN paired-end FASTQ files instead of downloading
a BioProject.

The script looks for forward/reverse pairs in a folder, checks that the files are
valid, and places them in data/fastq/ using the naming the rest of the workbench
expects:

    data/fastq/<sample>_1.fastq.gz
    data/fastq/<sample>_2.fastq.gz

Recognised input names (any mix):
    Sample_S1_L001_R1_001.fastq.gz / ..._R2_001.fastq.gz     (Illumina / bcl2fastq)
    sample_R1.fastq.gz / sample_R2.fq.gz
    sample_1.fastq.gz  / sample_2.fastq.gz                    (ENA style)
    uncompressed .fastq / .fq files (they are gzipped on import)

Examples:
    python scripts/01b_import_local.py my_fastq
    python scripts/01b_import_local.py D:/sequencing/run42 --mode link
    python scripts/01b_import_local.py my_fastq --dry-run
"""
import argparse
import csv
import gzip
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fastq_utils import find_pairs, check_fastq  # noqa: E402

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def parse_args():
    p = argparse.ArgumentParser(description="Import your own paired-end FASTQ files.",
                                formatter_class=argparse.RawDescriptionHelpFormatter,
                                epilog="Examples:" + __doc__.split("Examples:")[1])
    p.add_argument("input_dir", type=Path, help="Folder that contains your FASTQ files")
    p.add_argument("--fastq-dir", type=Path, default=PROJECT_ROOT / "data" / "fastq",
                   help="Destination folder (default: <project>/data/fastq)")
    p.add_argument("--results-dir", type=Path, default=PROJECT_ROOT / "results",
                   help="Where to write the import manifest (default: <project>/results)")
    p.add_argument("--mode", choices=["copy", "link", "move"], default="copy",
                   help="copy (default, safe), link (symlink, saves disk space; may need "
                        "admin rights on Windows) or move")
    p.add_argument("--recursive", action="store_true", help="Also look in sub-folders")
    p.add_argument("--no-check", action="store_true",
                   help="Skip the (slower) read-by-read FASTQ validity check")
    p.add_argument("--dry-run", action="store_true",
                   help="Show what would be imported, but do not touch any files")
    p.add_argument("--clean", action="store_true",
                   help="Remove existing FASTQ files from the destination folder first "
                        "(use this when switching from a downloaded dataset to your own)")
    return p.parse_args()


def place(src, dest, mode):
    """Put src at dest (gzip-compressing plain FASTQ files). Returns nothing."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() or dest.is_symlink():
        dest.unlink()
    src_is_gz = src.name.lower().endswith(".gz")
    if src_is_gz and mode == "link":
        os.symlink(src.resolve(), dest)
    elif src_is_gz:
        (shutil.move if mode == "move" else shutil.copy2)(src, dest)
    else:  # plain FASTQ -> compress
        with open(src, "rb") as fin, gzip.open(dest, "wb") as fout:
            shutil.copyfileobj(fin, fout)
        if mode == "move":
            src.unlink()


def main():
    args = parse_args()
    if not args.input_dir.is_dir():
        sys.exit(f"ERROR: input folder not found: {args.input_dir}")

    pairs, problems = find_pairs(args.input_dir, recursive=args.recursive)
    print(f"Input folder : {args.input_dir.resolve()}")
    print(f"Destination  : {args.fastq_dir.resolve()}")
    print(f"Pairs found  : {len(pairs)}")

    rows = []
    for item, reason in problems:
        print(f"  [skipped] {item}: {reason}")
        rows.append({"sample": item, "forward": "", "reverse": "", "reads_forward": "",
                     "reads_reverse": "", "status": "SKIP", "reason": reason})

    same_dir = args.input_dir.resolve() == args.fastq_dir.resolve()
    if same_dir:
        print("Note: the input folder is already the destination folder; files are checked "
              "and renamed only if needed, nothing is cleaned or copied.")
    if args.clean and not same_dir and not args.dry_run and args.fastq_dir.exists():
        old = [f for f in args.fastq_dir.glob("*.fastq.gz")]
        for f in old:
            f.unlink()
        print(f"Removed {len(old)} existing FASTQ files from {args.fastq_dir}")

    imported = 0
    for sample, slot in sorted(pairs.items()):
        f, r = slot["1"], slot["2"]
        ok, nf, rf = True, "", ""
        reason = ""
        if not args.no_check:
            ok_f, n_f, why_f = check_fastq(f)
            ok_r, n_r, why_r = check_fastq(r)
            nf, rf = n_f, n_r
            problems_here = []
            if not ok_f:
                problems_here.append(f"forward: {why_f}")
            if not ok_r:
                problems_here.append(f"reverse: {why_r}")
            if ok_f and ok_r and n_f != n_r:
                problems_here.append(f"read counts differ (R1={n_f}, R2={n_r})")
            ok = not problems_here
            reason = " | ".join(problems_here)
        if not ok:
            print(f"  [skipped] {sample}: {reason}")
            rows.append({"sample": sample, "forward": f.name, "reverse": r.name,
                         "reads_forward": nf, "reads_reverse": rf, "status": "SKIP", "reason": reason})
            continue
        if same_dir and f.name == f"{sample}_1.fastq.gz" and r.name == f"{sample}_2.fastq.gz":
            print(f"  [ok] {sample} (already in place)")
            imported += 1
            rows.append({"sample": sample, "forward": f.name, "reverse": r.name, "reads_forward": nf,
                         "reads_reverse": rf, "status": "IN PLACE", "reason": ""})
            continue
        if args.dry_run:
            print(f"  [dry-run] {sample}: {f.name} + {r.name}  ->  {sample}_1/2.fastq.gz"
                  + (f"  ({nf} read pairs)" if nf != "" else ""))
        else:
            place(f, args.fastq_dir / f"{sample}_1.fastq.gz", args.mode)
            place(r, args.fastq_dir / f"{sample}_2.fastq.gz", args.mode)
            print(f"  [ok] {sample}" + (f"  ({nf} read pairs)" if nf != "" else ""))
        imported += 1
        rows.append({"sample": sample, "forward": f.name, "reverse": r.name,
                     "reads_forward": nf, "reads_reverse": rf,
                     "status": "DRY-RUN" if args.dry_run else "IMPORTED", "reason": ""})

    if not args.dry_run:
        args.results_dir.mkdir(parents=True, exist_ok=True)
        manifest = args.results_dir / "local_import_manifest.tsv"
        with open(manifest, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, lineterminator="\n", fieldnames=["sample", "forward", "reverse", "reads_forward",
                                               "reads_reverse", "status", "reason"], delimiter="\t")
            w.writeheader()
            w.writerows(rows)
        print(f"\nManifest: {manifest}")

    print(f"\nDone: {imported} sample(s) {'would be ' if args.dry_run else ''}imported, "
          f"{len(problems) + sum(1 for r in rows if r['status'] == 'SKIP' and r['sample'] in pairs)} skipped.")
    if imported == 0:
        sys.exit("ERROR: no usable paired-end FASTQ files were found.")
    if not args.dry_run:
        print("Next: Rscript scripts/02_dada2.R   (or python scripts/02b_qiime2.py)")


if __name__ == "__main__":
    main()
