ARG VARIANT="3.12"
FROM mcr.microsoft.com/devcontainers/python:3-${VARIANT}

# Install additional OS packages.
RUN apt-get update && apt-get install -y ccache

# Install uv (used for dependency management and running tasks).
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/
