# Handover Notes - Metabarcoding Workbench 

> Read this first if you are taking over, maintaining, or intergrating this project, The README tells you how to *run* the workbench. This file tells you how it *works*, what state is is in, and what to be careful about.

* Last updated: 09-12-2026
* Written by: Theofylakti Politi (politi.theofili@gmail.com) | End of internship
* Institute: Westerdijk Fungal Biodiversity Insititute

## 1. What this is

A Docker-packaged Streamlit web app that runs a fungal ITS metabarcoding pipeline end to end:

```{text}
Input reads -> DADA2 denoising -> Taxonomic assignement (dnabarcoder + UNITE) -> Visulization
```

Users configure a run in the browser, then press one button per stage. Each stage is a standalone script in `scripts/` that the app launches as a subprocess. The app itself contains no analyses logic.

**Status:** The default demo run (mock community, BioProject: `PRJNA377530`, 3 samples) works end to end without problems, both natively on my setup and on other systems via Docker. A larger dataset also work (BioProject: `PRJNA356769`), but runtime is very long.

### 1.1 Design principles

**The most important idea in this project is not any single tool, but how the stages fit together**

1. **Every stage works on its own**. Each script in `scripts/` can be run from a shell without the web app. The app is only a convenient front end. Each script that it runs standalone with no hidden dependency on `app.py`.
2. **Files are the interface**. Stages never pass data in memory. A stage reads agreed-upon files and writes agreed upon files. Anything that produces the right files can take the place of a stage, anything that reads them can follow it.
3. **Same role, same inputs and outputs**. Alternative tools for the same job (e.g. different denoiser or classifier) must accept and produce the *same* files as the tool they sit beside. The script naming already encodes this: the number is the role, and the letter is the implementation.
4. **Fair to every tool.** No tool is pricileged by the pipeline, New options are added next to existing one, using the same contract, so users can choose or compare tools on equal terms and results stay comparable. When adding a tool, do not change the contract to suit it.
5. **FAIR by default**: Runs are recorded in a manifest (scripts/log.py), formats are plain and open (TSV, FASTA, FASTQ), and the whole thing is containerized. 

If a change would break any of these principles (for example, a stage that only works when launched from the UI, or a tool that writes a private format), treat that as a desing proble rather than a shortcut.

## 2. Quick orientation

|Where|What|
|---|---|
|`app.py`| Streamlit UI. Builds command lines, runs scripts via `subprocess.run`, displays results. No analysis code.|
|`scripts/`| The actual pipeline, at least one *working* numbered script per stage.|
|`scripts/log.py`|Reproducibillity manifest: `start_run()`/`finish_run()`|
|`scripts/fastq_utils.py`|Shared FASTQ helper functions|
|`scripts/00_check_setup.py`|Sanity check of the enviroment (R, tolls, references).|
|`R`|Just a config of `min_overlap`|
|`docs`| Per-stage user documentation, shown in the apps **Documentation** tab.|
|`images/`|Images used in GUI|
|`Dockerfile`, `.dockerignore`|Image build|
|`data/`, `results/`, `dnabarcoder_input/`, `my_fastq/`| Runtime folders, mounted as Docker volumes. Not code|

## 3. Architecture

**The key idea: stages communicate only through files on disk.** There is no shared in memory state between stages. The app launches a script, wait for it to finish, and shows its stout/stderr. This makes every stage runnable without the UI.

```{text}
app.py (Streamlit)
    | subprocess.run(...)
    |- Step 0 scripts/00_check_setup.py
    |- Step 1 scripts/01a_download.py   (NCBI)  ─┐
    |         scripts/01b_import_local.py (local)  ─┐
                                                   data/*_1.fastq.gz, *_2.fastq.gz

    |- Step 2 scripts/02a_dada2.R -->  results/asv_table.tsv
    |                                  results/read_tracking.tsv
    |                                  results/seqtab_nonchim.rds
    |                                  dnabarcoder_input/asvs.fasta  

    |- Step 3 scripts/03a_dnabarcoder_taxonomy.py --> results/dnabarcoder/asv.unite2025{region}_BLAST.bestmatch
                                                      results/dnabarcoder/asv.unite2025{region}_BLAST.classification
                                                      results/dnabarcoder/asv.unite2025{region}_BLAST.krona.html
                                                      results/dnabarcoder/asv.unite2025{region}_BLAST.krona.report

    |- Step 4 scripts/04a_visualize.R   --> results/plots/*.png
              scripts/04b_dnavarcoder   --> results/dnabarcoder_viz/*ong + *.krona.html  
```

### Stage references (as called by `app.py`)

Every stage can be run directly from a shell inside the container, from `\app`:

|Stage|Command|Inputs|Outputs|
|---|---|---|---|
0|`python scripts/00_check_setup.py`|-|pass/fail|
1a|`python scripts/01a_download.py <BIOPROJECT> --LIMIT N`|NCBI BioProject ID|`data/fastq/`|
1b|`python scripts/01b_import_local.py <DIR> --clean`|folder of FASTQ files|`data/fastq/`|
2|`Rscript  scripts/02a_dada2.R`|`data/fastq/*_1.fastq.gz, *_2.fastq.gz`|`results/`, `dnabarcoder_input`|
3| `python scripts/03a_dnabarcoder_taxonomy.py --region {its,its1,its2} --ncpus N`|`dnabarcoder_input/asvs.fasta`|`results/dnabarcoder`|
4a|`Rscript scripts/04a_visualize.R --region R --rank RANK`| ASV table + taxonomy|`results/plots/`|
4b|`python scripts/04b_dnabarcoder_visualize.py --region R --rank RANK`|taxonomy|`results/dnabarcoder_viz/`|

