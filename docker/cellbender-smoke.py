#!/opt/cellbender/bin/python
"""Independent offline smoke paths for the TAFFISH CellBender image."""

from __future__ import annotations

import gzip
import importlib.metadata as metadata
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

import anndata
import loompy
import numpy as np
import scipy.io
import scipy.sparse as sp
import tables
import torch

from cellbender.remove_background.data.io import load_data, write_matrix_to_cellranger_h5


VERSION = "0.4.0"
SOURCE = Path("/opt/cellbender/share/doc/cellbender/SOURCE")


def synthetic_counts() -> tuple[sp.csc_matrix, np.ndarray, np.ndarray]:
    """Create raw droplet counts with a clear cell/empty separation."""
    rng = np.random.default_rng(12345)
    n_droplets, n_genes, n_cells = 120, 240, 20
    ambient = rng.dirichlet(np.full(n_genes, 0.7))
    profiles = np.vstack(
        [rng.dirichlet(np.full(n_genes, 0.12)), rng.dirichlet(np.full(n_genes, 0.12))]
    )
    matrix = np.zeros((n_droplets, n_genes), dtype=np.int32)
    for i in range(n_droplets):
        if i < n_cells:
            cell_total = int(rng.poisson(1300))
            empty_total = int(rng.poisson(70))
            matrix[i] = rng.multinomial(cell_total, profiles[i % 2])
            matrix[i] += rng.multinomial(empty_total, ambient)
        else:
            matrix[i] = rng.multinomial(int(rng.poisson(70)), ambient)
    barcodes = np.asarray([f"BC{i:05d}-1" for i in range(n_droplets)], dtype="S")
    genes = np.asarray([f"Gene{i:04d}" for i in range(n_genes)], dtype="S")
    return sp.csc_matrix(matrix), barcodes, genes


def write_cellranger_h5(path: Path) -> tuple[sp.csc_matrix, np.ndarray, np.ndarray]:
    matrix, barcodes, genes = synthetic_counts()
    write_matrix_to_cellranger_h5(
        cellranger_version=3,
        output_file=str(path),
        gene_names=genes,
        gene_ids=np.asarray([f"ENSG{i:08d}" for i in range(matrix.shape[1])], dtype="S"),
        feature_types=np.asarray(["Gene Expression"] * matrix.shape[1], dtype="S"),
        genomes=np.asarray(["synthetic"] * matrix.shape[1], dtype="S"),
        barcodes=barcodes,
        count_matrix=matrix,
    )
    return matrix, barcodes, genes


def assert_loaded(path: Path, shape: tuple[int, int]) -> None:
    loaded = load_data(str(path))
    assert loaded["matrix"].shape == shape, (path, loaded["matrix"].shape, shape)
    assert loaded["barcodes"].size == shape[0]
    assert loaded["gene_names"].size == shape[1]


def smoke_identity() -> None:
    assert metadata.version("cellbender") == VERSION
    assert metadata.version("torch").startswith("2.13.0")
    assert metadata.version("pyro-ppl") == "1.9.1"
    assert metadata.version("loompy") == "3.0.8"
    assert SOURCE.is_file()
    source = SOURCE.read_text(encoding="utf-8")
    assert "upstream_tag=v0.4.0" in source
    assert "upstream_commit=18263f4fe744fe5821962e2ededa09a732e3993c" in source
    assert "source_sha256=4e25735f04047fffee68e7082c0471f89ffe0ac28a9f2a90481098503e07b40a" in source
    if os.uname().machine == "x86_64":
        assert torch.version.cuda is not None, torch.__version__
        assert "torch_runtime=2.13.0+cu130" in source
    elif os.uname().machine in {"aarch64", "arm64"}:
        assert torch.version.cuda is None and torch.__version__ == "2.13.0+cpu", torch.__version__
        assert "torch_runtime=2.13.0+cpu" in source
    else:
        raise AssertionError(f"unexpected architecture: {os.uname().machine}")
    print(f"cellbender={VERSION}")
    print(f"torch={torch.__version__}")
    print(f"torch_cuda={torch.version.cuda or 'none'}")


