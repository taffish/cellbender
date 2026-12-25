ARG PYTHON_IMAGE=python:3.12.13-slim-bookworm@sha256:4766d8b510c428e595d74b9cc5bbb2fae8e26316fffb4adc89908d79aacd58a2

FROM ${PYTHON_IMAGE} AS builder

ARG TARGETARCH
ARG CELLBENDER_VERSION=0.5.0
ARG CELLBENDER_COMMIT=ed6dd31d7b1c32263858d0d092d47d6074a04fa1
ARG CELLBENDER_SOURCE_URL=https://github.com/broadinstitute/CellBender/archive/refs/tags/v0.5.0.tar.gz
ARG CELLBENDER_SOURCE_SHA256=c8a720bd9db0ea32bdeb7b164f936e2505f1b591189f32a4bc358fb39d5db358
ARG CELLBENDER_CONSTRAINTS_SHA256=b9cb2d3454717c72077606214146d9cee7329abcb8ab5df1d5093d1f804e2264
ARG PYTORCH_CPU_INDEX_URL=https://download.pytorch.org/whl/cpu

ENV DEBIAN_FRONTEND=noninteractive \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DEFAULT_TIMEOUT=120 \
    PIP_RETRIES=5 \
    PYTHONNOUSERSITE=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH=/opt/cellbender/bin:${PATH}

# Keep the tag archive and constraints checks fail-closed. On upstream drift,
# compare against the recorded commit before changing either digest. The wheel
# indexes resolve transitive versions at build time. Compare the recorded freeze
# and repeat the offline tests if a wheel or repository changes.
COPY docker/constraints.txt /tmp/cellbender-constraints.txt

