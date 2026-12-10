FROM apify/actor-python:3.12

# Install uv for fast, deterministic dependency installation
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

WORKDIR /usr/src/app

# Install dependencies first for Docker layer caching
COPY pyproject.toml ./
RUN uv pip install --system --no-cache .

# Copy Actor source code and metadata
COPY .actor ./.actor
COPY src ./src

# Run as non-root Apify user
USER myuser

CMD ["python3", "-m", "src"]