def smoke_formats() -> None:
    with tempfile.TemporaryDirectory(prefix="cellbender-formats-") as tmp:
        root = Path(tmp)
        matrix, barcodes, genes = write_cellranger_h5(root / "raw.h5")
        shape = matrix.shape
        assert_loaded(root / "raw.h5", shape)

        mtx = root / "cellranger-v3"
        mtx.mkdir()
        scipy.io.mmwrite(mtx / "matrix.mtx", matrix.transpose())
        np.savetxt(mtx / "barcodes.tsv", barcodes.astype(str), fmt="%s")
        features = np.column_stack(
            [
                np.asarray([f"ENSG{i:08d}" for i in range(shape[1])]),
                genes.astype(str),
                np.asarray(["Gene Expression"] * shape[1]),
            ]
        )
        np.savetxt(mtx / "features.tsv", features, delimiter="\t", fmt="%s")
        for name in ("matrix.mtx", "barcodes.tsv", "features.tsv"):
            src = mtx / name
            with src.open("rb") as input_handle, gzip.open(str(src) + ".gz", "wb") as output_handle:
                shutil.copyfileobj(input_handle, output_handle)
            src.unlink()
        assert_loaded(mtx, shape)

        dge = root / "dropseq.txt.gz"
        dense = matrix.toarray()
        with gzip.open(dge, "wt", encoding="utf-8") as handle:
            handle.write("# synthetic Drop-seq DGE\n")
            handle.write("GENE\t" + "\t".join(barcodes.astype(str)) + "\n")
            for gene, values in zip(genes.astype(str), dense.transpose()):
                handle.write(gene + "\t" + "\t".join(values.astype(str)) + "\n")
        assert_loaded(dge, shape)

        rhapsody = root / "MolsPerCell_Unfiltered.csv.gz"
        with gzip.open(rhapsody, "wt", encoding="utf-8") as handle:
            handle.write("Cell_Index," + ",".join(genes.astype(str)) + "\n")
            for barcode, values in zip(barcodes.astype(str), dense):
                handle.write(barcode + "," + ",".join(values.astype(str)) + "\n")
        assert_loaded(rhapsody, shape)

        adata = anndata.AnnData(X=matrix.tocsr())
        adata.obs_names = barcodes.astype(str)
        adata.var_names = genes.astype(str)
        adata.write_h5ad(root / "raw.h5ad")
        assert_loaded(root / "raw.h5ad", shape)

        sp.save_npz(root / "raw.npz", matrix.tocsr())
        np.save(root / "row_index.npy", barcodes.astype(str))
        np.save(root / "col_index.npy", genes.astype(str))
        assert_loaded(root / "raw.npz", shape)

        loompy.create(
            str(root / "raw.loom"),
            matrix.transpose(),
            {"Gene": genes.astype(str)},
            {"CellID": barcodes.astype(str)},
        )
        assert_loaded(root / "raw.loom", shape)
    print("formats=cellranger-h5,cellranger-mtx,dropseq-dge,bd-rhapsody,h5ad,npz,loom")


def run_remove_background(
    root: Path,
    model: str,
    epochs: int,
    output_stem: str = "out",
    fpr: str = "0.01",
    expect_new_posterior: bool = True,
) -> Path:
    input_file = root / "raw.h5"
    output_file = root / f"{output_stem}.h5"
    checkpoint = root / "ckpt.tar.gz"
    if not input_file.exists():
        write_cellranger_h5(input_file)
    command = [
        "cellbender",
        "remove-background",
        "--input",
        str(input_file),
        "--output",
        str(output_file),
        "--checkpoint",
        str(checkpoint),
        "--expected-cells",
        "20",
        "--total-droplets-included",
        "80",
        "--low-count-threshold",
        "1",
        "--model",
        model,
        "--epochs",
        str(epochs),
        "--z-dim",
        "4",
        "--z-layers",
        "16",
        "--posterior-batch-size",
        "32",
        "--estimator",
        "map",
        "--cpu-threads",
        "1",
        "--fpr",
        fpr,
    ]
    completed = subprocess.run(
        command,
        cwd=root,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        timeout=900,
        check=False,
        env={**os.environ, "JUPYTER_PLATFORM_DIRS": "1"},
    )
    (root / "console.log").write_text(completed.stdout, encoding="utf-8")
    if completed.returncode != 0:
        print(completed.stdout, file=sys.stderr)
        raise AssertionError(f"cellbender returned {completed.returncode}")
    required = [
        output_file,
        root / f"{output_stem}_filtered.h5",
        root / f"{output_stem}_cell_barcodes.csv",
        root / f"{output_stem}.pdf",
        root / f"{output_stem}.log",
        root / f"{output_stem}_metrics.csv",
        root / f"{output_stem}_report.html",
        checkpoint,
    ]
    if expect_new_posterior:
        required.append(root / f"{output_stem}_posterior.h5")
    for path in required:
        assert path.is_file() and path.stat().st_size > 0, path
    report = (root / f"{output_stem}_report.html").read_text(encoding="utf-8", errors="replace")
    assert f"<title>CellBender: {output_stem}</title>" in report
    assert "Traceback (most recent call last)" not in report
    assert 'class="ansi-red-fg"' not in report
    with tables.open_file(output_file, "r") as handle:
        assert hasattr(handle.root, "matrix")
        assert hasattr(handle.root, "droplet_latents")
        assert hasattr(handle.root.droplet_latents, "cell_probability")
    assert "Completed remove-background." in (root / f"{output_stem}.log").read_text(encoding="utf-8")
    return output_file


