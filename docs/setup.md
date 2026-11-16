# Installation (Windows)

This guide is for the Windows version of Metabarcoding Workbench. The recommended setup is handled from **PowerShell**. You do not need to install the Python packages or the R packages manually.

## 1. Before you start

You need:

- Windows 10 or Windows 11.
- An internet connection.
- PowerShell.
- The complete Metabarcoding Workbench project folder, including `app.py`, `scripts/`, `docs/`, and the project reference/data folders supplied with the project.

The setup script uses Windows Package Manager (`winget`) to install Python and R when they are not already installed. If `winget` is unavailable, install those two programs manually using the links in the troubleshooting section, then run the setup script again.

> **Important:** `setup.ps1` installs software dependencies. It does not create or replace the scientific reference databases or other project data files. Those must be present in the project folder.

## 2. Run the automatic setup

1. Extract the project ZIP file to a normal folder, for example `C:\Metabarcoding-Workbench`.
2. Make sure `setup.ps1` is in the same folder as `app.py`.
3. Open that folder in File Explorer.
4. Click the address bar, type `powershell`, and press Enter. PowerShell opens in the project folder.
5. Run these commands:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\setup.ps1
```

The execution-policy change applies only to this PowerShell window. It does not permanently change your Windows execution policy.

### What the setup script does

The script performs these tasks:

1. Finds Python 3.12 or installs it using `winget`.
2. Creates a project-local Python environment in `.venv`.
3. Installs the Python packages used by the app and supplied scripts:
   - Streamlit
   - pandas
   - NumPy
   - SciPy
   - Matplotlib
   - scikit-learn
   - Biopython
   - PyYAML
   - requests
4. Finds R or installs R for Windows using `winget`.
5. Installs the required R packages:
   - `dada2` and `ShortRead` through Bioconductor
   - `ggplot2` and `vegan` through CRAN
6. Downloads and installs NCBI BLAST+ if `blastn` and `makeblastdb` are not already available.
7. Downloads the dnabarcoder source code if it is not already present.
8. Checks the installed software and reports expected project reference files that are missing.

The first setup can take some time, especially while R packages and BLAST+ are downloaded. Keep the PowerShell window open until the script finishes.

## 3. Start the web application

After setup completes, run this command from the project folder:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Streamlit will print a local address, usually:

```text
http://localhost:8501
```

Open that address in your web browser. Keep the PowerShell window open while using the application. To stop the app, return to PowerShell and press `Ctrl+C`.

You do not need to activate `.venv` manually. The command above directly uses the Python environment created for this project.

## 4. Check the installation in the application

In the Workbench page:

1. Open **Step-by-Step Execution**.
2. Click **Check Setup**.
3. Read the output. It should report that Python, R, and DADA2 are available.

The in-app check currently verifies the Python packages used by the check script, `Rscript`, and the DADA2 R package. The PowerShell setup performs additional checks for `ShortRead`, `ggplot2`, `vegan`, `blastn`, and `makeblastdb`.

If a check fails, keep the full error message. See the troubleshooting section below.

## 5. Configure the application

In the Workbench page, set the options for your analysis.

### Input data

- Choose **download** to retrieve reads using a BioProject accession.
- Choose **local** to use FASTQ files already placed in the configured local FASTQ folder.
- Set the sample limit if using download mode.

### Denoising

- Choose **dada2** to run the R-based DADA2 workflow. This requires the R packages installed by `setup.ps1`.
- Choose **qiime2** only if QIIME 2 has been installed separately and is available in the environment. **The current `setup.ps1` does not install QIIME 2.**

### Taxonomy and visualisation

- Choose the ITS region that matches your data and reference database.
- Select the taxonomic rank and visualisation options.
- The taxonomy workflow requires the dnabarcoder source code and the appropriate UNITE/reference files.

### Advanced: Binary Paths

The application contains fields for the R and BLAST binary folders. The setup script makes BLAST+ available through the Windows user PATH. If the application cannot find `Rscript`, check that R's `bin` folder is available in PATH or enter the correct R binary folder in **Advanced: Binary Paths**.

## 6. Project files and reference data

The setup script checks for the following project assets:

```text
R\config.R
references\unite2025ITS1.fasta
references\unite2025ITS1.classification
references\unite2025ITS1.unique.cutoffs.best.json
references\unite2025ITS2.fasta
references\unite2025ITS2.classification
references\unite2025ITS2.unique.cutoffs.best.json
references\unite2025ITS.fasta
references\unite2025ITS.classification
references\unite2025ITS.unique.cutoffs.best.json
```

These are workflow inputs, not packages that can be installed with `pip` or `winget`. Obtain the correct files for your project and place them in the indicated folders. Do not rename a reference file to make the check pass unless it is genuinely the matching database for that region.

The supplied scripts archive includes the DADA2, taxonomy, and visualisation scripts. It does **not** include `scripts/02b_qiime2.py`; therefore the QIIME 2 option cannot run from that archive unless that script is supplied separately.

## 7. Troubleshooting

### `winget` is not recognised

Install Python 3.12 and R for Windows manually, then close and reopen PowerShell and run `.\setup.ps1` again.

- Python: https://www.python.org/downloads/windows/
- R for Windows: https://cran.r-project.org/bin/windows/base/

### Python or pip installation fails

Check your internet connection, close other Python installers, and run the setup command again. The script installs packages inside `.venv`; it does not require a global Python package installation.

### `Rscript` is not found

Close PowerShell and open a new PowerShell window in the project folder. If it is still not found, locate the R installation and ensure its `bin` folder is on PATH. Typical locations look like:

```text
C:\Program Files\R\R-4.x.x\bin
```

You can check from PowerShell with:

```powershell
Get-Command Rscript
```

### An R package is missing

Run the setup script again:

```powershell
.\setup.ps1
```

It checks for the required packages and installs any that are missing. Installation of Bioconductor packages can take several minutes.

### `blastn` or `makeblastdb` is not found

Open a new PowerShell window and check:

```powershell
Get-Command blastn
Get-Command makeblastdb
```

If either command is missing, rerun `.\setup.ps1`. If BLAST+ is installed in a non-standard location, provide the `bin` folder when the setup script asks for it.

### Taxonomy assignment fails

Check that:

- `dnabarcoder\classification\classify.py` exists.
- The matching ITS reference files exist in `references\`.
- `blastn` and `makeblastdb` can be found from PowerShell.

### The app starts but a pipeline step fails

The setup script prepares the main software environment; it cannot guarantee that a run will succeed if input FASTQ files, reference databases, configuration files, or optional tools are missing. Copy the complete error output from the PowerShell or Streamlit page when asking for help.

## 8. Updating or rerunning setup

It is safe to run the setup script again if a dependency is missing:

```powershell
.\setup.ps1
```

It reuses the `.venv` environment and checks for existing software. It does not intentionally remove your FASTQ data or analysis results.

## 9. Quick start

For a normal first-time installation:

```powershell
# Run once from the project folder
Set-ExecutionPolicy -Scope Process Bypass
.\setup.ps1

# Start the web application
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Then open `http://localhost:8501` in your browser and use **Check Setup** before starting an analysis.
