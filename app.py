import streamlit as st
import subprocess
import sys
import os
from pathlib import Path
import yaml
from datetime import datetime
import pandas as pd
import shutil
import re

from scripts.log import start_run, finish_run

ROOT = Path(__file__).resolve().parent

# ============================ PAGE CONFIGURATION ============================

st.set_page_config(
    page_title="Metabarcoding Workbench", 
    page_icon= "images\westerdijklogowittext.png",
    layout="wide"
)

# ============================ Log data ============================
st.header("Study and researcher information")
meta_col1, meta_col2 = st.columns(2)
with meta_col1:
    researcher_name = st.text_input("Researcher name", key="researcher_name")
    institution = st.text_input("Institution", key="institution")
    department = st.text_input("Department", key="department")
with meta_col2:
    study_name = st.text_input("Study name", key="study_name")
    study_description = st.text_area(
        "Study description (optional)",
        key="study_description",
        help="You can leave this field blank.",
    )

# ============================ THEME-ADAPTIVE CSS ============================
st.markdown("""
    <style>
    h1, h2, h3, h4, h5, h6 {
        font-family: 'Times New Roman', Times, serif !important;
        letter-spacing: -0.5px;
    }
    body, p, label, .stMarkdown {
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    }
    div.stButton > button:first-child {
        font-family: 'Times New Roman', Times, serif;
        font-size: 15px;
        border-radius: 4px;
        padding: 0.4rem 0.8rem;
        font-weight: 500;
        border: 1px solid rgba(128, 128, 128, 0.3);
        transition: all 0.2s ease;
    }
    </style>
""", unsafe_allow_html=True)

# ============================ SIDEBAR NAVIGATION ============================



st.sidebar.header("Navigation")
nav_page = st.sidebar.radio("Go to:", ["Workbench", "Documentation", "Citations"], label_visibility="collapsed")

# ============================ FOOTER ============================
st.sidebar.markdown("---")
st.sidebar.markdown(
    """
    <div style="text-align: center; color: gray; font-size: 14px; font-family: -apple-system, BlinkMacSystemFont, sans-serif;">
        <p>&copy; 2026 Westerdijk Fungal Biodiversity Institute. All rights reserved.</p>
        <p><a href="https://github.com/Theofili/metabarcoding-workbench/" target="_blank" style="color: inherit; text-decoration: none;">GitHub Repository</a></p>
    </div>
    """,
    unsafe_allow_html=True
)

# ============================ DOCUMENTATION PAGE ============================
if nav_page == "Documentation":
    st.title("Pipeline Documentation")
    st.markdown("Detailed user guides and reference manuals from your `docs/` folder.")
    st.markdown("---")
    
    doc_choice = st.selectbox(
        "Select guide section:",
        ["Installation", "1. Input Data", "2. Denoising", "3. Taxonomy", "4. Visualization"]
    )
    
    doc_files_map = {
        "Installation": "docs/installation.md",
        "1. Input Data": "docs/01_input_data.md",
        "2. Denoising": "docs/02_denoising.md",
        "3. Taxonomy": "docs/03_taxonomy.md",
        "4. Visualization": "docs/04_visualization.md"
    }
    
    f_path = ROOT / doc_files_map[doc_choice]
    if f_path.exists():
        with open(f_path, "r", encoding="utf-8") as f:
            st.markdown(f.read())
    else:
        st.info(f"ℹ Documentation file `{doc_files_map[doc_choice]}` is currently missing or not present. You can still run the pipeline normally from the **Pipeline Workbench** page.")

