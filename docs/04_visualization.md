# Step 4: Visualization

Both routes read the step 2 and step 3 outputs and use the same `--region` as step 3. You can run either, or both.

## Route A: R plots (04a_visualization.R)

```
Rscript scripts/04a_visualization.R --region its2 --rank genus
Rscript scripts/04a_visualization.R --region its2 --rank family --remove-unidentified
```

| Option | Meaning |
|---|---|
| `--region` | `its1`, `its2` or `its` (must match step 3) |
| `--rank` | `phylum`, `class`, `order`, `family`, `genus` or `species` |
| `--remove-unidentified` | Leave unidentified taxa out of the plots |

Reads `results/seqtab_nochim.rds` (DADA2 route) or, if that is missing, `results/asv_table.tsv` (QIIME 2 route).

Outputs in `results/plots/`: `<rank>_total_abundance_<region>.png`, `<rank>_relative_abundance_<region>.png`, `bray_curtis_pcoa_<rank>_<region>.png`; and the tables `results/taxonomy_table_<rank>_<region>.tsv`.

`04_visualization.R` is the older genus/ITS2-only version and is kept for reference; use `04a`.

## Route B: dnabarcoder visualization (04b_dnabarcoder_visualization.py)

Uses dnabarcoder's own visualization tools on the step 3 result.

```
python scripts/04b_dnabarcoder_visualization.py --region its2
python scripts/04b_dnabarcoder_visualization.py --region its2 --rank genus,family
python scripts/04b_dnabarcoder_visualization.py --methods krona
```

First it builds `results/dnabarcoder_viz/asv_taxonomy_table.tsv`: one row per ASV with kingdom to species in separate columns and the total read count (dnabarcoder's tools need this layout, which the `.classified` file does not have). Then it runs two methods:

| Method | dnabarcoder tool | Output | Needs |
|---|---|---|---|
| `krona` | `classification/visualizeClassification.py` | `asv_taxonomy_table.krona.html`, an interactive pie chart weighted by read counts, and the text report `.krona.report` | KronaTools (`ktImportText`) |
| `map` | `visualization/visualize.py` | `asvs_<region>.<rank>.visualization.png`, a 2D map of the ASVs placed by BLAST similarity and coloured by taxon | BLAST+ and `LargeVis` |

If a tool is missing, that method is skipped with a message and the other still runs. Without KronaTools, the text report is still written.

| Option | Default | Meaning |
|---|---|---|
| `--region` | its2 | Must match step 3 |
| `--rank` | genus | Rank(s) used to colour the map, comma separated |
| `--methods` | krona,map | `krona`, `map`, or both |
| `--ncpus` | 4 | Threads |
| `--min-alignment-length` | 50 | Minimum BLAST alignment length for the map (50 suits ITS1/ITS2) |
| `--dim` | 2 | Map in 2 or 3 dimensions |
| `--n-labels`, `--dot-size` | 8, 3 | Legend size and dot size |
| `--force` | | Recompute the similarity matrix and coordinates instead of reusing cached files |

Notes
- Krona shows the **sum of reads** per taxon over all samples. ASVs with no taxonomy appear as `unclassified`.
- The map uses ASV sequences only (not abundance). The similarity matrix is cached in `results/dnabarcoder_viz/`; delete it or use `--force` after changing the ASVs.
- dnabarcoder's Krona script always tries to call `ImportText.pl` (an old Krona command name) and to open Firefox. `04b` neutralises both on Linux, macOS and WSL and runs Krona itself with the current `ktImportText`; on Windows you may see harmless "not found" messages.
