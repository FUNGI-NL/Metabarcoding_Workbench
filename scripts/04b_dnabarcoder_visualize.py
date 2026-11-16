#!/usr/bin/env python
"""
Step 4b (alternative to 04a_visualization.R): visualize the step-3 result with dnabarcoder.

Input  (all produced by earlier steps):
    dnabarcoder_input/asvs.fasta                              ASV sequences
    results/dnabarcoder/asvs.unite2025<REGION>_BLAST.classified   taxonomy from step 3
    results/asv_table.tsv                                     (optional) read counts per ASV

What it does
    1. Builds results/dnabarcoder_viz/asv_taxonomy_table.tsv: one row per ASV with
       kingdom ... species and the total read count (dnabarcoder's visualization tools
       need the ranks as separate columns, which the .classified file does not have).
    2. Krona    : dnabarcoder/classification/visualizeClassification.py -> interactive
                  pie chart (.krona.html), weighted by read counts.
    3. Map      : dnabarcoder/visualization/visualize.py -> 2D map of the ASVs (BLAST
                  similarity, LargeVis embedding) coloured by taxonomic rank (.png).

Requirements
    Krona : KronaTools (provides `ktImportText`). On Windows, if it is not found, the script
            runs it through WSL (KronaTools installed in WSL at ~/krona/bin/ktImportText,
            or `ktImportText` on the WSL PATH). Use --no-wsl to turn this off.
    Map   : BLAST+ and the `LargeVis` executable on your PATH (Linux / macOS / WSL).
    A method whose tool is missing is skipped with a clear message; the other still runs.
    See docs/installation.md.

Examples:
    python scripts/04b_dnabarcoder_visualization.py --region its2
    python scripts/04b_dnabarcoder_visualization.py --region its2 --rank genus,family
    python scripts/04b_dnabarcoder_visualization.py --methods krona
"""
import argparse
import csv
import os
import re
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RANKS = ["kingdom", "phylum", "class", "order", "family", "genus", "species"]
PREFIX_TO_RANK = {"k": "kingdom", "p": "phylum", "c": "class", "o": "order",
                  "f": "family", "g": "genus", "s": "species"}


def parse_args():
    p = argparse.ArgumentParser(description="Visualize step-3 taxonomy with dnabarcoder.",
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--region", default="its2", choices=["its1", "its2", "its"],
                   help="Reference region used in step 3 (default: its2)")
    p.add_argument("--rank", default="genus",
                   help="Rank(s) used to colour the sequence map, comma separated "
                        "(phylum,class,order,family,genus,species). Default: genus")
    p.add_argument("--methods", default="krona,map",
                   help="Which visualizations to run: krona, map or krona,map (default: both)")
    p.add_argument("--classified", type=Path, default=None,
                   help="Step-3 .classified file (default: derived from --region)")
    p.add_argument("--fasta", type=Path, default=PROJECT_ROOT / "dnabarcoder_input" / "asvs.fasta")
    p.add_argument("--asv-table", type=Path, default=PROJECT_ROOT / "results" / "asv_table.tsv")
    p.add_argument("--out", type=Path, default=PROJECT_ROOT / "results" / "dnabarcoder_viz",
                   help="Output folder (default: results/dnabarcoder_viz)")
    p.add_argument("--dnabarcoder-dir", type=Path, default=PROJECT_ROOT / "dnabarcoder")
    p.add_argument("--ncpus", type=int, default=4, help="CPU threads for BLAST/LargeVis (default 4)")
    p.add_argument("--min-alignment-length", type=int, default=50,
                   help="Minimum BLAST alignment length for the map; use 50 for ITS1/ITS2 (default 50)")
    p.add_argument("--dim", type=int, choices=[2, 3], default=2, help="Map dimensions (default 2)")
    p.add_argument("--n-labels", type=int, default=8, help="Number of taxa shown in the map legend (default 8)")
    p.add_argument("--dot-size", type=float, default=3.0, help="Dot size in the map (default 3)")
    p.add_argument("--no-wsl", action="store_true",
                   help="Do not try to run KronaTools through WSL when it is not found")
    p.add_argument("--wsl-distro", default="Ubuntu",
                   help="WSL distribution used for the sequence map fallback on Windows (default: Ubuntu)")
    p.add_argument("--force", action="store_true",
                   help="Recompute the similarity matrix and coordinates (delete cached .sim/.coord files)")
    return p.parse_args()


