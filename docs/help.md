taf-cellbender 0.5.0-r1
Remove ambient RNA and barcode-swapping background from raw droplet counts.
Keep an untouched input copy. Use a fresh writable directory per sample.
Usage:
  taf-cellbender [-h | --help]       Show this wrapper help
  taf-cellbender [-v | --version]    Show the package version
  taf-cellbender -- --version        Show the CellBender version
  taf-cellbender -- --help           Show upstream help
  taf-cellbender cellbender remove-background --help
  taf-cellbender --compile cellbender remove-background --help
  taf-cellbender COMMAND [ARGS...]
The first command word selects an executable even after --. Keep cellbender
before remove-background. Use --compile to inspect the command without running.
TAFFISH 0.13 joins words as shell text. Use trusted arguments and simple paths.
Quote spaces literally, e.g. --exclude-feature-types '"Antibody Capture"'
Inputs and output
  --input PATH     Unfiltered counts including empty droplets
  --output OUT.h5  New, nonempty path in an existing writable directory
  Supply Cell Ranger v2/v3 H5 or MTX directory, Drop-seq DGE (.txt or .txt.gz),
  BD Rhapsody MolsPerCell_Unfiltered (.csv or .csv.gz), H5AD, Loom or sparse
  NPZ with row_index.npy and col_index.npy alongside it.
  Reusing input can overwrite it. Empty output may create hidden .h5 and
  _filtered.h5. Output apostrophes can break DuckDB before H5 even if quoted.
CPU examples for remove-background
  taf-cellbender cellbender remove-background --input raw.h5 --output clean.h5
The defaults include the full model, 150 epochs, MCKP and FPR 0.01.
For a short test on 120 synthetic droplets with 20 expected cells, use
  taf-cellbender cellbender remove-background --input raw.h5 --output clean.h5 \
    --expected-cells 20 --total-droplets-included 80 --low-count-threshold 1 \
    --epochs 2 --z-dim 4 --z-layers 16 --posterior-batch-size 32 --cpu-threads 1
Use sample-specific settings for real data. Inspect convergence and cell calls.

Training and reuse
  --train-only skips export. Avoid --checkpoint none. With positive epochs,
  fresh --train-only can log a save and exit 0 without an archive. A full run
  can exit 1 for the missing file. Verify a trusted archive, omit --train-only
  to resume and check the log for a successful load. Mismatches can
  retrain and replace it. To change FPR after example 1, keep ckpt.tar.gz.
  taf-cellbender cellbender remove-background --input raw.h5 --output again.h5 \
    --checkpoint ckpt.tar.gz --fpr 0.05
  Both H5 files report /metadata/fraction_data_used_for_testing near 0.1 even
  with --training-fraction 1 (empty test set) or 0.8. Save the command. Check
  random splits in a trusted matching checkpoint. In *_train.loaderstate.npz and
  *_test.loaderstate.npz count original_cell_indices and original_empty_indices.
  On this tiny sample --training-fraction 0.7 failed in the encoder with no
  H5. This sets no general cutoff. Use the example settings and check the log.
  --epoch-elbo-fail-fraction (test ELBO drop) or --final-elbo-fail-fraction
  (gap from best) can raise ElboException. --num-training-tries (default 1)
  limits checked attempts. Only checked retries multiply the learning rate
  by --learning-rate-retry-mult. If all fail, one extra run drops both limits.
  It may retrain or reload a checkpoint, overwrite files and
  log Completed yet exit 1. Back up files. Check status and full log. Rerun
  with a fresh directory and checkpoint. Omit the final limit on tiny tests.
  No test losses can mean ValueError, exit 1 and a checkpoint with no retry.
Memory and disk
  --estimator-memory-limit 512MB covers selected DuckDB work. MCKP uses a
  separate connection with its own limit. Budget for the entire process.
  --dataloader-workers 1 adds a worker (default 0). Reserve scratch space.
  --backed-mode can reuse unchecked arrays in clean_mmap beside the output.
  Workflow hashes omit file contents. Change directory, stem and checkpoint
  for new input. Avoid --force-use-checkpoint unless you verified the match.

Outputs and checks
  Inspect clean.h5, clean_filtered.h5, clean_cell_barcodes.csv, clean.log,
  clean_metrics.csv, clean.pdf and clean_report.html (--no-report skips HTML).
  Check clean_posterior.parquet, clean_posterior_latents.csv.gz and optional
  clean_posterior_global_latents.json. Multiple FPRs add _FPR_<value> to matrix,
  metrics and HTML stems. Re-export can overwrite posterior.parquet and
  posterior_latents.csv.gz in the working directory. Reserve tmp.report*.
  Isolate retries. Files may be replaced or stale even on failure. Check HTML
  and counts even after exit 0. A blocked full H5 can leave a filtered matrix
  but CSV total_output_counts of 0. Discard the metrics, rerun in a fresh
  writable directory and verify both matrices and totals by barcode.
  MCKP total_raw_counts can cover called cells only. Sum the untouched input.
  Full H5 non-cell rows are zeroed even for --ignore-features. For analyzed
  non-cells, /droplet_latents/background_fraction can read 0 despite removal
  with MCKP. MAP agreed with the recomputed fractions in this test. Match
  raw and full output totals per barcode and use (raw - output)/(raw + 0.001).
  Prefer full. Fresh naive can lack a checkpoint and simple can fail on
  empty_UMI_threshold. --train-only rejects naive. Use numeric --fpr values
  from 0 inclusive to 1 exclusive. The word cohort fails with MCKP. Supply
  --q for CDF. Version 0.5.0 removed --posterior-regularization and --alpha.

Backend examples
  TAFFISH_CONTAINER_BACKEND=docker taf-cellbender -- --version
  TAFFISH_CONTAINER_BACKEND=podman taf-cellbender -- --version
  TAFFISH_CONTAINER_BACKEND=apptainer taf-cellbender -- --version
Use CPU on native arm64. On Linux amd64 with NVIDIA drivers and backend support,
set TAFFISH_CELLBENDER_GPU=1 and add --cuda. Default auto checks host markers.
Without suitable hardware, force CPU with 0 and omit --cuda.
