FROM python:3.12-slim-bookworm

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PLANNER_CONTAINER=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --uid 10001 planner

WORKDIR /app
COPY requirements.txt ./
# Use CPU wheels. Linux ARM64 already gets a CPU build from PyPI.
RUN set -eu; \
    if [ "$(uname -m)" = x86_64 ]; then \
        python -m pip download --no-deps --only-binary=:all: \
            --index-url https://download.pytorch.org/whl/cpu \
            --dest /tmp/wheels 'torch==2.6.0+cpu'; \
        set -- /tmp/wheels/torch-*.whl; \
    else \
        set -- 'torch==2.6.0'; \
    fi; \
    python -m pip install "$@" 'pandas==2.2.3' tzdata -r requirements.txt; \
    python -m pip check; \
    rm -rf /tmp/wheels

COPY run.py ./
COPY backend/ ./backend/
COPY model/ ./model/
COPY frontend/ ./frontend/
COPY documentation/MODEL.md documentation/bayes-net.svg ./documentation/
# Keep the verification commands available in the same image.
COPY tests/ ./tests/
RUN mkdir reproduced && chown planner:planner reproduced
USER planner
EXPOSE 8787
STOPSIGNAL SIGINT
HEALTHCHECK --interval=5s --timeout=4s --start-period=45s --retries=5 \
    CMD ["python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8787/', timeout=3).close()"]
CMD ["python", "run.py"]
