# Step 2: DADA2 Filtering, denoising and the ASV table

This step removes low-quality reads, corrects sequencing errors, merges the forward and reverse reads, removes chimeras and produces the table of **ASVs** (amplicon sequence variants, exact sequences) and how many reads of each occur in each sample. Both routes use the DADA2 algorithm and write identical file formats.


### Settings used (in the script):
`maxN = 0`, `maxEE = c(2, 2)`, `truncQ = 2`, PhiX removal, no fixed truncation length (ITS lengths vary), chimera removal, and `MIN_OVERLAP` (from `R/config.R`) as the minimum overlap to merge pairs. On Windows the script runs single-threaded, so it is slow (tens of minutes for a few samples) and prints its output only when it finishes.


## Outputs

| File | Contents |
|---|---|
| `results/asv_table.tsv` | One row per sample, one column per ASV sequence, read counts |
| `dnabarcoder_input/asvs.fasta` | The ASV sequences named `ASV1`, `ASV2`, ... (input of step 3) |
| `results/read_tracking.tsv` | Reads remaining after each stage, per sample |
| `results/fastq_integrity_report.tsv` | Which input files were valid; invalid pairs are skipped |
| `results/seqtab_nochim.rds` | R version of the table |

### *If running on terminal:*

```
Rscript scripts/02_dada2.R
```



### Future improvments:
* Adding **QIIME2** as an optional tool to create the ASV table






