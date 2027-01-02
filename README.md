# CellBender

CellBender removes background counts from raw droplet-based single-cell matrices and produces a denoised matrix and quality report.

CellBender is developed by the [CellBender project](https://cellbender.readthedocs.io/). [TAFFISH](https://taffish.com) maintains this package and its container images.

> If you find TAFFISH useful in your research, please [cite our paper](https://doi.org/10.1093/bioinformatics/btag825).

**TAFFISH Tool** · `cellbender` · `0.5.0-r1`

📖 **Usage guide** — See how to install and use this version on [TAFFISH Hub](https://taffish.github.io/en/apps/cellbender/0.5.0-r1/).\
📦 **Container images** — Available on [Docker Hub](https://hub.docker.com/r/taffish/cellbender) and [GHCR](https://github.com/taffish/cellbender/pkgs/container/cellbender).

**[Installation](#installation) · [Quick Start](#quick-start) · [Usage](#usage) · [Inputs and Outputs](#inputs-and-outputs) · [Technical Details](#technical-details) · [Citation](#license-and-citation)**

## What's Included

CellBender 0.5.0 provides `cellbender remove-background` for denoising raw droplet count matrices and generating reports. CPU execution is available on amd64 and arm64. CUDA requires Linux amd64 with compatible NVIDIA drivers and container support. Retries can overwrite files.

## Installation

New to TAFFISH? [Install TAFFISH](https://github.com/taffish/taffish-docs/blob/main/en/quick-start.en.md#install-taffish) and prepare a supported container backend first.

Container platforms: `linux/amd64`, `linux/arm64`.

```sh
taf update
taf install cellbender 0.5.0-r1
```

## Quick Start

Use an unfiltered Cell Ranger matrix `raw.h5` containing cells and empty droplets. Work in a fresh directory to avoid reusing a checkpoint or overwriting outputs.

```sh
taf-cellbender-v0.5.0-r1 cellbender remove-background --input raw.h5 --output clean.h5
```

Verify that `clean.h5` contains denoised counts and `clean_filtered.h5` contains the called cells. A checkpoint alone is not a finished result.

## Usage

### Installation and command mode

With TAFFISH 0.13.0, run

```sh
taf update
taf install cellbender 0.5.0-r1
taf-cellbender-v0.5.0-r1 --version
```

Check the version of the local alias before following these examples. The
image is `ghcr.io/taffish/cellbender:0.5.0-r1`. Initial installation and image
retrieval need access to their respective sources. The packaged CLI can run
offline once the launcher, image and input are available. It needs no
separate reference database or pretrained model.

```sh
taf-cellbender --help
taf-cellbender --version
taf-cellbender -- --help
taf-cellbender -- --version
taf-cellbender cellbender remove-background --help
taf-cellbender --compile cellbender remove-background --help
taf-cellbender python --version
```

The first two commands use wrapper metadata. Use `--` before options for
the default executable. A command word still selects an executable after
`--`, so include `cellbender` before `remove-background`. Use `--compile`
to inspect the generated shell command. Core 0.13.0 joins command words as
shell text. Use trusted arguments and simple file names. To keep a space in
one value, pass literal quotes through the outer shell, as in
`--exclude-feature-types '"Antibody Capture"'`. Quoting only once in the
outer shell loses those quotes before compilation.

### Run on CPU

Place the input under the working directory or another path visible inside
the container. Prefer relative paths. The launcher normally mounts the
working directory and home. Back up inputs and isolate writable mounts.

```sh
taf-cellbender cellbender remove-background --input raw.h5 --output clean.h5
```

CellBender expects empty droplets alongside cells. It reads Cell Ranger
v2/v3 H5 and MTX directories, Drop-seq DGE text, BD Rhapsody
`MolsPerCell_Unfiltered.csv`, H5AD, Loom and Optimus sparse NPZ files.
Plain and gzipped text/CSV inputs use the appropriate filename extension.
Provide `row_index.npy` (barcodes) and `col_index.npy` (features) with NPZ.
Cell Ranger v2 directories contain `matrix.mtx`, `genes.tsv` and
`barcodes.tsv`. For v3, supply `matrix.mtx.gz`, `features.tsv.gz` and
`barcodes.tsv.gz`. The output parent must already exist.

Give `remove-background --output` a new, nonempty `.h5` path. Reusing the
input path can replace the raw matrix even on exit 0. If an empty argument
reaches CellBender, it can write a hidden `.h5` and `_filtered.h5` in the
working directory. Avoid apostrophes in the output path. Even with correct
shell quoting, DuckDB can fail while reading the posterior Parquet file,
leaving a checkpoint and posterior but no count matrices. Keep the original
input separate and retry with a simple name in a fresh directory.

The defaults include model `full`, 150 epochs, estimator `mckp` and FPR
0.01. Inspect the inferred priors in the log before considering explicit
`--expected-cells` and `--total-droplets-included`. Retain a portion of
the empty-droplet plateau. The following settings exercise a 120-droplet,
240-feature synthetic matrix with 20 simulated cells. They are intended for
a short software test.

```sh
taf-cellbender cellbender remove-background --input raw.h5 --output clean.h5 \
  --expected-cells 20 --total-droplets-included 80 --low-count-threshold 1 \
  --epochs 2 --z-dim 4 --z-layers 16 --posterior-batch-size 32 --cpu-threads 1
```

<details>
<summary>Training, memory and reuse</summary>

With `--train-only`, a successful training run normally writes the log and
checkpoint, then exits before estimating the posterior or writing matrices.
Avoid the exact argument `--checkpoint none`. With a positive number of
epochs it skips normal training saves. In a fresh directory `--train-only`
can log a successful save and exit 0 without creating an archive. A full
run can exit 1 when posterior estimation requires the missing file. With
`--epochs 0`, initialization can write an archive literally named `none`.
Use the default `ckpt.tar.gz` or name a real archive. Verify the trusted
file exists and contains the training state before relying on it.

Keep all matching arguments and remove `--train-only` to finish. In a fresh
sample directory, run the following commands in order.

```sh
taf-cellbender cellbender remove-background --input raw.h5 --output clean.h5 \
  --checkpoint split.tar.gz --backed-mode --dataloader-workers 1 \
  --estimator-memory-limit 512MB --no-report --train-only
taf-cellbender cellbender remove-background --input raw.h5 --output clean.h5 \
  --checkpoint split.tar.gz --backed-mode --dataloader-workers 1 \
  --estimator-memory-limit 512MB --no-report
```

Set the memory limit to suit the job. In v0.5.0 the flag applies to the
posterior sort and selected DuckDB operations. MCKP opens a separate
connection without forwarding this limit. Its helper uses half the available
memory by default. Neither the connection setting nor `--cpu-threads`
limits the entire process. Budget for PyTorch, worker processes, Jupyter,
mapped arrays, Parquet sorting, checkpoint copies and scratch files. The
default worker count is zero. `--estimator-multiple-cpu` is still parsed,
but the streaming MCKP call does not use it to select a parallel branch.

For a full run started with the first CPU command, change FPR by retaining the
trusted checkpoint in the working directory and using a new output stem.

```sh
taf-cellbender cellbender remove-background --input raw.h5 --output again.h5 \
  --checkpoint ckpt.tar.gz --fpr 0.05
```

- Check for `Checkpoint loaded successfully.` in the new log. Keep the input
  path and contents, training options, device setting, memory options and
  report selection consistent. Changes can trigger retraining and replacement
  of an existing archive. Keep the original archive separately.
- A matching workflow hash does **not** check input contents. Replacing a
  matrix under the same file name may reuse an old checkpoint. The mapped
  arrays under `clean_mmap/cells` and `clean_mmap/empties` can be reused
  based on their presence alone. Use a new directory, output stem and
  checkpoint for each different input or incompatible run.
- Use only checkpoints you trust and whose input and training settings you
  have independently verified. `--force-use-checkpoint` bypasses the workflow
  check. Never assume compatibility with an earlier release or a different
  device. Prefer rerunning from the preserved raw matrix when uncertain.

#### ELBO checks and retries

For `remove-background`, either optional test ELBO limit can raise
`ElboException`. Both are off by default.

- With test data, CellBender normally evaluates every five epochs. From the
  third test value onward, `--epoch-elbo-fail-fraction` checks a drop from
  the previous test ELBO relative to the absolute change from the first
  to the previous test value.
- `--final-elbo-fail-fraction` checks the last recorded test ELBO against
  the best. A shortfall can fail if there was no improvement over the first
  value or if the shortfall exceeds the specified fraction of that gain.
  With multiple test values a further check can fail when the last test
  loss reaches or exceeds the best loss times one plus the fraction.

`--num-training-tries` defaults to one checked attempt. On each
`ElboException`, CellBender increments its failure count. If that count
is still below the limit, it multiplies the current learning rate by
`--learning-rate-retry-mult` (default 0.2) and retries with checks enabled.
A checkpoint can restore test history and a saved failure count.

Once the count reaches the limit, CellBender runs the workflow **once
more** with both checks disabled and no further rate adjustment. Budget
for possible retraining even with the default of one attempt. The same
checkpoint and output paths are used. Depending on checkpoint availability
and the timing of asynchronous saves, it may train again or load saved
state. It can replace files, write both matrices and metrics, and log
`Completed` yet exit **1** because the checks failed. With `--train-only`
the extra run still stops before export.

Protect earlier results and use a separate checkpoint and working directory.
Check the exit status and full log for failures, rate changes, loads and the
run without restrictions. Treat files from that run as failed output.
Review the test history and settings before rerunning in a fresh directory.
If no test losses were recorded, the final check can instead raise an
empty-sequence `ValueError` and exit 1 without any retry. A checkpoint may
already exist. Omit the final limit on short tests without test history.

</details>

### Compatibility and limitations

- The 0.5.0 parser removed `--posterior-regularization` and `--alpha`.
  Update old command lines before rerunning. It still offers the five models
  `full`, `ambient`, `swapping`, `naive` and `simple`. Fresh `naive` skips
  training but then requires a checkpoint. Fresh `simple` can access the
  missing `empty_UMI_threshold` attribute. Prefer `full`. The training-only
  option explicitly rejects `naive`.
- The full H5 keeps every barcode but zeros rows outside the cell calls.
  The row mask also applies with `--ignore-features`. Compare ignored features
  within called cells. Read the raw matrix for original counts outside them.
- Use numeric FPRs from 0 inclusive to 1 exclusive. The upstream parser
  also allows the word `cohort`, which can fail during MCKP estimation.
  The command help describes numeric 0 for the cohort use case. Use `--q` with
  `--estimator cdf`. Changing FPR alone need not change a non-MCKP estimate.
- The HTML embeds plots. Its template may reference RequireJS and MathJax
  on external CDNs and link to GitHub. Viewing it in a connected browser can
  contact those sites. Open it offline when external requests are unwanted.
  No hosted service, desktop GUI or port is needed.
- The upstream CLI is the only installed CellBender console entry point.
  WDL files are included as documentation. Cromwell, Terra, cloud credentials,
  `gsutil`, Cell Ranger, Seurat and Scanpy remain external. Developer tests,
  documentation builders and simulation extras are outside this CLI package.

### TAFFISH help

```sh
taf-cellbender-v0.5.0-r1 --help
```

See [this release on TAFFISH Hub](https://taffish.github.io/en/apps/cellbender/0.5.0-r1/) for the original help and, where available, structured guides, parameters and command previews.

## Inputs and Outputs

### Files to inspect

For a fresh single-FPR run with `--output clean.h5`, check the following
files. Existing files can be overwritten. Skipped steps can leave older files
in place. Keep working directories private to one invocation at a time.

| File | What to check |
| --- | --- |
| `clean.h5` | Denoised counts over the input droplets and features, plus analyzed droplet metadata. |
| `clean_filtered.h5` | Denoised counts for called cells. Match barcodes by name when comparing rows. |
| `clean_cell_barcodes.csv` | Barcode set called above probability 0.5. |
| `clean_metrics.csv` | Counts, FPR and cell totals for this run. Compare to the H5 contents. |
| `clean.log` | Command, priors, checkpoint status, warnings and final status. |
| `clean.pdf`, `clean_report.html` | Inference plots and static QC report. `--no-report` skips HTML. |
| `clean_posterior.parquet` | Fresh noise probabilities. The older `_posterior.h5` name in the usage guide is obsolete. |
| `clean_posterior_latents.csv.gz`, `clean_posterior_global_latents.json` | Barcode-specific latent values and global latent values when available. |
| `ckpt.tar.gz` | Default checkpoint in the working directory. A fresh completed run can add the posterior to the training state. |

Multiple FPR values add `_FPR_<value>` to matrix, metrics and HTML stems.
For example, `--fpr 0.01 0.05` can create `clean_FPR_0.01.h5` and
`clean_FPR_0.05.h5` while sharing the log, barcode list and PDF. A re-export
from a saved posterior can write `posterior.parquet` and
`posterior_latents.csv.gz` in the working directory instead of a new
stem-specific posterior. Reserve those names, `tmp.report*`, temporary
Parquet files and the selected checkpoint path. Never point output at an
input. A failed or interrupted run can leave partial results or remove
existing output files.

Review individual files even after a successful exit. If a directory blocks
`clean.h5`, `remove-background` can log `Failed to write full streaming H5`,
exit 0 and still write a filtered matrix and misleading metrics. In the short
test the filtered matrix contained 26,294 counts. The CSV reported
`total_output_counts` of 0, `total_counts_removed` of 27,330 and
`fraction_counts_removed` of 1. Discard those metrics. Rerun in a fresh
writable directory and verify both H5 files and their count totals.

Reports and metrics have their own error handling. Validate both matrices,
raw versus denoised count bounds, cell identities, metrics, PDF readability
and embedded plots. Inspect HTML for
notebook tracebacks. Review priors, convergence and biological signals before
using results. Software tests cannot establish biological accuracy.

#### Checking the training split

In both the full and filtered H5 files, `remove-background` writes about
0.1 to `/metadata/fraction_data_used_for_testing` from the default training
fraction. In the short test, `--training-fraction 1` left no test barcodes.
At 0.8 the test set contained 14 of 80 analyzed barcodes and 9 of 40 empty
droplets. Both runs still reported 0.1. Save the command and verify the
random split in the trusted checkpoint for that run. In
`*_train.loaderstate.npz` and `*_test.loaderstate.npz`, count the entries in
`original_cell_indices` and `original_empty_indices` separately. Compare each
test count with its train plus test count. The realized proportions can
differ from one minus the requested training fraction.

On this 120-droplet sample, `--training-fraction 0.7` left too few cells in
the first encoder minibatch and the command exited 1 without an H5 output.
This result sets no general minimum. Keep the example settings for this
test and check the log, exit status and both matrices before using results.

#### Interpreting the metrics

With the default MCKP estimator, `total_raw_counts` in the metrics CSV can
sum only the called cells. CellBender zeros the other rows **in memory**
when forming the target for noise removal, before computing the metrics.
This affects the denominator for `fraction_counts_removed` and the value
of `total_counts_removed`. The total in the input file remains unchanged
when separate output paths are used.

For example, a synthetic matrix with 120 barcodes had 34,394 input counts.
The 80 analyzed barcodes had 31,901 counts. The 20 called cells had 27,330,
the value reported as `total_raw_counts`. MCKP retained 26,294 counts, so
the metrics counted 1,036 removed from cells. Comparing the input and full
output across all droplets gives a difference of 8,100. MAP used 34,394
as its raw total on the same input. For an all-droplet
comparison, independently sum the preserved raw matrix and the full output.
To reproduce the cell-specific calculation, select the raw rows named in
`clean_cell_barcodes.csv`. Match by barcode, check the H5 and CSV totals
and retain the exact estimator and FPR with your results.

The same MCKP step can make `/droplet_latents/background_fraction` in the
full H5 read zero for analyzed barcodes that were not called as cells.
Match `barcode_indices_for_latents` to the full matrix barcodes, then look
up each barcode in the untouched input. Using the two row totals, recompute
`(raw - output) / (raw + 0.001)`. At index 45, all 85 counts disappeared,
giving about 0.999988 despite the recorded zero. All 60 analyzed non-cell
rows showed this discrepancy. The 20 called cells, the filtered matrix and
the MAP control agreed with the calculation on this sample.

## Technical Details

Release: [v0.5.0-r1](https://github.com/taffish/cellbender/tree/v0.5.0-r1) · [Package manifest](https://github.com/taffish/cellbender/blob/4dd5e9979bcb72c026fb860441e1893ad943c72c/taffish.toml) · Image: `ghcr.io/taffish/cellbender:0.5.0-r1`

<details>
<summary>Package overview</summary>

`taf-cellbender` 0.5.0-r1 runs the original
[CellBender v0.5.0](https://github.com/broadinstitute/CellBender/releases/tag/v0.5.0)
`remove-background` command. It estimates and removes ambient RNA and
barcode-swapping background from unfiltered droplet count matrices. Start with
a copy of the raw data and a new writable directory for each sample.
Use separate output names and keep a backup of any checkpoint you need.

</details>

<details>
<summary>Runtime and platforms</summary>

| Native Linux image | Backends | Device support |
| --- | --- | --- |
| `linux/amd64` | Docker, Podman, Apptainer | CPU and optional NVIDIA passthrough with CUDA-enabled PyTorch |
| `linux/arm64` | Docker, Podman | CPU PyTorch |

Use `TAFFISH_CONTAINER_BACKEND=docker`, `podman` or `apptainer` to select
the backend. On native Linux x86_64 the default `TAFFISH_CELLBENDER_GPU=auto`
looks for NVIDIA host markers and may request a device even for CPU work.
Use `TAFFISH_CELLBENDER_GPU=0` and omit `--cuda` to force CPU. On a
suitable Linux amd64 system, request the device and enable CUDA together.

```sh
TAFFISH_CELLBENDER_GPU=1 taf-cellbender cellbender remove-background \
  --cuda --input raw.h5 --output clean.h5
```

This requires compatible host drivers and backend configuration for Docker
`--gpus all`, Podman `--device nvidia.com/gpu=all` or Apptainer `--nv`.
The CPU tests do not establish hardware acceleration or production capacity.

</details>

<details>
<summary>Provenance and tests</summary>

The source archive is tied to upstream commit
[`ed6dd31`](https://github.com/broadinstitute/CellBender/commit/ed6dd31d7b1c32263858d0d092d47d6074a04fa1).
The builder checks the archive and constraints, then supplies local tag
metadata for the original setuptools versioning backend. No upstream code
is patched. Python 3.12.13, PyTorch 2.13.0, Pyro 1.9.1, DuckDB 1.4.4,
PyArrow 23.0.1, AnnData 0.13.2, PyTables 3.11.1 and Jupyter/nbconvert
are included. Loompy 3.0.8 supplies the Loom reader. The Pandas 2.3.3
constraint retains the previous report-compatible environment.

Find `SOURCE`, installation freeze, constraints, upstream documentation,
WDL files and licenses under `/opt/cellbender/share/doc/cellbender/`.
The offline smoke checks entry points, package versions, seven input families,
default MCKP inference, checkpoint reuse with a changed FPR, MAP, H5 outputs,
Parquet and static reports on small synthetic counts.

</details>

## License and Citation

TAFFISH packaging: `Apache-2.0`.

Upstream license information: BSD-3-Clause.

The TAFFISH packaging is Apache-2.0. CellBender and its documentation are
BSD-3-Clause. Runtime dependencies retain their own licenses. Cite Fleming
et al., [Unsupervised removal of systematic background noise from droplet-based
single-cell experiments using CellBender](https://doi.org/10.1038/s41592-023-01943-7),
*Nature Methods* 20, 1323–1335 (2023), [PMID 37550580](https://pubmed.ncbi.nlm.nih.gov/37550580/).

See the [versioned usage guide](https://github.com/broadinstitute/CellBender/blob/v0.5.0/docs/source/usage/index.rst)
and use the installed command help for the 0.5.0 options.

### Citing TAFFISH

Han K et al. [TAFFISH: shell-native command-level reproducibility for bioinformatics](https://doi.org/10.1093/bioinformatics/btag825). *Bioinformatics*. 2026;42(12):btag825.
