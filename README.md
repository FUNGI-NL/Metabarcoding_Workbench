# Metabarcoding Workbench — Installation Guide


[![Python](https://img.shields.io/badge/Python-3.11%2B-blue)](https://www.python.org/)
[![Docker](https://img.shields.io/badge/Docker-supported-blue?logo=docker)](https://www.docker.com/)   

The Metabarcoding Workbench is a Docker-based application for fungal ITS metabarcoding analysis.

## Requirements
- Docker Desktop installed and running.
- Windows, macOS or Linux.
- An internet connection for downloading the Docker image and NCBI data.

## Installation

**1. Download the application**

Open a terminal and run:

```bash
docker pull theofili/metabarcoding-workbench:1.0
```

**2. Create folders for your data and results**

```bash
mkdir data
mkdir results
mkdir dnabarcoder_input
mkdir my_fastq
```

**3. Start the application**

```bash
docker run -d \
  --name metabarcoding-workbench \
  -p 8501:8501 \
  -v "${PWD}/data:/app/data" \
  -v "${PWD}/results:/app/results" \
  -v "${PWD}/dnabarcoder_input:/app/dnabarcoder_input" \
  -v "${PWD}/my_fastq:/app/my_fastq" \
  theofili/metabarcoding-workbench:1.0
```

**4. Open the workbench**

Open your browser:

http://localhost:8501


## **Demo Dataset**

Upon opening the web interface, you will notice that the pipeline configuration fields are pre-populated with default options. These serve as a lightweight, out-of-the-box demonstration dataset that runs quickly and successfully.

The dataset is derived from BioProject `PRJNA377530`:

> Bakker, Matthew G. "A fungal mock community control for amplicon sequencing experiments." Molecular Ecology Resources 18.3 (2018): 541–556.

#### Dataset Details:
* Composition: A mock community of 19 fungal species with a known biological distribution.
* Sequencing Data: ITS1 amplicon sequence data.
* File Size: While the complete FASTQ files total ~346 MB, this demo uses a lightweight subset of just 3 paired-end samples (out of 61) totaling 14.5 MB.

## Support

Report installation problems or pipeline errors to the project maintainer.

GitHub repository: https://github.com/FUNGI-NL/Metabarcoding_Workbench.git