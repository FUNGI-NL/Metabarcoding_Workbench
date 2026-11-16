# Step 2: Filtering, denoising and the ASV table

This step removes low-quality reads, corrects sequencing errors, merges the forward and reverse reads, removes chimeras and produces the table of **ASVs** (amplicon sequence variants, exact sequences) and how many reads of each occur in each sample. Both routes use the DADA2 algorithm and write identical file formats.

| | DADA2 in R | QIIME 2 |
|---|---|---|
| Script | `scripts/02_dada2.R` | `scripts/02b_qiime2.py` |
| Runs on | Windows, Linux, macOS | Linux, macOS, **WSL2** (not native Windows) |
| Settings | `R/config.R` and the script | command-line options |
| Extra outputs | | `.qza` / `.qzv` artifacts in `results/qiime2/` |

## Outputs (both routes)

| File | Contents |
|---|---|
| `results/asv_table.tsv` | One row per sample, one column per ASV sequence, read counts |
| `dnabarcoder_input/asvs.fasta` | The ASV sequences named `ASV1`, `ASV2`, ... (input of step 3) |
| `results/read_tracking.tsv` | Reads remaining after each stage, per sample |
| `results/fastq_integrity_report.tsv` | Which input files were valid; invalid pairs are skipped |
| `results/seqtab_nochim.rds` | R version of the table (DADA2 route only) |

## Route A: DADA2 (R)

```
Rscript scripts/02_dada2.R
```

Settings used (in the script): `maxN = 0`, `maxEE = c(2, 2)`, `truncQ = 2`, PhiX removal, no fixed truncation length (ITS lengths vary), chimera removal, and `MIN_OVERLAP` (from `R/config.R`) as the minimum overlap to merge pairs. On Windows the script runs single-threaded, so it is slow (tens of minutes for a few samples) and prints its output only when it finishes.

## Route B: QIIME 2

Requires QIIME 2 installed and activated (see [installation.md](installation.md)).

```
python scripts/02b_qiime2.py
python scripts/02b_qiime2.py --threads 8
python scripts/02b_qiime2.py --primer-f GCATCGATGAAGAACGCAGC --primer-r TCCTCCGCTTATTGATATGC
python scripts/02b_qiime2.py --min-feature-frequency 10 --min-sample-reads 1000
```

What it does: checks the FASTQ files, imports them into QIIME 2, optionally removes primers (`qiime cutadapt trim-paired`), runs `qiime dada2 denoise-paired`, optionally filters rare ASVs and small samples (`qiime feature-table filter-*`), writes QIIME 2 summaries, and exports the results to the files in the table above.

| Option | Default | Meaning |
|---|---|---|
| `--threads` | 1 | CPU threads for DADA2 (0 = all cores) |
| `--primer-f`, `--primer-r` | none | Primers to trim from the 5' end of R1 / R2; read pairs without the primer are discarded unless `--keep-untrimmed` |
| `--max-ee` | 2 | Maximum expected errors per read |
| `--trunc-q` | 2 | Truncate a read at the first base with this quality or lower |
| `--trunc-len-f`, `--trunc-len-r` | 0 | Fixed truncation length (0 = off; keep 0 for ITS) |
| `--min-overlap` | 12 | Minimum overlap for merging the read pairs |
| `--min-feature-frequency` | 0 | Remove ASVs with fewer total reads (0 = keep all) |
| `--min-sample-reads` | 0 | Remove samples with fewer total reads (0 = keep all) |
| `--force` | | Delete an earlier `results/qiime2/` and start again |

The defaults match the DADA2 route, so the two routes should give very similar tables. They will not be byte-identical: QIIME 2 and the R package may differ in version and in details of the quality filtering. The QIIME 2 `.qzv` files (`demux.qzv`, `table_summary.qzv`, `denoising_stats.qzv`) can be opened by dragging them onto <https://view.qiime2.org>.

Note: `read_tracking.tsv` from QIIME 2 has a single `denoised` column, while DADA2 reports `denoisedF` and `denoisedR`.
