ARG DOCKER_REGISTRY="docker.io"
ARG PYTHON_VERSION=3.13

FROM ${DOCKER_REGISTRY}/astral/uv:python${PYTHON_VERSION}-trixie-slim AS builder
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV UV_COMPILE_BYTECODE=1
ENV UV_LINK_MODE=copy
RUN --mount=type=cache,target=/root/.cache/uv \
  --mount=type=bind,source=uv.lock,target=uv.lock \
  --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
  uv sync --frozen --no-dev --no-install-project
COPY . .
RUN --mount=type=cache,target=/root/.cache/uv \
  uv sync --frozen --no-dev

FROM ${DOCKER_REGISTRY}/python:${PYTHON_VERSION}-slim-trixie AS runtime
WORKDIR /app
ENV PATH="/app/.venv/bin:$PATH"
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
COPY --from=builder /app/.venv /app/.venv
COPY ./src /app
ENTRYPOINT ["python", "main.py"]
