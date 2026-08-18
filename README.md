# cellbender

`cellbender` packages [CellBender](https://github.com/broadinstitute/CellBender)
for TAFFISH.

Package identity:

- name: `cellbender`
- command: `taf-cellbender`
- kind: `tool`
- version: `0.4.0-r1`
- license: Apache-2.0 for the TAFFISH packaging
- upstream release: `v0.4.0`
- image: `ghcr.io/taffish/cellbender:0.4.0-r1`
- native platforms: `linux/amd64`, `linux/arm64`

## What This App Packages

CellBender removes ambient RNA and barcode-swapping background from raw
droplet-based single-cell count matrices. This app builds the exact upstream
`v0.4.0` source tag and exposes its `cellbender remove-background` CLI without
changing the scientific implementation or its options.

The image contains Python 3.12, PyTorch, Pyro, the numerical/HDF5 stack,
Jupyter/nbconvert report generation, all upstream input readers, and `loompy`
for the upstream-advertised Loom path. The upstream requirements omit
`loompy`, although the Loom loader calls it through AnnData; adding it closes
that otherwise hidden runtime dependency.

## Scope

This app supports:

- the complete public `cellbender remove-background` option surface;
- Cell Ranger v2/v3 H5 and MTX, Drop-seq DGE, BD Rhapsody CSV, AnnData H5AD,
  Loom, and Optimus-style NPZ inputs;
- CPU execution on both declared platforms;
- NVIDIA acceleration on native `linux/amd64` with a compatible host runtime;
- denoised H5 matrices, checkpoints, posterior data, metrics, logs, PDF plots,
  and the upstream static HTML report.

This app does not provide a desktop GUI, browser service, Cell Ranger, Seurat,
Scanpy, Cromwell/Terra, cloud credentials, or Google Cloud CLI. Upstream WDL
files are retained as documentation, but their workflow engine and `gsutil`
upload boundary remain external.

## Container Contents

- `cellbender`: default upstream command and only official console entry point.
- `jupyter` / `jupyter-nbconvert`: invoked by CellBender to execute and export
  the upstream QC report notebook.
- PyTorch `2.13.0`, Pyro `1.9.1`, NumPy `2.5.2`, SciPy `1.18.0`, Pandas
  `2.3.3`, AnnData `0.13.2`, PyTables `3.11.1`, Matplotlib `3.11.1`, Numba
  `0.67.0`, nbconvert `7.17.1`, and Loompy `3.0.8`.
- `/opt/cellbender/share/doc/cellbender/`: upstream/TAFFISH licenses, upstream
  README and WDL files, exact dependency constraints, full installed freeze,
  and source provenance.

Pandas is deliberately capped at `2.3.3`: CellBender `v0.4.0` report code uses
integer positional indexing that produces a visible notebook traceback under
Pandas 3.x. The runtime smoke rejects both report tracebacks and missing plots.

The `linux/amd64` image uses PyPI's CUDA-enabled PyTorch distribution and also
falls back to CPU when `--cuda` is absent. The `linux/arm64` image deliberately
uses the official PyTorch CPU wheel; current arm64 PyPI resolution would
otherwise bring in unusable CUDA packages and materially inflate the image.

## Usage

Inspect wrapper and upstream help:

```sh
taf-cellbender --help
taf-cellbender --version
taf-cellbender -- --version
taf-cellbender cellbender remove-background --help
```

Run on CPU:

```sh
taf-cellbender cellbender remove-background \
  --input raw_feature_bc_matrix.h5 \
  --output sample_cellbender.h5
```

Run with NVIDIA acceleration on native Linux amd64:

```sh
TAFFISH_CELLBENDER_GPU=1 taf-cellbender cellbender remove-background \
  --cuda \
  --input raw_feature_bc_matrix.h5 \
  --output sample_cellbender.h5
```

Both parts are required: `TAFFISH_CELLBENDER_GPU=1` requests the backend GPU
device, while upstream `--cuda` tells CellBender to use CUDA. The wrapper's
default `auto` mode passes a GPU only when a native Linux x86_64 host exposes a
recognizable NVIDIA device. Set `TAFFISH_CELLBENDER_GPU=0` to force CPU-only
container startup. This variable does not invent GPU support on macOS,
Windows-hosted Linux containers, arm64, or a host lacking compatible NVIDIA
drivers and container runtime integration.

Re-export with a new false-positive rate from a retained checkpoint:

```sh
taf-cellbender cellbender remove-background \
  --input raw_feature_bc_matrix.h5 \
  --output sample_fpr_005.h5 \
  --checkpoint ckpt.tar.gz \
  --fpr 0.05
```

CellBender validates the checkpoint workflow hash. Only use
`--force-use-checkpoint` when you have independently established that the
checkpoint and input are compatible.

## Command Mode

The container default is `cellbender`, while a non-option first argument that
names an executable activates TAFFISH automatic command mode, for example:

```sh
taf-cellbender python --version
```

Use `taf-cellbender -- --version` for an option-leading argument to the default
command. For an upstream subcommand, make the executable explicit:
`taf-cellbender cellbender remove-background ...`. A bare
`taf-cellbender remove-background ...` is interpreted as an executable named
`remove-background` by automatic command mode and is therefore invalid.

## Inputs

| Input | Meaning | Notes |
| --- | --- | --- |
| `--input PATH` | Raw, unfiltered droplet count matrix | Prefer the complete Cell Ranger `raw_feature_bc_matrix.h5`, not a filtered matrix. Directory inputs may be Cell Ranger v2/v3 MTX. |
| `--output FILE.h5` | Main denoised output path | Must end in `.h5`; related output names derive from this stem. |
| `--checkpoint FILE` | Checkpoint path | Defaults to `ckpt.tar.gz`; retain it to resume or change FPR without retraining. |
| `--expected-cells N` | Prior expected cell count | Normally auto-estimated in current CellBender; set only when QC indicates the estimate is poor. |
| `--total-droplets-included N` | Droplets analyzed | Include clear cells plus enough droplets from the empty-droplet plateau; more droplets increase time and memory. |

The input reader accepts Cell Ranger v2/v3 H5 and MTX, gzipped Drop-seq DGE,
gzipped BD Rhapsody `MolsPerCell_Unfiltered.csv`, H5AD, Loom, and NPZ accompanied
by `row_index.npy` and `col_index.npy`. Input orientation and metadata are
normalized by upstream loaders. Always retain the original raw matrix for
comparison and downstream QC.

## Output Notes

For `--output sample_cellbender.h5`, a fresh full-model run normally writes:

| Output | Meaning |
| --- | --- |
| `sample_cellbender.h5` | Denoised matrix containing all input droplets and CellBender latent metadata. |
| `sample_cellbender_filtered.h5` | Denoised matrix restricted to barcodes with cell probability above 0.5. |
| `sample_cellbender_cell_barcodes.csv` | Plain-text cell barcode list. |
| `sample_cellbender_report.html` | Static upstream QC report with plots and recommendations. |
| `sample_cellbender.pdf` | Compact inference summary plots. |
| `sample_cellbender.log` | Detailed run log and inferred priors. |
| `sample_cellbender_metrics.csv` | Machine-readable run metrics. |
| `sample_cellbender_posterior.h5` | Full posterior noise-count information from a newly computed posterior. |
| `ckpt.tar.gz` | Model, optimizer, workflow identity, and posterior checkpoint. |

When an existing checkpoint already contains the posterior, a re-export can
reuse it without writing a second output-stem-specific posterior sidecar. Keep
the report and main H5 for routine use; keep the checkpoint when you may change
FPR or continue training. Checkpoints can be large.

## Resources, GPU, and Platform

CellBender is designed for GPU use, but CPU mode is functional and useful for
small jobs. Production runs can be compute-, memory-, and disk-intensive;
requirements scale with droplets, genes, posterior batch size, model, and
epochs. Upstream commonly recommends about 150 epochs and no more than roughly
300, with convergence judged from the PDF/report rather than assumed.

Native arm64 is CPU-only. The amd64 image contains CUDA user-space libraries,
but a working GPU still depends on a compatible NVIDIA host driver and Docker,
Podman, or Apptainer integration. Local native-arm64 validation covers the full
CPU path. The amd64 image passes build, dependency, identity, help, provenance,
and seven-format checks under QEMU; native-amd64 full inference/report execution
and NVIDIA hardware remain CI or post-publication verification boundaries.

## Visualization and Boundaries

CellBender has no interactive GUI, GUI companion, plugin UI, or long-running
web service. `*_report.html` and `*.pdf` are static artifacts generated after a
CLI run. Open them with a normal browser or PDF viewer on the host; there is no
port, noVNC, SSH, readiness, or Ctrl-C service lifecycle to manage.

The HTML embeds the scientific plots and remains useful offline. The upstream
nbconvert shell may also reference RequireJS, MathJax, and the upstream GitHub
page; those optional remote resources are not needed to run inference and may
be unavailable under a strict offline browser policy.

Upstream `v0.4.0` advertises `naive`, `simple`, `ambient`, `swapping`, and
`full` model choices. Packaging does not remove them. The default `full` path
is the release-qualified path. On a fresh run, the `naive` path reaches an
upstream assertion because it skips training before requiring a checkpoint,
and the `simple` path reaches an upstream missing `empty_UMI_threshold`
attribute after empty-droplet exclusion. These are reproducible upstream
`v0.4.0` behavior, not missing container dependencies; use `full` unless you
have validated another model for your dataset and upstream version.

CellBender is a preprocessing tool, not a substitute for cell/sample QC,
doublet detection, downstream normalization, biological interpretation, or
clinical validation. Review the log, inferred priors, cell probabilities,
training convergence, report warnings, and before/after biological signals.

## Troubleshooting

- CUDA errors: confirm native Linux amd64, compatible NVIDIA drivers and
  backend integration, set `TAFFISH_CELLBENDER_GPU=1`, and include `--cuda`.
  Otherwise omit `--cuda` and set `TAFFISH_CELLBENDER_GPU=0`.
- Implausible cell calls: inspect the UMI curve and report, then consider
  explicit `--expected-cells` and `--total-droplets-included` values.
- Non-converged ELBO: inspect the PDF/report before increasing epochs; upstream
  suggests lowering learning rate for unstable dips and avoiding overtraining.
- Checkpoint mismatch: keep input and training-defining parameters consistent;
  do not reflexively bypass the workflow hash with `--force-use-checkpoint`.
- Loom input errors outside this image often indicate missing `loompy`; this
  package is already included here and checked by the format smoke.

## Testing

Independent, fresh-container offline smoke modes cover exact source/runtime
identity, dependency consistency, all seven advertised input families, real
default `full`-model inference, checkpoint reuse with a changed FPR, all nine
fresh-run output classes, and static HTML/PDF report generation. Build-time
checks intentionally use only stable identity/import/help/linkage assertions so
arm64 QEMU builds do not execute expensive training or report rendering.

The tests establish packaging and representative execution, not scientific
accuracy, convergence, GPU performance, or production-scale resource use on a
real biological dataset.

## License and Citation

TAFFISH app packaging is Apache-2.0. Upstream CellBender source and bundled
documentation remain BSD-3-Clause; both license texts are retained in the
image.

Cite Fleming et al., “Unsupervised removal of systematic background noise from
droplet-based single-cell experiments using CellBender,” *Nature Methods*
20:1323–1335 (2023), DOI
[`10.1038/s41592-023-01943-7`](https://doi.org/10.1038/s41592-023-01943-7),
PMID [`37550580`](https://pubmed.ncbi.nlm.nih.gov/37550580/).

Detailed upstream documentation:
<https://cellbender.readthedocs.io/en/latest/usage/index.html>.
