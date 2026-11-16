# Installation

There are two ways to set up the workbench. Choose by the options you want.

| | Setup A: Windows (PowerShell) | Setup B: Linux, macOS or Windows with WSL2 |
|---|---|---|
| Input: download / own files | yes | yes |
| Denoising: DADA2 | yes | yes |
| Denoising: QIIME 2 | **no** (QIIME 2 does not run natively on Windows) | yes |
| Visualization: R plots | yes | yes |
| Visualization: dnabarcoder Krona | only with extra Perl setup | yes |
| Visualization: dnabarcoder sequence map | **no** (needs LargeVis) | yes |

If you only need DADA2 and the R plots, Setup A is enough. For everything, use Setup B.

## Setup A: Windows

1. **Python 3** and a virtual environment:
   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
2. **R 4.x** with the packages `dada2`, `ShortRead`, `ggplot2` and `vegan`.
   `dada2` and `ShortRead` are installed through Bioconductor (`BiocManager::install(c("dada2", "ShortRead"))`); `ggplot2` and `vegan` with `install.packages()`.
3. **NCBI BLAST+** (`blastn`, `makeblastdb`).
4. **dnabarcoder**: clone into the project folder:
   ```powershell
   git clone https://github.com/vuthuyduong/dnabarcoder.git
   ```
5. **UNITE reference files** for your region in `references/`, for example for ITS2:
   `unite2025ITS2.fasta`, `unite2025ITS2.classification`, `unite2025ITS2.unique.cutoffs.best.json`.
6. If `Rscript` or `blastn` are not found, add them to `PATH` for the session:
   ```powershell
   $env:Path += ";C:\Program Files\R\R-4.4.1\bin"
   $env:Path += ";C:\path\to\ncbi-blast-2.17.0+\bin"
   ```
   In the notebook, use `R_BIN_DIR` and `BLAST_BIN_DIR` in the Settings cell instead.
7. Check everything: `python scripts/00_check_setup.py`.

## Setup B: Linux, macOS or WSL2

On Windows, install WSL2 (`wsl --install` in an administrator PowerShell, then restart) and open the Ubuntu terminal. Your Windows drives are visible in WSL, for example `D:\metabarcoding-workbench` is `/mnt/d/metabarcoding-workbench`, so the **same project folder** can be used from both Windows and WSL.

1. Install [Miniconda or Miniforge](https://docs.conda.io/) inside WSL.
2. **QIIME 2**: follow the current instructions at <https://docs.qiime2.org> (the "amplicon distribution" install). The command contains a version number that changes with each release, so copy it from the website. Activate the environment afterwards:
   ```bash
   conda activate <your-qiime2-environment>
   qiime --version
   biom --version
   ```
   `02b_qiime2.py` uses only the Python standard library plus the `qiime` and `biom` commands, so it runs inside this environment without further packages.
3. **Krona** (for the Krona chart): `conda install -c bioconda krona` in the same or another environment; it provides the `ktImportText` command.
4. **BLAST+**: `conda install -c bioconda blast`.
5. **BLAST+, Python packages and LargeVis** (for the dnabarcoder sequence map). In Ubuntu/WSL, install the Linux tools and Python dependencies with:
   ```bash
   sudo apt update
   sudo apt install -y build-essential git libgsl-dev ncbi-blast+ \
       python3-numpy python3-matplotlib python3-biopython
   ```
   Compile LargeVis (the repository is cloned only once):
   ```bash
   cd ~
   git clone https://github.com/lferry007/LargeVis.git
   cd ~/LargeVis/Linux
   g++ LargeVis.cpp main.cpp -o LargeVis -lm -pthread -lgsl -lgslcblas -O3
   ```
   If `~/LargeVis` already exists, skip `git clone` and run the `cd`/compile commands. The executable should be `~/LargeVis/Linux/LargeVis`.
6. **Check the WSL tools and Python imports**. Run in the Ubuntu terminal:
   ```bash
   export PATH="$HOME/LargeVis/Linux:/usr/bin:/bin:$PATH"
   command -v blastn
   command -v makeblastdb
   command -v LargeVis
   python3 -c "import numpy, matplotlib; from Bio import SeqIO; print('PYTHON_DEPENDENCIES_OK')"
   ```
   The first three commands should print executable paths, and the Python command should print `PYTHON_DEPENDENCIES_OK`. From PowerShell, use `wsl -d Ubuntu -- bash -c "..."` for checks; prefer `bash -c` here so the PATH you set is not reset by a login shell.
7. Install R, the project Python requirements, dnabarcoder and UNITE files as in Setup A (steps 1, 2, 4, 5), using Linux commands if you plan to run those steps inside WSL.

**Windows + WSL map fallback.** The updated `scripts/04b_dnabarcoder_visualization.py` first checks whether `blastn`, `makeblastdb` and `LargeVis` are on the current PATH. If they are missing on Windows, it tries the `Ubuntu` WSL distribution, adds `~/LargeVis/Linux` to Linux `PATH`, checks the Python dependencies, and runs only the map computation in WSL. Keep the project on a Windows drive mounted in WSL (for example `D:\metabarcoding-workbench` ↔ `/mnt/d/metabarcoding-workbench`). The fallback assumes the executable is at `~/LargeVis/Linux/LargeVis`; use `--wsl-distro <name>` if your distribution is not named `Ubuntu`.

   Run from PowerShell in the project directory:
   ```powershell
   python scripts/04b_dnabarcoder_visualization.py --region its2 --rank genus --methods map
   ```
   To make both Krona and the map, omit `--methods map` or use `--methods krona,map`.

   The messages that `ImportText.pl` or `firefox` are not recognized can occur when dnabarcoder's legacy Krona helper is launched on Windows. If the `.krona.report` and `.krona.html` files were created successfully, those warnings do not by themselves mean the map failed; the sequence map is a separate step.

**Mixing both setups.** Because the scripts exchange files, you can run the QIIME 2 step in WSL and everything else on Windows:

```bash
# in WSL, qiime2 environment, project on the D: drive
cd /mnt/d/metabarcoding-workbench
python scripts/02b_qiime2.py --threads 4
```

Then continue in PowerShell with `python scripts/03_taxonomy.py ...` and `Rscript scripts/04a_visualization.R ...`.

## Checking your setup

```
python scripts/00_check_setup.py
Rscript --version
blastn -version
qiime --version         # only for the QIIME 2 route
```
