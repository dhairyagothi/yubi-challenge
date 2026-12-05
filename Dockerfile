FROM python:3.11.9-slim-bookworm
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1
RUN python -m pip install --no-cache-dir pip==24.3.1 setuptools==75.1.0 wheel==0.45.0
COPY pyproject.toml README.md SUBMISSION.md ./
COPY src ./src
COPY tests ./tests
COPY experiments ./experiments
RUN python -m pip install --no-cache-dir --no-build-isolation ".[dev]"
CMD ["python", "src/main.py", "--steps", "1000", "--seed", "7"]

