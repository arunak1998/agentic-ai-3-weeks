FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim

WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 DATA_DIR=/data PATH="/app/.venv/bin:$PATH"

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev

COPY settings.py ./
COPY week1 week1
COPY week2 week2
COPY week3 week3
COPY notes notes

RUN useradd --create-home app && mkdir /data && chown -R app /data /app/notes
USER app
VOLUME /data
EXPOSE 8000

CMD ["uvicorn", "week3.day20_21_api:api", "--host", "0.0.0.0", "--port", "8000"]
