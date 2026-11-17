
import streamlit as st
import subprocess
import sys
import os
import shutil

from pathlib import Path

from scripts.log import start_run, finish_run


# =============================================================================
# APPLICATION CONFIGURATION
# =============================================================================

ROOT = Path(__file__).resolve().parent

os.chdir(ROOT)

st.set_page_config(
    page_title="Metabarcoding Workbench",
    layout="wide",
    initial_sidebar_state="expanded"
)



# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def run_command(command, description, cwd=ROOT):
    """
    Execute a command and display its output.
    Returns the subprocess result.
    """

    with st.spinner(description):

        result = subprocess.run(
            command,
            cwd=cwd,
            capture_output=True,
            text=True
        )

    if result.returncode == 0:

        if result.stdout.strip():
            with st.expander("Execution log"):
                st.code(result.stdout)

    else:

        error_message = result.stderr.strip() or result.stdout.strip()

        st.error(f"{description} failed.")

        with st.expander("Error details", expanded=True):
            st.code(error_message)

    return result


def show_footer():
    """Display the application footer."""

    st.sidebar.markdown("---")

    st.sidebar.markdown(
        """
        <div style="
            text-align: center;
            color: #8292a4;
            font-size: 12px;
            font-family: sans-serif;
        ">
            <p>Westerdijk Fungal Biodiversity Institute</p>
            <p>
                <a href="https://github.com/Theofili/metabarcoding-workbench"
                   target="_blank">
                    GitHub Repository
                </a>
            </p>
            <p>© 2026</p>
        </div>
        """,
        unsafe_allow_html=True
    )


# =============================================================================
# SIDEBAR NAVIGATION
# =============================================================================

st.sidebar.markdown("## Metabarcoding")

st.sidebar.caption("Fungal ITS analysis platform")

st.sidebar.markdown("---")

nav_page = st.sidebar.radio(
    "Navigation",
    ["Workbench", "Documentation", "Citations"],
    label_visibility="collapsed"
)

show_footer()


# =============================================================================
# DOCUMENTATION PAGE
# =============================================================================

if nav_page == "Documentation":

    st.title("Documentation")

    st.markdown(
        "Guides and reference manuals for the fungal ITS metabarcoding pipeline."
    )

    st.markdown("---")

    doc_files_map = {
        "Installation": "docs/installation.md",
        "1. Input Data": "docs/01_input_data.md",
        "2. Denoising": "docs/02_denoising.md",
        "3. Taxonomy": "docs/03_taxonomy.md",
        "4. Visualization": "docs/04_visualization.md"
    }

    doc_choice = st.selectbox(
        "Select documentation section",
        list(doc_files_map.keys())
    )

    file_path = ROOT / doc_files_map[doc_choice]

    if file_path.exists():

        with open(file_path, "r", encoding="utf-8") as file:
            st.markdown(file.read())

    else:

        st.info(
            f"The documentation file {doc_files_map[doc_choice]} "
            "is currently unavailable."
        )


# =============================================================================
# MAIN WORKBENCH
# =============================================================================

