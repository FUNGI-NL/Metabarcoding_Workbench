import importlib.util
import shutil
import subprocess
import sys
import os


print("=" * 50)
print("Fungal ITS Workbench - Setup Check")
print("=" * 50)

# 1. Python version
print(f"\nPython version: {sys.version.split()[0]}")

# 2. Required Python packages
packages = {
    "streamlit": "streamlit",
    "Bio": "biopython",
    "sklearn": "scikit-learn",
    "matplotlib": "matplotlib",
    "pandas": "pandas",
    "requests": "requests",
}

missing = []

print("\nPython packages:")

for module, package in packages.items():
    ok = importlib.util.find_spec(module) is not None

    print(f"  {package}: {'OK' if ok else 'MISSING'}")

    if not ok:
        missing.append(package)

# 3. Find R installation automatically
def find_rscript():
    # First, check whether Rscript is already available on PATH
    rscript = shutil.which("Rscript")

    if rscript:
        return rscript

    # Windows: search common R installation directories
    if sys.platform == "win32":
        import glob

        possible_paths = [
            r"C:\Program Files\R\*\bin\Rscript.exe",
            r"C:\Program Files\R\*\bin\x64\Rscript.exe",
            r"C:\Program Files (x86)\R\*\bin\Rscript.exe",
            os.path.expandvars(
                r"%LOCALAPPDATA%\Programs\R\*\bin\Rscript.exe"
            ),
        ]

        for pattern in possible_paths:
            matches = glob.glob(pattern)
            if matches:
                return sorted(matches, reverse=True)[0]

    # Linux / Docker: check standard installation locations
    else:
        possible_paths = [
            "/usr/bin/Rscript",
            "/usr/local/bin/Rscript",
            "/opt/conda/bin/Rscript",
        ]

        for path in possible_paths:
            if os.path.isfile(path):
                return path

    return None


rscript = find_rscript()

print("\nR installation:")

if rscript:
    print(f"  Rscript: OK ({rscript})")

    result = subprocess.run(
        [
            rscript,
            "-e",
            'if (requireNamespace("dada2", quietly=TRUE)) '
            'cat(as.character(packageVersion("dada2"))) '
            'else quit(status=1)'
        ],
        capture_output=True,
        text=True
    )

    if result.returncode == 0:
        print(f"  DADA2: OK (version {result.stdout.strip()})")
    else:
        print("  DADA2: MISSING")
        print("  Install it using BiocManager in R.")

else:
    print("  Rscript: NOT FOUND")
    print("  Could not locate an R installation.")


# 5. Final status
print("\n" + "=" * 50)

if missing or not rscript:
    print("SETUP INCOMPLETE")

    if missing:
        print("Missing Python packages:", ", ".join(missing))

    if not rscript:
        print("R installation is required.")

    sys.exit(1)

if result.returncode != 0:
    print("PYTHON READY, BUT DADA2 IS NOT INSTALLED")
    sys.exit(1)

print("SETUP CHECK PASSED")
print("Python, R and DADA2 are ready.")
print("=" * 50)