# ------------------------------------------------------------------ taxonomy table
def parse_full_classification(text):
    """'k__Fungi;p__Asco;...;s__unidentified' -> {rank: name} (missing = 'unidentified')."""
    out = {r: "unidentified" for r in RANKS}
    for part in (text or "").split(";"):
        part = part.strip()
        if len(part) > 3 and part[1:3] == "__" and part[0] in PREFIX_TO_RANK:
            name = part[3:].strip()
            if name and name.lower() not in ("unidentified", "unknown", "incertae_sedis"):
                out[PREFIX_TO_RANK[part[0]]] = name
    return out


def read_read_counts(asv_table):
    """Total reads per ASV id (ASV1 = first column of asv_table.tsv), or None if unavailable."""
    if not asv_table.exists():
        return None
    with open(asv_table, encoding="utf-8") as fh:
        header = fh.readline().rstrip("\n").split("\t")
        n = len(header) - 1
        totals = [0] * n
        for line in fh:
            f = line.rstrip("\n").split("\t")
            for j in range(n):
                if j + 1 < len(f) and f[j + 1] != "":
                    totals[j] += int(float(f[j + 1]))
    return {f"ASV{j + 1}": t for j, t in enumerate(totals)}


def build_table(classified, counts, out_file):
    with open(classified, newline="", encoding="utf-8", errors="replace") as fh:
        reader = csv.DictReader(fh, delimiter="\t")
        cols = {c.strip().lower(): c for c in reader.fieldnames}
        for needed in ("id",):
            if needed not in cols:
                sys.exit(f"ERROR: no '{needed.upper()}' column in {classified}")
        rows = list(reader)
    n_class = 0
    with open(out_file, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["ID"] + RANKS + ["count"])
        for r in rows:
            asv = r[cols["id"]].strip()
            tax = parse_full_classification(r.get(cols.get("full classification", ""), ""))
            if all(v == "unidentified" for v in tax.values()):        # fall back to Prediction + Rank
                pred = (r.get(cols.get("prediction", ""), "") or "").strip()
                rank = (r.get(cols.get("rank", ""), "") or "").strip().lower()
                if pred and rank in tax:
                    tax[rank] = pred
            if any(v != "unidentified" for v in tax.values()):
                n_class += 1
            count = counts.get(asv, 0) if counts is not None else 1
            w.writerow([asv] + [tax[k] for k in RANKS] + [count])
    return len(rows), n_class


# ------------------------------------------------------------------ Krona
def find_krona_import():
    for name in ("ktImportText", "ImportText.pl"):
        path = shutil.which(name)
        if path:
            return path
    return None


def krona_via_wsl(report, html):
    """Run KronaTools installed inside WSL on a report that lives on the Windows drive.
    Returns (ok, message). Uses relative file names after `wsl --cd <folder>`, so no
    Windows-to-Linux path conversion is needed."""
    wsl = shutil.which("wsl")
    if not wsl:
        return False, "WSL was not found"
    script = ("KT=$(command -v ktImportText || echo $HOME/krona/bin/ktImportText); "
              "[ -x $KT ] || exit 127; "
              f"tr -d '\\r' < {report.name} > /tmp/_krona_report.txt && "
              f"$KT /tmp/_krona_report.txt -o {html.name}")
    cmd = [wsl, "--cd", str(report.parent), "--exec", "sh", "-c", script]
    print("[krona] KronaTools not found here; trying KronaTools inside WSL ...", flush=True)
    rc = subprocess.run(cmd).returncode
    if rc == 0 and html.exists():
        return True, ""
    if rc == 127:
        return False, "KronaTools was not found inside WSL (expected ~/krona/bin/ktImportText)"
    return False, f"the WSL command failed (exit code {rc})"


def posix_shims():
    """dnabarcoder's Krona script hard-codes `ImportText.pl` and `firefox`. We run Krona
    ourselves (the name differs between Krona versions), so neutralise those two calls."""
    if os.name == "nt":
        return None
    d = tempfile.mkdtemp(prefix="dnabarcoder_shims_")
    for name in ("ImportText.pl", "firefox"):
        p = Path(d) / name
        p.write_text("#!/bin/sh\nexit 0\n")
        p.chmod(p.stat().st_mode | stat.S_IEXEC)
    return d


