# Step 4: Visualization

Both routes read the step 2 and step 3 outputs and use the same `--region` as step 3. **You can run either, or both.**


## Option A: R plots

This scripts creates a `Total Abundance Plot`, a `Relative Abundance Plot` and a `Bray-Curtis PCoA`.   
***Note** that the maximum amount of sample for each plot is 25, as for the graph to be readable.*

---
### *If running on terminal:*

```
Rscript scripts/04a_visualization.R --region its2 --rank genus
Rscript scripts/04a_visualization.R --region its2 --rank family --remove-unidentified
```

| Option | Meaning |
|---|---|
| `--region` | `its1`, `its2` or `its` (must match step 3) |
| `--rank` | `phylum`, `class`, `order`, `family`, `genus` or `species` |
| `--remove-unidentified` | Leave unidentified taxa out of the plots |


## Option B: dnabarcoder visualization

Uses dnabarcoder's own visualization tools on the step 3 result.
First it builds `results/dnabarcoder_viz/asv_taxonomy_table.tsv`: one row per ASV with kingdom to species in separate columns and the total read count (dnabarcoder's tools need this layout, which the `.classified` file does not have). Then it runs two methods: 
* Krona
* Map

### *If running on terminal:*

```
python scripts/04b_dnabarcoder_visualization.py --region its2
python scripts/04b_dnabarcoder_visualization.py --region its2 --rank genus,family
python scripts/04b_dnabarcoder_visualization.py --methods krona
```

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
