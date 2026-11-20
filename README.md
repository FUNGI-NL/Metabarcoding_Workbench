# Metabarcoding Workbench — Installation Guide

[![Python](https://img.shields.io/badge/Python-3.11%2B-blue)](https://www.python.org/)
[![Docker](https://img.shields.io/badge/Docker-supported-blue?logo=docker)](https://www.docker.com/)
[![GitHub stars](https://img.shields.io/github/stars/USERNAME/REPOSITORY)](https://github.com/USERNAME/REPOSITORY)
[![License](https://img.shields.io/github/license/USERNAME/REPOSITORY)](LICENSE)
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

**5. Stop the application**

```bash
docker stop metabarcoding-workbench
```

**6. Start it again**

```bash
docker start metabarcoding-workbench
```

Your mounted input and output folders remain on your computer when the container is stopped or removed.

## Support

Report installation problems or pipeline errors to the project maintainer.

GitHub repository: https://github.com/FUNGI-NL/Metabarcoding_Workbench.git
