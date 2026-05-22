FROM python:3.12-slim

WORKDIR /app
COPY pyproject.toml .
COPY mimo_forge/ mimo_forge/
RUN pip install --no-cache-dir .

ENTRYPOINT ["mimo-forge"]
