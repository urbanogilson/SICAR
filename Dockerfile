ARG VARIANT="3.12"
FROM python:${VARIANT}-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Install into a venv outside the runtime /sicar volume mount, and non-editable so
# the package does not depend on the copied sources being present at runtime.
ENV UV_PROJECT_ENVIRONMENT=/opt/venv
WORKDIR /app
COPY pyproject.toml uv.lock README.md LICENSE ./
COPY src ./src
RUN uv sync --frozen --no-dev --no-editable

WORKDIR /sicar
ENTRYPOINT ["/opt/venv/bin/python"]
