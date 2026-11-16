
FROM python:3.10-slim

ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1
ENV DNABARCODER_DIR=/opt/dnabarcoder
ENV DNABARCODER_REFERENCE_DIR=/app/references/dnabarcoder

# Install system dependencies, R, BLAST+, CMake, Perl and unzip
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    cmake \
    pkg-config \
    curl \
    git \
    perl \
    unzip \
    r-base \
    r-base-dev \
    libcurl4-openssl-dev \
    libssl-dev \
    libxml2-dev \
    libfontconfig1-dev \
    libharfbuzz-dev \
    libfribidi-dev \
    libfreetype6-dev \
    libpng-dev \
    libtiff5-dev \
    libjpeg-dev \
    ncbi-blast+ \
    && rm -rf /var/lib/apt/lists/*

# Install KronaTools
RUN git clone --depth 1 \
    https://github.com/marbl/Krona.git /tmp/Krona && \
    cd /tmp/Krona/KronaTools && \
    ./install.pl && \
    rm -rf /tmp/Krona

# Install Python dependencies
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Install R dependencies
RUN Rscript -e 'install.packages("BiocManager", repos="https://cloud.r-project.org")' && \
    Rscript -e 'install.packages("RcppParallel", repos="https://cloud.r-project.org")' && \
    Rscript -e 'BiocManager::install("dada2", ask=FALSE, update=FALSE)' && \
    Rscript -e 'install.packages(c("ggplot2", "vegan"), repos="https://cloud.r-project.org")' && \
    Rscript -e 'stopifnot(requireNamespace("dada2", quietly=TRUE))'

# Copy your application
COPY . .

# Clone official dnabarcoder repository
RUN git clone --depth 1 \
    https://github.com/vuthuyduong/dnabarcoder.git \
    ${DNABARCODER_DIR}

# Download and extract UNITE+INSD 2025 references and cutoffs
RUN mkdir -p ${DNABARCODER_REFERENCE_DIR} && \
    curl -fL --retry 5 \
    https://zenodo.org/records/22210122/files/UNITE_2025.zip?download=1 \
    -o /tmp/UNITE_2025.zip && \
    unzip -q /tmp/UNITE_2025.zip \
    -d ${DNABARCODER_REFERENCE_DIR} && \
    rm /tmp/UNITE_2025.zip

# Verify downloaded reference files
RUN find ${DNABARCODER_REFERENCE_DIR} -type f

EXPOSE 8501

CMD ["streamlit", "run", "app.py", "--server.address=0.0.0.0", "--server.port=8501"]