def run_krona(args, table, out):
    script = args.dnabarcoder_dir / "classification" / "visualizeClassification.py"
    if not script.exists():
        print(f"[krona] SKIPPED: {script} not found (is dnabarcoder cloned into {args.dnabarcoder_dir}?)")
        return False
    krona_bin = find_krona_import()
    env = dict(os.environ)
    shims = posix_shims()
    if shims:
        env["PATH"] = shims + os.pathsep + env["PATH"]
    cmd = [sys.executable, str(script), "-i", str(table), "-countColumnName", "count", "-o", str(out)]
    print("\n[krona] $", " ".join(cmd), flush=True)
    rc = subprocess.run(cmd, env=env).returncode
    if shims:
        shutil.rmtree(shims, ignore_errors=True)
    report = out / (table.stem + ".krona.report")
    html = out / (table.stem + ".krona.html")
    if rc != 0 or not report.exists():
        print("[krona] FAILED: dnabarcoder did not produce a Krona report.")
        return False

    # dnabarcoder writes a leading empty field for some family-level assignments; drop empty fields.
    cleaned = []
    for line in report.read_text(encoding="utf-8").splitlines():
        fields = [f for f in line.split("\t") if f != ""]
        if len(fields) == 1:                 # ASV with no taxonomy at all: show it as its own slice
            fields.append("unclassified")
        if fields:
            cleaned.append("\t".join(fields))
    # newline="\n": keep Unix line endings on Windows too, so Krona (also when run in WSL) reads clean names
    with open(report, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(cleaned) + "\n")

    if html.exists():
        html.unlink()
    if not krona_bin:
        why = "KronaTools (ktImportText) was not found"
        if not args.no_wsl:
            ok, msg = krona_via_wsl(report, html)
            if ok:
                print(f"[krona] Interactive chart (made with KronaTools in WSL): {html}")
                return True
            why += f"; WSL fallback: {msg}"
        print(f"[krona] Krona report written: {report}\n"
              f"[krona] No HTML was created: {why}. "
              "Install KronaTools and rerun, or see docs/installation.md.")
        return False
    cmd = [krona_bin, str(report), "-o", str(html)]
    print("[krona] $", " ".join(cmd), flush=True)
    subprocess.run(cmd)
    if html.exists():
        print(f"[krona] Interactive chart: {html}")
        return True
    print("[krona] FAILED: Krona did not create the HTML file.")
    return False


# ------------------------------------------------------------------ similarity map
def windows_path_to_wsl(path):
    """Convert a Windows drive path to the standard WSL /mnt/<drive>/ path."""
    value = str(Path(path).resolve())
    match = re.match(r"^([A-Za-z]):[\\/](.*)$", value)
    if not match:
        raise ValueError(
            f"Cannot convert path to WSL format: {value}. "
            "Use a project folder on a Windows drive such as D:\\metabarcoding-workbench."
        )
    drive, remainder = match.groups()
    return f"/mnt/{drive.lower()}/{remainder.replace(chr(92), '/')}"


def run_map_rank_wsl(args, script, table, out, rank):
    """Run dnabarcoder's Linux-only map script inside WSL from the Windows wrapper."""
    wsl = shutil.which("wsl.exe") or shutil.which("wsl")
    if not wsl:
        print("[map] WSL fallback unavailable: wsl.exe was not found.")
        return False

    try:
        linux_script = windows_path_to_wsl(script)
        linux_fasta = windows_path_to_wsl(args.fasta)
        linux_table = windows_path_to_wsl(table)
        linux_out = windows_path_to_wsl(out)
    except ValueError as exc:
        print(f"[map] WSL fallback unavailable: {exc}")
        return False

    argv = [
        "python3", linux_script,
        "-i", linux_fasta, "-c", linux_table,
        "-rank", rank, "-ml", str(args.min_alignment_length),
        "-dim", str(args.dim), "-method", "plot",
        "-o", linux_out, "-prefix", f"asvs_{args.region}",
        "-label", f"{args.region.upper()} ASVs",
        "-n", str(args.n_labels), "-size", str(args.dot_size),
        "-ncpus", str(args.ncpus),
    ]
    shell_cmd = " ".join(shlex.quote(part) for part in argv)
    linux_command = (
        'export PATH="$HOME/LargeVis/Linux:/usr/bin:/bin:$PATH"; '
        f"cd {shlex.quote(linux_out)} || exit 2; "
        'for tool in blastn makeblastdb LargeVis; do '
        'if ! command -v "$tool" >/dev/null 2>&1; then '
        'echo "[map] WSL is missing required executable: $tool" >&2; exit 127; fi; done; '
        'python3 -c "import numpy, matplotlib; from Bio import SeqIO" '
        '|| { echo "[map] WSL Python needs numpy, matplotlib and biopython." >&2; exit 126; }; '
        f"exec {shell_cmd}"
    )
    cmd = [wsl, "--distribution", args.wsl_distro, "--exec", "bash", "-c", linux_command]
    print(f"\n[map] Windows PATH is missing a map tool; trying WSL distribution "
          f"'{args.wsl_distro}' ...", flush=True)
    print("[map] $", " ".join(cmd), flush=True)
    result = subprocess.run(cmd)
    png = out / f"asvs_{args.region}.{rank}.visualization.png"
    if result.returncode == 0 and png.exists():
        print(f"[map] Sequence map ({rank}): {png}")
        return True
    print(f"[map] WSL map run failed for rank '{rank}' (exit code {result.returncode}).")
    return False


