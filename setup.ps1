# Metabarcoding Workbench - Windows setup
# Run from the project root:
#   Set-ExecutionPolicy -Scope Process Bypass
#   .\setup.ps1
#
# Installs/checks Python, a project-local virtual environment, Python packages,
# R + the required R packages, and NCBI BLAST+.
# Does not delete or overwrite project data.

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot

function Write-Step([string]$Message) {
    Write-Host "`n============================================================" -ForegroundColor Cyan
    Write-Host $Message -ForegroundColor Cyan
    Write-Host "============================================================" -ForegroundColor Cyan
}
function Write-Ok([string]$Message) { Write-Host "[OK] $Message" -ForegroundColor Green }
function Write-Warn([string]$Message) { Write-Host "[!]  $Message" -ForegroundColor Yellow }
function Refresh-Path {
    $machine = [Environment]::GetEnvironmentVariable("Path", "Machine")
    $user = [Environment]::GetEnvironmentVariable("Path", "User")
    $env:Path = "$machine;$user"
}
function Find-CommandPath([string]$Name) {
    $cmd = Get-Command $Name -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($cmd) { return $cmd.Source }
    return $null
}
function Add-UserPath([string]$Folder) {
    if (-not (Test-Path $Folder -PathType Container)) { return }
    $current = [Environment]::GetEnvironmentVariable("Path", "User")
    $entries = @()
    if ($current) { $entries = $current -split ";" }
    if ($entries -notcontains $Folder) {
        $newPath = (($entries + $Folder) | Where-Object { $_ } | Select-Object -Unique) -join ";"
        [Environment]::SetEnvironmentVariable("Path", $newPath, "User")
    }
    if (($env:Path -split ";") -notcontains $Folder) { $env:Path = "$Folder;$env:Path" }
}

Write-Host "Metabarcoding Workbench setup" -ForegroundColor White
Write-Host "Project folder: $ProjectRoot"
Write-Host "This may take several minutes and requires an internet connection."
Write-Host "Windows may ask you to approve software installation."

# ---------------------------------------------------------------------------
# 1. Python
# ---------------------------------------------------------------------------
Write-Step "1/5 - Checking Python"
$PythonLauncher = Find-CommandPath "py"
$PythonCommand = Find-CommandPath "python"

if (-not $PythonLauncher -and -not $PythonCommand) {
    $Winget = Find-CommandPath "winget"
    if (-not $Winget) {
        throw "Python and winget were not found. Install Python 3.12 from https://www.python.org/downloads/windows/ and run setup.ps1 again."
    }
    Write-Host "Installing Python 3.12 with Windows Package Manager..."
    & winget install --id Python.Python.3.12 --exact --accept-package-agreements --accept-source-agreements
    if ($LASTEXITCODE -ne 0) { throw "Python installation failed. Install Python 3.12 and rerun setup.ps1." }
    Refresh-Path
    $PythonLauncher = Find-CommandPath "py"
    $PythonCommand = Find-CommandPath "python"
}

if ($PythonLauncher) {
    & $PythonLauncher -3.12 --version 2>$null
    if ($LASTEXITCODE -eq 0) {
        $PythonExe = (& $PythonLauncher -3.12 -c "import sys; print(sys.executable)").Trim()
    } else {
        $PythonExe = $null
    }
} else { $PythonExe = $null }

if (-not $PythonExe -and $PythonCommand) {
    & $PythonCommand --version
    if ($LASTEXITCODE -eq 0) { $PythonExe = $PythonCommand }
}
if (-not $PythonExe) {
    Refresh-Path
    $PythonLauncher = Find-CommandPath "py"
    if ($PythonLauncher) { $PythonExe = (& $PythonLauncher -3.12 -c "import sys; print(sys.executable)").Trim() }
}
if (-not $PythonExe) { throw "Could not locate Python 3.12. Close PowerShell, reopen it, and run setup.ps1 again." }
Write-Ok "Python: $(& $PythonExe --version)"

# ---------------------------------------------------------------------------
# 2. Project-local Python environment
# ---------------------------------------------------------------------------
Write-Step "2/5 - Creating the project Python environment"
$VenvPython = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $VenvPython)) {
    & $PythonExe -m venv (Join-Path $ProjectRoot ".venv")
    if ($LASTEXITCODE -ne 0) { throw "Could not create the Python virtual environment." }
}
if (-not (Test-Path $VenvPython)) { throw "The Python virtual environment was not created." }

& $VenvPython -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw "Could not update pip." }

# These packages cover the imports used by the supplied Streamlit app and scripts.
$PythonPackages = @(
    "streamlit",
    "pandas",
    "numpy",
    "scipy",
    "matplotlib",
    "scikit-learn",
    "biopython",
    "PyYAML",
    "requests"
)
& $VenvPython -m pip install $PythonPackages
if ($LASTEXITCODE -ne 0) { throw "Python package installation failed. Check your internet connection and rerun setup.ps1." }
Write-Ok "Python packages installed in .venv"

# ---------------------------------------------------------------------------
# 3. R and Bioconductor/CRAN packages
# ---------------------------------------------------------------------------
Write-Step "3/5 - Checking R and installing R packages"
$Rscript = Find-CommandPath "Rscript"

if (-not $Rscript) {
    $Winget = Find-CommandPath "winget"
    if (-not $Winget) {
        throw "R was not found and winget is unavailable. Install R for Windows from https://cran.r-project.org/bin/windows/base/ and rerun setup.ps1."
    }
    Write-Host "Installing R for Windows..."
    & winget install --id RProject.R --exact --accept-package-agreements --accept-source-agreements
    if ($LASTEXITCODE -ne 0) { throw "R installation failed. Install R 4.x and rerun setup.ps1." }
    Refresh-Path
    $Rscript = Find-CommandPath "Rscript"
}

if (-not $Rscript) {
    $rCandidates = Get-ChildItem "$env:ProgramFiles\R" -Filter Rscript.exe -Recurse -ErrorAction SilentlyContinue |
        Sort-Object FullName -Descending
    if ($rCandidates) { $Rscript = $rCandidates[0].FullName }
}
if (-not $Rscript) {
    throw "Rscript is still not available. Close PowerShell, reopen it, and rerun setup.ps1."
}
Write-Host "Using R: $Rscript"

$RInstallScript = Join-Path $env:TEMP "metabarcoding_install_packages.R"
@'
options(repos = c(CRAN = "https://cloud.r-project.org"))
options(timeout = 600)

if (!requireNamespace("BiocManager", quietly = TRUE)) {
    install.packages("BiocManager")
}

cran_packages <- c("ggplot2", "vegan")
missing_cran <- cran_packages[!vapply(cran_packages, requireNamespace, logical(1), quietly = TRUE)]
if (length(missing_cran)) {
    install.packages(missing_cran)
}