# Sobe a interface do Dagster com o projeto instalado: docker build -t econ . && docker run -p 3000:3000 econ
FROM python:3.12-slim

WORKDIR /app
COPY pyproject.toml ./
COPY src ./src
COPY dbt ./dbt
RUN pip install --no-cache-dir -e . \
    && cd dbt && dbt parse --profiles-dir . -q

ENV ECON_DB_PATH=/app/data/econ.duckdb \
    DAGSTER_HOME=/app/.dagster_home
RUN mkdir -p /app/data /app/.dagster_home

EXPOSE 3000
CMD ["dagster", "dev", "-h", "0.0.0.0", "-p", "3000"]