`RANK` is one of `phylum, class, order, family, genus, species` (app default: genus).

**Expected output filenames the UI looks for** (if you rename outputs in a script, the Results tab silently shows "not found"):

* `results/plots/{rank}_total_abundance_{region}.png`
* `results/plots/{rank}_relative_abundance_{region}.png`
* `results/plots/bray_curtis_pcoa_{rank}_{region}.png`
* `results/dnabarcoder_viz/*.visualiztaion.png`
* `results/dnabarcoder_viz/asv_taxonomy_table.krona.html`



## 4. Things to know before changing anything

1. *DADA2 parameters are hardocded, and possibly in tow places. `app.py` defines a `configuration` dict (`maxN=0`, `maxEE=[2,2]`, `truncQ=2`, `rm_phix=True`, `min_overlap=20`, `threads=1`, `multithreads=False`) but runs `02a_dada2.R` with no arguments. That dict is only written to the reproducibility manifest can disagree with what was actually run. Best fix: have the R script read its parameters from a single source (CLI args or a JSON file) that both the app and the manifest use.
2. **Single-threaded DADA2** `threads=1`, `multithread=False`. Fine for the demo, likely slow for real datasets.
3. **`--region` is not passed to DADA2** (Step 2), it only affects taxonomy and visualization (Step 3-4).
4. **Paired-end only, fixed naming.** Step 2 only looks for `data/fastq/*_1.fastq.gz` and `*_2.fastq.gz`. Single-end data or `_R1/_R2` names will hit "No FASTQ files were found.".
5. **No live logs**. Scripts run with `capture_output=True`, the user sees output only after the stage ends. A long stage looks frozen, and a browser disconnect may interupt the wait. Consider streaming output or running stages as background jobs.
6. **The "last manifest" is held in `st.session_state`.** After a page refresh, the "Download Run Manifest" buttion dissapears even though the manifest file still exists on disk. Look in `results/`.
7. **The results tab depends on the current UI selections** (rank, region, visualizer). Changing the rank after running Step 4 makes plots from the previous rank "dissapear" until you regenerate or switch back.
8. **Stage order is not enforced**. The UI only says "complete precceding stages first". Although every step will overwrite earlier outputs.
9. **Study/research fields** are only recorded in the manifest, they do not influence the analysis.
10. **Documentation tab:** When you switch between tabs the processes stop.

## 5. Decisions

|Decision|Why|
|---|---|
|DADA2 (ASVs) rather than OTU clustering|This is optimal for fungal metabarcoding|
|dnabarcoder for taxonomy rather than e.g. BLAST-only| dnabarcoder is a powerfool tool that predicts a local similarity cut-offs for fungal identification, and does not use the single sequence similarity value which causes low resolution in metabarcoding studies|
|UNITE|Its the library provided from dnabarcoder|
|Default filtering values|This **should be changed** and become user configuration|
|Per-stage buttons instead "run all"| Easy bug fixing when knowing which script is not working. Also each stage can be done individually if the user wants to proceed with other steps on their own.|


## 6. Current status

#### Works
* Full demo pipeline (BioProject PRJNA377530, 3 samples, ITS1) from NCBI download to visualizations: no problems.
* Reproducibility manifest written after DADA2.
* ITS2
* Larger datasets (runtime is very long)
* Local FASTQ imports
* Docker installation

#### Known bugs
* LargeVis from dnabarcoder is not working on the docker version.
* 

## 7. Roadmap/ suggested next steps

1. Make DADA2 parameters configurable from the UI.
2. **Intergrate RO-CRATE to "FAIRify" data**. - I have some scripts but they are not completeded - ask nicely and I wiil send them:)
3. **Create tests to break the code**. - I have some scripts -
5. Add more tools to each step and the choice in the UI.


## 8. Intergrating it into FUNGI-NL

#### General guidance:
* The scripts are the only important files
* `app.py` is the only front end and can be replaced
* Hardcoded paths ==> working directory is `/app` and the scripts use relatice paths (`scripts/...`,`results/...`)

### 8.1 Adding a new tool to a stage

Because stages connect only throguh the `stdin`/`stdout` files, so adding a tool will not change the other stages

1. **Name**: same number as the role and next free letter
2. **`--help`**: create a CLI with help to take paths and options as arguments
3. **Demo**: Run it on the the demo dataset and check if the next stage works on its output
4. **`app.py`**: add it to app and create an option to use it
5. **Documentation**: add instructions to the relevant `doc/` file
6. **Validate**: compare the results with the already know expected results of the demo
7. **Docker**: update the docker if it needs new dependencies, and rebuilt 


## 9. Things I need to do

- [ ] Docker images is on personal account and need to be moved into an institute account.
- [ ] Citations page is incomplete. It lists DADA2 and dnabarcoder only. Need to add the other tools actually used (BLAST, Krona, R packages used for plotting/ordination, SRA tools if used, UNITE with release version/DOI). 
- [ ] Add a LICENSE (and confirm with the institute who owns the code; the app footer © 2026 Westerdijk Fungal Biodiversity Institute). Check licenses of bundled tools and the UNITE reference data too.
- [ ] Add CITATION.cff