if nav_page == "Workbench":

    # -------------------------------------------------------------------------
    # PAGE HEADER
    # -------------------------------------------------------------------------

    st.title("Metabarcoding Workbench")

    st.markdown(
        "*A FAIR fungal ITS metabarcoding pipeline*"
    )

    st.caption(
        "Input reads  →  DADA2 denoising  →  Taxonomic assignment  →  Visualization"
    )

    st.markdown("---")


    # -------------------------------------------------------------------------
    # STUDY AND RESEARCHER INFORMATION
    # -------------------------------------------------------------------------

    with st.expander("Study and researcher information", expanded=False):

        meta_col1, meta_col2 = st.columns(2)

        with meta_col1:

            researcher_name = st.text_input(
                "Researcher name",
                key="researcher_name"
            )

            institution = st.text_input(
                "Institution",
                key="institution"
            )

            department = st.text_input(
                "Department",
                key="department"
            )

        with meta_col2:

            study_name = st.text_input(
                "Study name",
                key="study_name"
            )

            study_description = st.text_area(
                "Study description",
                key="study_description",
                help="Optional study description."
            )


    # -------------------------------------------------------------------------
    # PIPELINE CONFIGURATION
    # -------------------------------------------------------------------------

    st.header("Pipeline Configuration")

    with st.container(border=True):

        col_set1, col_set2 = st.columns(2, gap="large")

        # ---------------------------------------------------------------------
        # INPUT DATA
        # ---------------------------------------------------------------------

        with col_set1:

            st.markdown("### 01 — Input Data")

            input_mode = st.radio(
                "Input mode",
                ["download", "local"],
                horizontal=True,
                format_func=lambda x: (
                    "Download from NCBI"
                    if x == "download"
                    else "Local FASTQ files"
                )
            )

            if input_mode == "download":

                bioproject = st.text_input(
                    "NCBI BioProject ID",
                    value="PRJNA934949"
                )

                limit = st.number_input(
                    "Sample limit",
                    min_value=1,
                    value=10
                )

                local_fastq_dir = "my_fastq"

            else:

                local_fastq_dir = st.text_input(
                    "Local FASTQ directory",
                    value="my_fastq"
                )

                bioproject = ""
                limit = 10


        # ---------------------------------------------------------------------
        # ANALYSIS SETTINGS
        # ---------------------------------------------------------------------

        with col_set2:

            st.markdown("### 02 — Analysis Settings")

            region = st.selectbox(
                "ITS region",
                ["its1", "its2", "its"],
                index=1,
                format_func=lambda x: x.upper()
            )

            ncpus = st.number_input(
                "BLAST CPU threads",
                min_value=1,
                value=4
            )

            visualizer = st.selectbox(
                "Visualization",
                ["both", "r", "dnabarcoder"],
                format_func=lambda x: {
                    "both": "R and dnabarcoder",
                    "r": "R visualizations",
                    "dnabarcoder": "dnabarcoder visualizations"
                }[x]
            )

            rank = st.selectbox(
                "Taxonomic rank",
                [
                    "phylum",
                    "class",
                    "order",
                    "family",
                    "genus",
                    "species"
                ],
                index=4
            )


    # -------------------------------------------------------------------------
    # MAIN TABS
    # -------------------------------------------------------------------------

    st.markdown("---")

    tab_run, tab_results = st.tabs(
        ["Pipeline Execution", "Results and Outputs"]
    )


    # =========================================================================
    # PIPELINE EXECUTION TAB
    # =========================================================================

    with tab_run:

        st.subheader("Pipeline Execution")

        st.write(
            "Run each stage individually. Complete the preceding stages "
            "before proceeding to the next stage."
        )

        st.markdown("---")

        col_a, col_b = st.columns(2, gap="large")


        # =====================================================================
        # STEP 0 AND STEP 1: SETUP AND INPUT DATA
        # =====================================================================

        with col_a:

            st.markdown("### Step 0 — Setup")

            if st.button(
                "Check Setup",
                use_container_width=True
            ):

                result = run_command(
                    [sys.executable, "scripts/00_check_setup.py"],
                    "Checking pipeline setup..."
                )

                if result.returncode == 0:
                    st.success("Setup check passed.")


            st.markdown("### Step 1 — Input Data")

            if st.button(
                "Run Input Data Step",
                use_container_width=True
            ):

                if input_mode == "download":

                    if not bioproject.strip():

                        st.error("Please enter an NCBI BioProject ID.")

                    else:

                        command = [
                            sys.executable,
                            "scripts/01a_download.py",
                            bioproject.strip(),
                            "--limit",
                            str(int(limit))
                        ]

                        result = run_command(
                            command,
                            "Downloading sequencing data..."
                        )

                        if result.returncode == 0:
                            st.success("Input data downloaded successfully.")

                else:

                    local_path = Path(local_fastq_dir)

                    if not local_path.is_absolute():
                        local_path = ROOT / local_path

                    if not local_path.exists():

                        st.error(
                            f"FASTQ directory does not exist: {local_path}"
                        )

                    else:

                        command = [
                            sys.executable,
                            "scripts/01b_import_local.py",
                            str(local_path),
                            "--clean"
                        ]

                        result = run_command(
                            command,
                            "Importing local FASTQ files..."
                        )

                        if result.returncode == 0:
                            st.success("Local FASTQ files imported successfully.")


        # =====================================================================
        # STEP 2: DADA2 DENOISING
        # =====================================================================

        with col_b:

            st.markdown("### Step 2 — DADA2 Denoising")

            st.caption(
                "Quality filtering, error modelling, sample inference "
                "and chimera removal."
            )

            if st.button(
                "Run DADA2 Denoising",
                use_container_width=True
            ):

                fastq_dir = ROOT / "data" / "fastq"

                input_files = sorted(
                    list(fastq_dir.glob("*_1.fastq.gz")) +
                    list(fastq_dir.glob("*_2.fastq.gz"))
                )

                if not input_files:

                    st.error(
                        "No FASTQ files were found. Run the input data step first."
                    )

                else:

                    study = {
                        "study_name": study_name,
                        "description": study_description
                    }

                    researcher = {
                        "name": researcher_name,
                        "institution": institution,
                        "department": department
                    }

                    configuration = {
                        "denoiser": "dada2",
                        "threads": 1,
                        "maxN": 0,
                        "maxEE": [2, 2],
                        "truncQ": 2,
                        "rm_phix": True,
                        "min_overlap": 20,
                        "multithread": False
                    }

                    run = None

                    try:

                        run = start_run(
                            project_root=ROOT,
                            study=study,
                            researcher=researcher,
                            configuration=configuration,
                            input_files=input_files
                        )

                        rscript = shutil.which("Rscript")

                        if not rscript:

                            raise RuntimeError(
                                "Rscript was not found. "
                                "Check the R installation in the Docker image."
                            )

                        result = run_command(
                            [
                                rscript,
                                "--vanilla",
                                "scripts/02a_dada2.R"
                            ],
                            "Running DADA2 denoising..."
                        )

                        if result.returncode != 0:

                            raise RuntimeError(
                                result.stderr.strip()
                                or "DADA2 execution failed."
                            )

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

                        manifest_path = (
                            run.get("manifest_path")
                            if isinstance(run, dict)
                            else None
                        )

                        if manifest_path:
                            st.session_state["last_manifest_path"] = str(
                                manifest_path
                            )

                        st.success(
                            "DADA2 denoising completed successfully."
                        )

                    except Exception as exc:

                        if run is not None:

                            finish_run(
                                run,
                                project_root=ROOT,
                                status="failed",
                                errors=[str(exc)]
                            )

                        st.error(f"DADA2 denoising failed: {exc}")

                    if (
                        run is not None
                        and isinstance(run, dict)
                        and run.get("manifest_path")
                    ):

                        st.info(
                            f"Reproducibility manifest: "
                            f"{run['manifest_path']}"
                        )


            # =================================================================
            # STEP 3: TAXONOMIC ASSIGNMENT
            # =================================================================

            st.markdown("---")

            st.markdown("### Step 3 — Taxonomic Assignment")

            st.caption(
                "Assign fungal taxonomy using dnabarcoder and UNITE references."
            )

            if st.button(
                "Run Taxonomic Assignment",
                use_container_width=True
            ):

                result = run_command(
                    [
                        sys.executable,
                        "scripts/03a_dnabarcoder_taxonomy.py",
                        "--region",
                        region,
                        "--ncpus",
                        str(int(ncpus))
                    ],
                    "Assigning taxonomy using dnabarcoder..."
                )

                if result.returncode == 0:
                    st.success("Taxonomic assignment completed successfully.")


        # =====================================================================
        # STEP 4: VISUALIZATION
        # =====================================================================

        st.markdown("---")

        st.markdown("### Step 4 — Visualization")

        st.write(
            "Generate abundance plots, community composition visualizations "
            "and taxonomic summaries."
        )

        if st.button(
            "Generate Visualizations",
            type="primary",
            use_container_width=True
        ):

            viz_success = True

            # -----------------------------------------------------------------
            # R VISUALIZATION
            # -----------------------------------------------------------------

            if visualizer in ("r", "both"):

                rscript = shutil.which("Rscript")

                if not rscript:

                    st.error("Rscript was not found in the container PATH.")
                    viz_success = False

                else:

                    result_r = run_command(
                        [
                            rscript,
                            "scripts/04a_visualize.R",
                            "--region",
                            region,
                            "--rank",
                            rank
                        ],
                        "Generating R visualizations..."
                    )

                    if result_r.returncode != 0:
                        viz_success = False


            # -----------------------------------------------------------------
            # DNABARCODER VISUALIZATION
            # -----------------------------------------------------------------

            if visualizer in ("dnabarcoder", "both"):

                result_d = run_command(
                    [
                        sys.executable,
                        "scripts/04b_dnabarcoder_visualize.py",
                        "--region",
                        region,
                        "--rank",
                        rank
                    ],
                    "Generating dnabarcoder visualizations..."
                )

                if result_d.returncode != 0:
                    viz_success = False


            if viz_success:

                st.success(
                    "Visualizations generated successfully. "
                    "Open the Results and Outputs tab to view them."
                )


    # =========================================================================
    # RESULTS AND OUTPUTS TAB
    # =========================================================================

    with tab_results:

        st.subheader("Results and Outputs")

        st.write(
            "View and download the files generated by the pipeline."
        )

        st.markdown("---")


        # ---------------------------------------------------------------------
        # REPRODUCIBILITY MANIFEST
        # ---------------------------------------------------------------------

        st.markdown("### Reproducibility")

        manifest_path = st.session_state.get("last_manifest_path")

        if manifest_path and Path(manifest_path).exists():

            st.success("Run manifest available.")

            st.caption(str(manifest_path))

            with open(manifest_path, "rb") as file:

                st.download_button(
                    "Download Run Manifest",
                    data=file,
                    file_name=Path(manifest_path).name,
                    mime="application/json"
                )

        else:

            st.info(
                "No run manifest available yet. "
                "Run DADA2 denoising to create one."
            )


        st.markdown("---")


        # ---------------------------------------------------------------------
        # KRONA VISUALIZATION
        # ---------------------------------------------------------------------

        st.markdown("### Interactive Taxonomic Krona Chart")

        krona_file = (
            ROOT
            / "results"
            / "dnabarcoder_viz"
            / "asv_taxonomy_table.krona.html"
        )

        if krona_file.exists():

            st.success("Krona interactive chart found.")

            with open(krona_file, "rb") as file:

                st.download_button(
                    label="Download Interactive Krona Chart",
                    data=file,
                    file_name="asv_taxonomy_table.krona.html",
                    mime="text/html"
                )

            with st.expander("View Krona Chart", expanded=False):

                try:

                    with open(
                        krona_file,
                        "r",
                        encoding="utf-8"
                    ) as file:

                        krona_html_content = file.read()

                    st.components.v1.html(
                        krona_html_content,
                        height=600,
                        scrolling=True
                    )

                except Exception as exc:

                    st.error(
                        f"Could not load Krona HTML view: {exc}"
                    )

        else:

            st.info(
                "Krona chart has not been generated yet."
            )


        st.markdown("---")


        # ---------------------------------------------------------------------
        # R VISUALIZATIONS
        # ---------------------------------------------------------------------

        if visualizer in ("r", "both"):

            st.markdown("### R Visualizations")

            st.caption(
                f"Taxonomic rank: {rank.title()} | ITS region: {region.upper()}"
            )

            r_plots = [
                f"{rank}_total_abundance_{region}.png",
                f"{rank}_relative_abundance_{region}.png",
                f"bray_curtis_pcoa_{rank}_{region}.png"
            ]

            plots_dir = ROOT / "results" / "plots"

            found_r_plots = False

            cols = st.columns(2)

            for i, name in enumerate(r_plots):

                plot_path = plots_dir / name

                if plot_path.exists():

                    found_r_plots = True

                    with cols[i % 2]:

                        st.image(
                            str(plot_path),
                            caption=name.replace("_", " ").title(),
                            use_container_width=True
                        )

            if not found_r_plots:

                st.info("No R visualization files were found.")


        # ---------------------------------------------------------------------
        # DNABARCODER VISUALIZATIONS
        # ---------------------------------------------------------------------

        if visualizer in ("dnabarcoder", "both"):

            st.markdown("### dnabarcoder Visualizations")

            viz_dir = ROOT / "results" / "dnabarcoder_viz"

            if viz_dir.exists():

                viz_files = sorted(
                    viz_dir.glob("*.visualization.png")
                )

                if viz_files:

                    cols = st.columns(2)

                    for i, file_path in enumerate(viz_files):

                        with cols[i % 2]:

                            st.image(
                                str(file_path),
                                caption=file_path.name,
                                use_container_width=True
                            )

                else:

                    st.info(
                        "No dnabarcoder visualization files were found."
                    )

            else:

                st.info(
                    "The dnabarcoder visualization directory does not exist yet."
                )


        st.markdown("---")


        # ---------------------------------------------------------------------
        # DOWNLOAD PROCESSED TABLES
        # ---------------------------------------------------------------------

        st.markdown("### Download Processed Tables")

        asv_table = ROOT / "results" / "asv_table.tsv"

        read_tracking = ROOT / "results" / "read_tracking.tsv"

        col1, col2 = st.columns(2)

        if asv_table.exists():

            with open(asv_table, "rb") as file:

                col1.download_button(
                    "Download ASV Table",
                    data=file,
                    file_name="asv_table.tsv",
                    mime="text/tab-separated-values",
                    use_container_width=True
                )

        else:

            col1.info("ASV table not available yet.")


        if read_tracking.exists():

            with open(read_tracking, "rb") as file:

                col2.download_button(
                    "Download Read Tracking",
                    data=file,
                    file_name="read_tracking.tsv",
                    mime="text/tab-separated-values",
                    use_container_width=True
                )

        else:

            col2.info("Read tracking table not available yet.")