# Use the configured Debian repositories with signed indices. If a package
# disappears, verify its replacement and recheck linkage on both architectures.
RUN set -eux; \
    apt-get -o Acquire::Retries=5 update; \
    apt-get -o Acquire::Retries=5 install -y --no-install-recommends \
        ca-certificates \
        curl \
        git; \
    rm -rf /var/lib/apt/lists/*; \
    test "$(sha256sum /tmp/cellbender-constraints.txt | cut -d ' ' -f 1)" = "${CELLBENDER_CONSTRAINTS_SHA256}"; \
    curl --http1.1 -fSL --retry 8 --retry-delay 5 --retry-all-errors \
        -o /tmp/cellbender-source.tar.gz "${CELLBENDER_SOURCE_URL}"; \
    echo "${CELLBENDER_SOURCE_SHA256}  /tmp/cellbender-source.tar.gz" | sha256sum -c -; \
    mkdir -p /tmp/cellbender-source; \
    tar -xzf /tmp/cellbender-source.tar.gz -C /tmp/cellbender-source --strip-components=1; \
    test -f /tmp/cellbender-source/cellbender/remove_background/report.ipynb; \
    cd /tmp/cellbender-source; \
    git init -q; \
    git config user.name 'TAFFISH reproducible builder'; \
    git config user.email 'noreply@taffish.com'; \
    git add -A; \
    GIT_AUTHOR_DATE='2026-12-22T03:32:07Z' \
      GIT_COMMITTER_DATE='2026-12-22T03:32:07Z' \
      git commit -q -m 'CellBender v0.5.0 source archive'; \
    git tag v0.5.0; \
    python -m venv /opt/cellbender; \
    python -m pip install \
        'pip==26.2.1' \
        'setuptools==84.0.0' \
        'setuptools-git-versioning==3.1.0' \
        'wheel==0.48.0'; \
    case "${TARGETARCH}" in \
      amd64) python -m pip install 'torch==2.13.0' ;; \
      arm64) python -m pip install --extra-index-url "${PYTORCH_CPU_INDEX_URL}" 'torch==2.13.0+cpu' ;; \
      *) echo "unsupported TARGETARCH: ${TARGETARCH}" >&2; exit 1 ;; \
    esac; \
    python -m pip install --prefer-binary \
        --constraint /tmp/cellbender-constraints.txt \
        --requirement /tmp/cellbender-source/requirements.txt \
        'loompy==3.0.8'; \
    mkdir -p /tmp/cellbender-wheel; \
    python -m pip wheel \
        --no-deps \
        --no-build-isolation \
        --wheel-dir /tmp/cellbender-wheel \
        /tmp/cellbender-source; \
    python -m pip install --no-deps /tmp/cellbender-wheel/cellbender-${CELLBENDER_VERSION}-py3-none-any.whl; \
    python -m pip check; \
    test "$(python -c 'import importlib.metadata as md; print(md.version("cellbender"))')" = "${CELLBENDER_VERSION}"; \
    case "${TARGETARCH}" in \
      amd64) python -c 'import importlib.metadata as md; import torch; assert md.version("torch") == "2.13.0" and torch.version.cuda == "13.0", (md.version("torch"), torch.__version__, torch.version.cuda)' ;; \
      arm64) python -c 'import torch; assert torch.__version__ == "2.13.0+cpu" and torch.version.cuda is None, (torch.__version__, torch.version.cuda)' ;; \
      *) echo "unsupported TARGETARCH: ${TARGETARCH}" >&2; exit 1 ;; \
    esac; \
    mkdir -p \
        /opt/cellbender/share/doc/cellbender \
        /opt/cellbender/share/doc/cellbender/wdl \
        /opt/cellbender/share/testdata; \
    cp /tmp/cellbender-source/LICENSE /opt/cellbender/share/doc/cellbender/UPSTREAM-LICENSE; \
    cp /tmp/cellbender-source/README.rst /opt/cellbender/share/doc/cellbender/UPSTREAM-README.rst; \
    cp /tmp/cellbender-source/wdl/*.wdl /opt/cellbender/share/doc/cellbender/wdl/; \
    cp /tmp/cellbender-source/wdl/README.rst /opt/cellbender/share/doc/cellbender/wdl/; \
    cp /tmp/cellbender-constraints.txt /opt/cellbender/share/doc/cellbender/constraints.txt; \
    python -m pip freeze --all > /opt/cellbender/share/doc/cellbender/requirements.freeze.txt; \
    torch_runtime="$(python -c 'import torch; print(torch.__version__)')"; \
    printf '%s\n' \
        "upstream_repo=https://github.com/broadinstitute/CellBender" \
        "upstream_tag=v${CELLBENDER_VERSION}" \
        "upstream_version=${CELLBENDER_VERSION}" \
        "upstream_commit=${CELLBENDER_COMMIT}" \
        "source_url=${CELLBENDER_SOURCE_URL}" \
        "source_sha256=${CELLBENDER_SOURCE_SHA256}" \
        "constraints_sha256=${CELLBENDER_CONSTRAINTS_SHA256}" \
        "python_version=3.12.13" \
        "torch_version=2.13.0" \
        "torch_runtime=${torch_runtime}" \
        "platform_note=linux/amd64 includes the current PyPI CUDA-enabled PyTorch distribution; linux/arm64 uses native CPU PyTorch" \
        "loom_note=loompy is added to close the upstream-advertised Loom input path" \
        "wdl_boundary=WDL files are retained as upstream documentation; Cromwell, Terra, cloud credentials, and gsutil are external orchestration" \
        > /opt/cellbender/share/doc/cellbender/SOURCE; \
    rm -rf \
        /opt/cellbender/lib/python3.12/site-packages/numpy/_core/include \
        /opt/cellbender/lib/python3.12/site-packages/torch/include \
        /opt/cellbender/lib/python3.12/site-packages/torch/share/cmake; \
    find /opt/cellbender -type d \( -name '__pycache__' -o -name '.pytest_cache' \) \
        -prune -exec rm -rf '{}' +; \
    find /opt/cellbender -type f \( -name '*.pyc' -o -name '*.pyo' -o -name '*.a' -o -name '*.so.debug' \) -delete; \
    rm -rf /tmp/* /root/.cache

COPY docker/cellbender-smoke.py /opt/cellbender/share/testdata/cellbender-smoke.py

RUN set -eux; \
    chmod 0755 /opt/cellbender/share/testdata/cellbender-smoke.py; \
    cellbender --version | grep -Fx "${CELLBENDER_VERSION}" >/dev/null; \
    cellbender --help | grep -F 'remove-background' >/dev/null; \
    cellbender remove-background --help | grep -F -- '--total-droplets-included' >/dev/null; \
    python /opt/cellbender/share/testdata/cellbender-smoke.py identity; \
    python -m pip check; \
    find /opt/cellbender -type d -name '__pycache__' -prune -exec rm -rf '{}' +; \
    find /opt/cellbender -type f \( -name '*.pyc' -o -name '*.pyo' \) -delete

FROM ${PYTHON_IMAGE}

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONNOUSERSITE=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    MPLCONFIGDIR=/tmp/matplotlib \
    NUMBA_CACHE_DIR=/tmp/numba-cache \
    JUPYTER_PLATFORM_DIRS=1 \
    LD_LIBRARY_PATH=/opt/cellbender/lib/python3.12/site-packages/triton/_C \
    PATH=/opt/cellbender/bin:${PATH}

# Use the configured Debian repositories with signed indices. If a package
# disappears, verify its replacement and recheck linkage on both architectures.
RUN set -eux; \
    apt-get -o Acquire::Retries=5 update; \
    apt-get -o Acquire::Retries=5 install -y --no-install-recommends \
        ca-certificates \
        libgfortran5 \
        libgomp1 \
        libtbb12; \
    apt-get clean; \
    rm -rf /var/lib/apt/lists/* /var/cache/apt/archives/*

COPY --from=builder /opt/cellbender /opt/cellbender
COPY LICENSE /opt/cellbender/share/doc/cellbender/TAFFISH-LICENSE

RUN set -eux; \
    printf '%s\n' \
        'PATH=/opt/cellbender/bin:$PATH' \
        'export PATH' \
        > /etc/profile.d/cellbender.sh; \
    chmod 0644 /etc/profile.d/cellbender.sh; \
    sh -lc 'test "$(command -v cellbender)" = /opt/cellbender/bin/cellbender; test "$(command -v python)" = /opt/cellbender/bin/python'; \
    cellbender --version | grep -Fx '0.5.0' >/dev/null; \
    python /opt/cellbender/share/testdata/cellbender-smoke.py identity; \
    python -m pip check; \
    : > /tmp/cellbender-ldd.txt; \
    find /opt/cellbender/lib/python3.12/site-packages \
        -type f -name '*.so' -exec ldd '{}' \; >> /tmp/cellbender-ldd.txt 2>&1; \
    if grep -F 'not found' /tmp/cellbender-ldd.txt \
        | grep -Fv 'libcuda.so.1 => not found'; then exit 1; fi; \
    rm -rf /tmp/cellbender-ldd.txt /tmp/matplotlib /tmp/numba-cache

WORKDIR /tmp

ENV TAFFISH_ENV=TAFFISH \
    TAFFISH_NAME=cellbender

LABEL org.opencontainers.image.title="TAFFISH CellBender" \
      org.opencontainers.image.description="CellBender 0.5.0 ambient RNA removal runtime" \
      org.opencontainers.image.source="https://github.com/taffish/cellbender" \
      org.opencontainers.image.licenses="Apache-2.0"