def run_map(args, table, out):
    script = args.dnabarcoder_dir / "visualization" / "visualize.py"
    if not script.exists():
        print(f"[map] SKIPPED: {script} not found")
        return False
    missing = [t for t in ("blastn", "makeblastdb", "LargeVis") if not shutil.which(t)]
    use_wsl = os.name == "nt" and bool(missing)
    if missing and not use_wsl:
        print(f"[map] SKIPPED: required tool(s) not on PATH: {', '.join(missing)}.\n"
              "      The sequence map needs BLAST+ and LargeVis (Linux / macOS / WSL). "
              "See docs/installation.md.")
        return False
    if args.force:
        for pat in ("*.sim", "*.coord"):
            for f in out.glob(pat):
                f.unlink()
    ok_all = True
    for rank in [r.strip().lower() for r in args.rank.split(",") if r.strip()]:
        if rank not in RANKS:
            print(f"[map] skipping unknown rank '{rank}'")
            continue
        if use_wsl:
            ok = run_map_rank_wsl(args, script, table, out, rank)
            ok_all = ok and ok_all
            continue

        label = f"{args.region.upper()} ASVs"
        cmd = [sys.executable, str(script), "-i", str(args.fasta.resolve()), "-c", str(table.resolve()),
               "-rank", rank, "-ml", str(args.min_alignment_length), "-dim", str(args.dim),
               "-method", "plot", "-o", str(out.resolve()), "-prefix", f"asvs_{args.region}",
               "-label", label, "-n", str(args.n_labels), "-size", str(args.dot_size),
               "-ncpus", str(args.ncpus)]
        print("\n[map] $", " ".join(cmd), flush=True)
        rc = subprocess.run(cmd, cwd=out).returncode
        png = out / f"asvs_{args.region}.{rank}.visualization.png"
        if rc == 0 and png.exists():
            print(f"[map] Sequence map ({rank}): {png}")
        else:
            print(f"[map] FAILED for rank '{rank}'.")
            ok_all = False
    for f in list(out.glob("db.*")) + [out / "out.txt"]:
        if f.exists():
            f.unlink()
    return ok_all


def main():
    a = parse_args()
    classified = a.classified or (PROJECT_ROOT / "results" / "dnabarcoder" /
                                  f"asvs.unite2025{a.region.upper()}_BLAST.classified")
    if not classified.exists():
        sys.exit(f"ERROR: taxonomy file not found:\n  {classified}\n"
                 f"Run step 3 first: python scripts/03_taxonomy.py --region {a.region}")
    if not a.fasta.exists():
        sys.exit(f"ERROR: ASV FASTA not found: {a.fasta}\nRun step 2 first.")
    methods = {m.strip().lower() for m in a.methods.split(",")}
    unknown = methods - {"krona", "map"}
    if unknown:
        sys.exit(f"ERROR: unknown method(s): {', '.join(sorted(unknown))} (use krona and/or map)")

    a.out.mkdir(parents=True, exist_ok=True)
    counts = read_read_counts(a.asv_table)
    table = a.out / "asv_taxonomy_table.tsv"
    n, n_class = build_table(classified, counts, table)
    print(f"Taxonomy file : {classified}")
    print(f"ASVs          : {n}  (classified at least to kingdom: {n_class})")
    print(f"Weighting     : {'read counts from ' + a.asv_table.name if counts is not None else 'none (each ASV counted once)'}")
    print(f"Table written : {table}")

    results = {}
    if "krona" in methods:
        results["krona"] = run_krona(a, table, a.out)
    if "map" in methods:
        results["map"] = run_map(a, table, a.out)

    print("\n" + "=" * 60)
    for k, v in results.items():
        print(f"  {k:6s}: {'done' if v else 'not created (see messages above)'}")
    print(f"Output folder: {a.out}")
    if results and not any(results.values()):
        sys.exit(1)


if __name__ == "__main__":
    main()