# =============================================================================
# CITATIONS PAGE
# =============================================================================

if nav_page == "Citations":

    st.title("Citations and References")

    st.write(
        "This pipeline incorporates open-source tools and reference "
        "datasets. Please cite the relevant software and publications "
        "when using this workbench in research."
    )

    st.markdown("---")


    citations = [

        {
            "title": (
                "DADA2: High-resolution sample inference "
                "from Illumina amplicon data"
            ),
            "authors": (
                "Callahan BJ, McMurdie PJ, Rosen MJ, Han AW, "
                "Johnson AJ, Holmes SP"
            ),
            "journal": "Nature Methods",
            "year": 2016,
            "doi": "10.1038/nmeth.3869",
            "github": "https://github.com/benjjneb/dada2"
        },

        {
            "title": (
                "Dnabarcoder: An open-source software package "
                "for analysing and predicting DNA sequence "
                "similarity cutoffs for fungal sequence identification"
            ),
            "authors": "Vu D, Henrick Nilsson R, et al.",
            "journal": "Molecular Ecology Resources",
            "year": 2022,
            "doi": "10.1111/1755-0998.13651",
            "github": "https://github.com/vuthuyduong/dnabarcoder"
        }

    ]


    for citation in citations:

        st.markdown(f"### {citation['title']}")

        st.markdown(
            f"**Authors:** {citation['authors']}"
        )

        st.markdown(
            f"**Journal:** {citation['journal']} ({citation['year']})"
        )

        st.markdown(
            f"**DOI:** "
            f"[{citation['doi']}]"
            f"(https://doi.org/{citation['doi']})"
        )

        st.markdown(
            f"**GitHub:** "
            f"[{citation['github']}]({citation['github']})"
        )

        st.markdown("---")


    # -------------------------------------------------------------------------
    # REFERENCE DATABASES
    # -------------------------------------------------------------------------

    st.markdown("### Reference Databases")

    st.markdown(
        """
        **UNITE**

        [https://unite.ut.ee/](https://unite.ut.ee/)

        Fungal ITS reference database.

        **CBS / Westerdijk Fungal Biodiversity Institute**

        [https://wi.knaw.nl/](https://wi.knaw.nl/)

        Fungal biodiversity and reference resources.

        **NCBI RefSeq**

        [https://www.ncbi.nlm.nih.gov/refseq/](https://www.ncbi.nlm.nih.gov/refseq/)

        Reference sequence database.
        """
    )
