# Step 3: Taxonomic assignment

Each ASV is compared by BLAST against the UNITE 2025 reference database and assigned a taxonomy by `dnabarcoder`, which uses similarity cut-offs specific to the reference (from the `.unique.cutoffs.best.json` file) rather than one fixed threshold.

```
python scripts/03_taxonomy.py --region its2 --ncpus 4
```

| Option | Meaning |
|---|---|
| `--region its1\|its2\|its` | Which UNITE reference set to use (default: its2) |
| `--ncpus N` | Threads for BLAST |

## Requirements

- `dnabarcoder/` (cloned from <https://github.com/vuthuyduong/dnabarcoder>) in the project folder.
- BLAST+ on the `PATH`.
- The three reference files of the chosen region in `references/`, for example for ITS2:
  `unite2025ITS2.fasta`, `unite2025ITS2.classification`, `unite2025ITS2.unique.cutoffs.best.json`.
- `dnabarcoder_input/asvs.fasta` from step 2.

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

ASVs without a sufficiently similar reference are reported with an empty `Prediction` and `Rank`, and `unidentified` at every rank in `Full classification`. Steps 4a and 4b read this file.
