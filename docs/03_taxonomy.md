# Step 3: Taxonomic assignment

Each ASV is compared by BLAST against the UNITE 2025 reference database and assigned a taxonomy by `dnabarcoder`, which uses similarity cut-offs specific to the reference (from the `.unique.cutoffs.best.json` file) rather than one fixed threshold.

## Output

`results/dnabarcoder/asvs.unite2025<REGION>_BLAST.classified` (for example `...ITS2_BLAST.classified`), a tab-separated table with one row per ASV:

| Column | Meaning |
|---|---|
| `ID` | ASV name (`ASV1`, ...) |
| `Prediction` | Assigned taxon |
| `Rank` | Rank of the assignment (for example genus) |
| `Full classification` | Kingdom to species, in `k__...;p__...;...;s__...` format |
| `Cut-off`, `Confidence` | The cut-off and confidence used for the assignment |
| `ReferenceID` | Best-matching reference sequence |
| `BLAST score`, `BLAST sim`, `BLAST coverage` | Details of the best BLAST hit |

ASVs without a sufficiently similar reference are reported with an empty `Prediction` and `Rank`, and `unidentified` at every rank in `Full classification`.


### *If running on terminal:*

```
python scripts/03_taxonomy.py --region its2 --ncpus 4
```

| Option | Meaning |
|---|---|
| `--region its1\|its2\|its` | Which UNITE reference set to use (default: its2) |
| `--ncpus N` | Threads for BLAST |