# ============================ PIPELINE WORKBENCH PAGE ============================
if nav_page == "Workbench":
    st.title("Metabarcoding Workbench")
    st.markdown("*A FAIR fungal ITS metabarcoding pipeline web interface*")
    st.markdown("`Input reads` $\\rightarrow$ `ASV table` $\\rightarrow$ `Taxonomy (dnabarcoder + UNITE)` $\\rightarrow$ `Plots`")
    st.markdown("---")

    # ============================ SETTINGS BOX AT THE BEGINNING ============================
    st.header("Pipeline Configuration")
    with st.container(border=True):
        col_set1, col_set2 = st.columns(2)
        
        with col_set1:
            st.markdown("**1. Input Data & Denoising**")
            input_mode = st.radio("Input Mode", ["download", "local"], horizontal=True)
            bioproject = st.text_input("Bioproject ID", value="PRJNA934949")
            limit = st.number_input("Sample Limit", min_value=1, value=10)
            local_fastq_dir = st.text_input("Local FASTQ Directory", value="my_fastq")
            
            denoiser = st.selectbox("Denoiser", ["dada2", "qiime2"])
            threads = st.number_input("Threads (qiime2)", min_value=1, value=1)
            
        with col_set2:
            st.markdown("**2. Taxonomy & Visualization**")
            region = st.selectbox("ITS Region", ["its1", "its2", "its"], index=1)
            ncpus = st.number_input("BLAST NCPUS", min_value=1, value=4)
            visualizer = st.selectbox("Visualizer", ["both", "r", "dnabarcoder"])
            rank = st.selectbox("Taxonomic Rank", ["phylum", "class", "order", "family", "genus", "species"], index=4)
            
            primer_f = st.text_input("Primer F (optional)", value="")
            primer_r = st.text_input("Primer R (optional)", value="")

        with st.expander("Advanced: Binary Paths"):
            # Dynamically detect system binaries for cross-platform and container compatibility
            default_r_bin = os.path.dirname(shutil.which("Rscript") or "")
            default_blast_bin = os.path.dirname(shutil.which("blastn") or "")
            
            r_bin_dir = st.text_input("R Bin Dir (optional)", value=default_r_bin)
            blast_bin_dir = st.text_input("BLAST Bin Dir (optional)", value=default_blast_bin)

    # Configure environment paths globally
    if not (ROOT / "scripts").exists() and (ROOT.parent / "scripts").exists():
        os.chdir(ROOT.parent)

    for d in (r_bin_dir, blast_bin_dir):
        if d and os.path.isdir(d) and d not in os.environ["PATH"]:
            os.environ["PATH"] += os.pathsep + d

    st.markdown("---")

    # ============================ MAIN TABS ============================
    tab_run, tab_results = st.tabs(["Step-by-Step Execution", "Results & Outputs"])

    with tab_run:
        st.subheader("Pipeline Execution Control Panel")
        st.write("Review your parameters in the box above, then execute the workflow steps individually as needed.")
        
        col_a, col_b = st.columns(2)
        
        # --- STEP 0 & 1 ---
        with col_a:
            st.markdown("### Step 0 & 1: Setup & Input Data")
            if st.button("Check Setup", use_container_width=True):
                with st.spinner("Checking setup..."):
                    res = subprocess.run([sys.executable, "scripts/00_check_setup.py"], capture_output=True, text=True)
                    if res.returncode == 0:
                        st.success("Setup check passed!")
                        st.code(res.stdout)
                    else:
                        st.error(f"Setup check failed:\n{res.stderr}")

            if st.button("Run Input Data Step", use_container_width=True):
                with st.spinner("Processing input data..."):
                    if input_mode == "download":
                        cmd = [sys.executable, "scripts/01a_download.py", bioproject, "--limit", str(limit)]
                    else:
                        cmd = [sys.executable, "scripts/01b_import_local.py", local_fastq_dir, "--clean"]
                    res = subprocess.run(cmd, capture_output=True, text=True)
                    if res.returncode == 0:
                        st.success("Input data step completed successfully!")
                        st.code(res.stdout)
                    else:
                        st.error(f"Input data step failed:\n{res.stderr}")

        # --- STEP 2 & 3 ---
        with col_b:
            st.markdown("### Step 2 & 3: Denoising & Taxonomy")

            if st.button(f"Run Denoising ({denoiser.upper()})", use_container_width=True):

                # Find the FASTQ input files
                fastq_dir = ROOT / "data" / "fastq"
                input_files = sorted(
                    list(fastq_dir.glob("*_1.fastq.gz")) +
                    list(fastq_dir.glob("*_2.fastq.gz"))
                )

                # Collect researcher and study information
                study = {
                    "study_name": study_name,
                    "description": study_description
                }

                researcher = {
                    "name": researcher_name,
                    "institution": institution,
                    "department": department,
                }

                # Use the actual settings selected in your Streamlit interface
                configuration = {
                    "denoiser": denoiser,
                    "threads": threads,
                    "maxN": 0,
                    "maxEE": [2, 2],
                    "truncQ": 2,
                    "rm_phix": True,
                    "min_overlap": 20,
                    "multithread": False
                }

                run = start_run(
                    project_root=ROOT,
                    study=study,
                    researcher=researcher,
                    configuration=configuration,
                    input_files=input_files
                )
                manifest_path = run.get("manifest_path") if isinstance(run, dict) else None

                if manifest_path:
                    st.session_state["last_manifest_path"] = str(manifest_path)

                try:
                    with st.spinner(f"Running denoising with {denoiser}..."):
                        if denoiser == "dada2":
                            rscript = shutil.which("Rscript")
                            if not rscript:
                                raise RuntimeError("Rscript was not found. Check your R installation and PATH.")

                            res = subprocess.run(
                                [rscript, "--vanilla", "scripts/02a_dada2.R"],
                                cwd=ROOT,
                                capture_output=True,
                                text=True
                            )

                            if res.returncode != 0:
                                raise RuntimeError(res.stderr)

                            output_files = [
                                ROOT / "results" / "asv_table.tsv",
                                ROOT / "results" / "read_tracking.tsv",
                                ROOT / "results" / "seqtab_nochim.rds",
                                ROOT / "dnabarcoder_input" / "asvs.fasta"
                            ]

                            finish_run(
                                run,
                                project_root=ROOT,
                                actual_settings=configuration,
                                output_files=output_files,
                                status="completed"
                            )

                            st.success("DADA2 denoising completed successfully!")
                            with st.expander("DADA2 output"):
                                st.code(res.stdout)

                        else:
                            cmd = [
                                sys.executable,
                                str(ROOT / "scripts" / "02b_qiime2.py"),
                                "--threads",
                                str(threads)
                            ]

                            if primer_f:
                                cmd.extend(["--primer-f", primer_f])

                            if primer_r:
                                cmd.extend(["--primer-r", primer_r])

                            res = subprocess.run(
                                cmd,
                                cwd=ROOT,
                                capture_output=True,
                                text=True
                            )

                            if res.returncode != 0:
                                raise RuntimeError(res.stderr)

                            finish_run(
                                run,
                                project_root=ROOT,
                                actual_settings=configuration,
                                output_files=[],
                                status="completed"
                            )

                            st.success("QIIME2 denoising completed successfully!")
                            with st.expander("QIIME2 output"):
                                st.code(res.stdout)

                except Exception as exc:
                    finish_run(
                        run,
                        project_root=ROOT,
                        status="failed",
                        errors=[str(exc)]
                    )
                    st.error(f"Denoising failed: {exc}")

                st.info(f"Reproducibility manifest: {run['manifest_path']}")

            if st.button("Run Taxonomic Assignment", use_container_width=True):
                with st.spinner("Assigning taxonomy via dnabarcoder..."):
                    cmd = [sys.executable, "scripts/03a_dnabarcoder_taxonomy.py", "--region", region, "--ncpus", str(ncpus)]
                    res = subprocess.run(cmd, capture_output=True, text=True)
                    if res.returncode == 0:
                        st.success("Taxonomy assignment completed!")
                        st.code(res.stdout)
                    else:
                        st.error(f"Taxonomy assignment failed:\n{res.stderr}")

        st.markdown("---")
        
        # --- STEP 4 ---
        st.markdown("### Step 4: Visualization")
        if st.button("Generate Visualizations", type="primary", use_container_width=True):
            with st.spinner("Generating plots and visualization charts..."):
                viz_success = True
                if visualizer in ("r", "both"):
                    rscript = shutil.which("Rscript") or "Rscript"
                    res_r = subprocess.run([rscript, "scripts/04a_visualize.R", "--region", region, "--rank", rank], capture_output=True, text=True)
                    if res_r.returncode != 0:
                        viz_success = False
                        st.error(f"R visualization failed:\n{res_r.stderr}")
                
                if visualizer in ("dnabarcoder", "both"):
                    res_d = subprocess.run([sys.executable, "scripts/04b_dnabarcoder_visualize.py", "--region", region, "--rank", rank], capture_output=True, text=True)
                    if res_d.returncode != 0:
                        viz_success = False
                        st.error(f"dnabarcoder visualization failed:\n{res_d.stderr}")
                
                if viz_success:
                    st.success("Visualizations generated successfully! Switch to the 'Results & Outputs' tab to view them.")

    with tab_results:
        manifest_path = st.session_state.get("last_manifest_path")

        if manifest_path:
            render_run_report(manifest_path)
        else:
            st.info("No run manifest available yet. Run denoising to create one.")

        st.markdown("---")
        st.subheader("Visualizations & Output Data")
        
        # --- INTERACTIVE KRONA CHART SECTION ---
        st.markdown("### Interactive Taxonomic Krona Chart")
        krona_file = ROOT / "results" / "dnabarcoder_viz" / "asv_taxonomy_table.krona.html"
        
        if krona_file.exists():
            st.success("Krona interactive HTML chart found!")
            with open(krona_file, "rb") as kf:
                st.download_button(
                    label="Download Interactive Krona Chart (.html)",
                    data=kf,
                    file_name="asv_taxonomy_table.krona.html",
                    mime="text/html"
                )
            with st.expander("View Interactive Krona Chart In-App", expanded=False):
                try:
                    with open(krona_file, "r", encoding="utf-8") as kf_read:
                        krona_html_content = kf_read.read()
                        st.components.v1.html(krona_html_content, height=600, scrolling=True)
                except Exception as e:
                    st.error(f"Could not load Krona HTML view: {e}")
        else:
            st.info("ℹ Krona chart not generated yet. Run Step 4 (Visualization) to produce `asv_taxonomy_table.krona.html`.")

        st.markdown("---")

        if visualizer in ("r", "both"):
            st.markdown(f"**R Plots (Rank: {rank.title()}, Region: {region.upper()})**")
            r_plots = [
                f"{rank}_total_abundance_{region}.png",
                f"{rank}_relative_abundance_{region}.png",
                f"bray_curtis_pcoa_{rank}_{region}.png"
            ]
            cols = st.columns(2)
            for i, name in enumerate(r_plots):
                p = ROOT / "results" / "plots" / name
                if p.exists():
                    with cols[i % 2]:
                        st.image(str(p), caption=name.replace("_", " ").title(), use_container_width=True)

        if visualizer in ("dnabarcoder", "both"):
            st.markdown("**dnabarcoder Visualizations**")
            vdir = ROOT / "results" / "dnabarcoder_viz"
            if vdir.exists():
                for p in sorted(vdir.glob("*.visualization.png")):
                    st.image(str(p), caption=p.name, use_container_width=True)

        st.markdown("---")
        st.markdown("**Download Processed Tables**")
        asv_table = ROOT / "results" / "asv_table.tsv"
        read_tracking = ROOT / "results" / "read_tracking.tsv"

        col1, col2 = st.columns(2)
        if asv_table.exists():
            with open(asv_table, "rb") as f:
                col1.download_button("Download ASV Table (.tsv)", f, file_name="asv_table.tsv", mime="text/tab-separated-values")
        if read_tracking.exists():
            with open(read_tracking, "rb") as f:
                col2.download_button("Download Read Tracking (.tsv)", f, file_name="read_tracking.tsv", mime="text/tab-separated-values")