def smoke_checkpoint() -> None:
    with tempfile.TemporaryDirectory(prefix="cellbender-checkpoint-") as tmp:
        root = Path(tmp)
        first = run_remove_background(root, model="full", epochs=1, output_stem="first", fpr="0.01")
        second = run_remove_background(
            root,
            model="full",
            epochs=1,
            output_stem="second",
            fpr="0.05",
            expect_new_posterior=False,
        )
        log = (root / "second.log").read_text(encoding="utf-8")
        assert "Loaded checkpoint" in log or "checkpoint loaded" in log.lower()
        print(
            json.dumps(
                {"checkpoint_reused": True, "first_bytes": first.stat().st_size, "second_bytes": second.stat().st_size},
                sort_keys=True,
            )
        )


def smoke_inference() -> None:
    with tempfile.TemporaryDirectory(prefix="cellbender-inference-") as tmp:
        root = Path(tmp)
        output = run_remove_background(root, model="full", epochs=2)
        log = (root / "out.log").read_text(encoding="utf-8")
        assert "Running inference" in log or "Training" in log
        assert "CellBender 0.4.0" in log
        print(json.dumps({"mode": "full", "epochs": 2, "output_bytes": output.stat().st_size}, sort_keys=True))


def smoke_report() -> None:
    with tempfile.TemporaryDirectory(prefix="cellbender-report-") as tmp:
        root = Path(tmp)
        run_remove_background(root, model="full", epochs=1)
        report = (root / "out_report.html").read_text(encoding="utf-8", errors="replace")
        assert "<title>CellBender: out</title>" in report
        assert "CellBender version 0.4.0" in report
        assert "Loaded dataset" in report
        assert "Traceback (most recent call last)" not in report
        assert 'class="ansi-red-fg"' not in report
        embedded_plots = re.findall(r'<img\b[^>]*\bsrc="(data:image/(?:png|svg\+xml);base64,[^"]+)"', report)
        assert len(embedded_plots) >= 3, len(embedded_plots)
        assert sum(len(plot) for plot in embedded_plots) >= 100_000
        remote_resources = sorted(
            set(re.findall(r"(?:src|href)=[\"'](https?://[^\"']+)", report, flags=re.IGNORECASE))
        )
        unexpected = [
            url
            for url in remote_resources
            if not (
                "cdnjs.cloudflare.com/ajax/libs/require.js/" in url
                or "cdnjs.cloudflare.com/ajax/libs/mathjax/" in url
                or "cdn.jsdelivr.net/npm/mathjax@" in url
                or "github.com/broadinstitute/CellBender" in url
            )
        ]
        assert not unexpected, unexpected
        print(json.dumps({"report_bytes": len(report), "remote_resources": remote_resources}, sort_keys=True))


MODES = {
    "identity": smoke_identity,
    "formats": smoke_formats,
    "checkpoint": smoke_checkpoint,
    "inference": smoke_inference,
    "report": smoke_report,
}


def main() -> int:
    if len(sys.argv) != 2 or sys.argv[1] not in MODES:
        print(f"usage: {Path(sys.argv[0]).name} {{{','.join(MODES)}}}", file=sys.stderr)
        return 2
    MODES[sys.argv[1]]()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
