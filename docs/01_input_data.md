# Step 1: Input data

The pipeline works on **paired-end** FASTQ files. Whichever route you take, step 1 ends with the same result: pairs named `<sample>_1.fastq.gz` and `<sample>_2.fastq.gz` in `data/fastq/`.

## Route A: download a BioProject (01_download.py)

Queries the European Nucleotide Archive (ENA) for a BioProject and downloads the paired reads.

```
python scripts/01_download.py PRJNA934949 --limit 5
```

| Option | Meaning |
|---|---|
| `bioproject` | BioProject accession, e.g. `PRJNA934949` |
| `--limit N` | Download only the first N runs  |
| `--library-name`, `--library-strategy` | Keep only runs with this library name or strategy |
| `--fastq-dir`, `--results-dir` | Change the destination folders |
| `--dry-run` | Write the manifest and list the selected runs, without downloading |

Output: FASTQ files in `data/fastq/` and `results/<bioproject>_download_manifest.tsv`.

Check the project on ENA first: the pipeline needs paired-end reads and the project may mix amplicons (for example ITS and 18S).

## Route B: use your own FASTQ files (01b_import_local.py)

Use this for your own sequencing run. Put all your paired-end files in one folder (the original files are never modified) and run:

```
python scripts/01b_import_local.py my_fastq
```

The script
1. finds forward/reverse pairs, whatever the naming convention:
   `Sample_S1_L001_R1_001.fastq.gz` / `..._R2_001.fastq.gz` (Illumina), `sample_R1.fastq.gz` / `sample_R2.fq.gz`, `sample_1.fastq.gz` / `sample_2.fastq.gz`; plain `.fastq` / `.fq` files are compressed automatically;
2. checks that each file is readable, correctly formed and that R1 and R2 contain the same number of reads;
3. places the valid pairs in `data/fastq/` with the standard names, and writes `results/local_import_manifest.tsv` listing what was imported or skipped and why.

| Option | Meaning |
|---|---|
| `input_dir` | Folder with your FASTQ files |
| `--mode copy\|link\|move` | `copy` (default), `link` (symbolic links, saves space; may need administrator rights on Windows), or `move` |
| `--clean` | First remove existing FASTQ files from `data/fastq/` (use it when switching from a downloaded dataset to your own, so the two are not mixed) |
| `--recursive` | Also look in sub-folders |
| `--no-check` | Skip the read-by-read validity check (faster for very large files) |
| `--dry-run` | Show what would happen without changing anything |

Notes
- **Sample names** come from the file name before the `R1`/`R2` tag, with unusual characters replaced by `_`. Name your files so that this part is unique per sample.
- **Several lanes per sample** (`_L001`, `_L002`) are treated as separate samples. Merge the lanes first if you want one sample.
- **Single-end data** is not supported and is reported as skipped.
- **Primers**: if your reads still contain primers, remove them in step 2 (QIIME 2 route: `--primer-f` and `--primer-r`).
- In the notebook set `INPUT_MODE = "local"` and `LOCAL_FASTQ_DIR`. If Jupyter runs on your own computer, just point to the folder. If Jupyter runs on a remote server, upload your files with the Jupyter file browser first.