# ============================ CITATIONS PAGE ============================
if nav_page == "Citations":
    st.title("Citations & References")
    st.markdown("This pipeline incorporates several open-source tools and methods. Please cite the following references when using this workbench in your research.")
    st.markdown("---")
    
    citations = [
        {
            "title": "DADA2: High-resolution sample inference from Illumina amplicon data",
            "authors": "Callahan BJ, McMurdie PJ, Rosen MJ, Han AW, Johnson AJ, Holmes SP",
            "journal": "Nature Methods",
            "year": 2016,
            "doi": "10.1038/nmeth.3869",
            "github": "https://github.com/benjjneb/dada2"
        },
        {
            "title": "QIIME 2: Reproducible, interactive, scalable, and extensible microbiome data science",
            "authors": "Bolyen E, Rideout JR, Dillon MR, et al.",
            "journal": "Nature Biotechnology",
            "year": 2019,
            "doi": "10.1038/s41587-019-0209-9",
            "github": "https://github.com/QIIME2"
        },
        {
            "title": "Dnabarcoder: An open-source software package for analysing and predicting DNA sequence similarity cutoffs for fungal sequence identification",
            "authors": "Vu D, Henrick Nilsson R, et al.",
            "journal": "Molecular Ecology Resources",
            "year": 2022,
            "doi": "10.1111/1755-0998.13651",
            "github": "https://github.com/vuthuyduong/dnabarcoder"
        },
        {
            "title": "Reference Datasets for Fungal ITS Sequences",
            "UNITE": "https://unite.ut.ee/",
            "CBS": "https://wi.knaw.nl/",
            "RefSeq": "https://www.ncbi.nlm.nih.gov/refseq/"
        }
    ]
    
    for c in citations:
        st.markdown(f"**{c['title']}**")
        if "authors" in c:
            st.markdown(f"_Authors_: {c['authors']}")
            st.markdown(f"_Journal_: {c['journal']} ({c['year']})")
            st.markdown(f"_DOI_: [{c['doi']}](https://doi.org/{c['doi']})")
        if "github" in c:
            st.markdown(f"_GitHub_: [{c['github']}]({c['github']})")
        st.markdown("---")