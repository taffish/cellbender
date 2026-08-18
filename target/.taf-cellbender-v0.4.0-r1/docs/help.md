taf-cellbender 0.4.0-r1

CellBender removes ambient RNA and barcode-swapping background from raw
droplet-based single-cell count matrices before downstream analysis.

Usage:
  taf-cellbender [-h | --help]
  taf-cellbender [-v | --version]
  taf-cellbender cellbender remove-background [OPTIONS]
  taf-cellbender -- [CELLBENDER_OPTIONS...]
  taf-cellbender COMMAND [ARGS...]
  taf-cellbender --compile [ARGS...]

Wrapper options:
  -h, --help       Show this TAFFISH app help
  -v, --version    Show TAFFISH package version
  --compile        Print generated shell code instead of running it
  --               Stop wrapper parsing and pass option-leading arguments

Upstream help and identity:
  taf-cellbender -- --version
  taf-cellbender cellbender remove-background --help

Required inputs:
  --input PATH     Raw, unfiltered droplet count matrix
  --output FILE.h5 Main denoised H5 output; related names use the same stem

Accepted input families:
  Cell Ranger v2/v3 H5 or MTX directory; gzipped Drop-seq DGE;
  gzipped BD Rhapsody MolsPerCell_Unfiltered.csv; H5AD; Loom;
  or NPZ accompanied by row_index.npy and col_index.npy.

CPU example:
  taf-cellbender cellbender remove-background \
    --input raw_feature_bc_matrix.h5 \
    --output sample_cellbender.h5

NVIDIA example on native Linux amd64:
  TAFFISH_CELLBENDER_GPU=1 taf-cellbender cellbender remove-background \
    --cuda --input raw_feature_bc_matrix.h5 \
    --output sample_cellbender.h5

GPU contract:
  TAFFISH_CELLBENDER_GPU=1 passes a GPU device to the container backend;
  upstream --cuda enables CUDA inside CellBender. Both are required.
  The default auto mode only requests a GPU when native Linux x86_64 exposes
  NVIDIA. Use TAFFISH_CELLBENDER_GPU=0 and omit --cuda to force CPU.
  Native linux/arm64 is CPU-only.

Common options:
  --expected-cells N            Prior expected cell count; normally automatic
  --total-droplets-included N   Cells plus part of the empty-droplet plateau
  --epochs N                    Training epochs; inspect convergence afterward
  --learning-rate FLOAT         Tune only when the learning curve warrants it
  --fpr FLOAT [FLOAT ...]       Noise-removal false-positive rate(s)
  --checkpoint FILE             Checkpoint path; default ckpt.tar.gz
  --posterior-batch-size N      Trade posterior speed against memory
  --cpu-threads N               Limit CPU threads

Key fresh-run outputs for --output sample_cellbender.h5:
  sample_cellbender.h5              Full denoised droplet matrix
  sample_cellbender_filtered.h5     Denoised called-cell matrix
  sample_cellbender_report.html     Static QC report
  sample_cellbender.pdf             Inference summary plots
  sample_cellbender.log             Detailed run log and inferred priors
  sample_cellbender_metrics.csv     Run metrics
  sample_cellbender_cell_barcodes.csv
  sample_cellbender_posterior.h5
  ckpt.tar.gz

Reuse a checkpoint with another FPR:
  taf-cellbender cellbender remove-background \
    --input raw_feature_bc_matrix.h5 --output sample_fpr_005.h5 \
    --checkpoint ckpt.tar.gz --fpr 0.05

After each run:
  Read the log for errors and inferred cell/empty-droplet priors. Open the HTML
  report and PDF, check ELBO convergence and cell probabilities, and compare
  biologically relevant signals before and after removal. Keep the raw input.

Boundaries:
  The report and PDF are static artifacts, not a GUI or hosted service.
  CellBender does not replace cell/sample QC or scientific validation.
  Upstream v0.4.0 fresh-run naive and simple model choices have known runtime
  defects; use the default full model unless another mode is independently
  validated. Cromwell/Terra, gsutil, cloud credentials, Seurat, and Scanpy are
  external. Checkpoints must match their input and training workflow.

Documentation: https://cellbender.readthedocs.io/en/latest/usage/index.html
License: TAFFISH packaging Apache-2.0; upstream CellBender BSD-3-Clause.
