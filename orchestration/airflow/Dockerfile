# Airflow 3 image for the local stack (docker compose --profile airflow).
# Airflow and the pipeline get separate Python environments: Airflow 3.4 pins
# SQLAlchemy 2.0, the pipeline uses 2.1. The DAGs call the pipeline's python and dbt
# from /home/airflow/pipeline as subprocesses.
FROM apache/airflow:3.4.0-python3.11

COPY requirements-ci.txt /tmp/requirements-pipeline.txt
RUN python -m venv /home/airflow/pipeline \
 && /home/airflow/pipeline/bin/pip install --no-cache-dir -r /tmp/requirements-pipeline.txt

ENV PIPELINE_PYTHON=/home/airflow/pipeline/bin/python \
    DBT_BIN=/home/airflow/pipeline/bin/dbt \
    PIPELINE_REPO=/opt/pipeline \
    AIRFLOW__CORE__DAGS_FOLDER=/opt/pipeline/orchestration/airflow/dags \
    AIRFLOW__CORE__LOAD_EXAMPLES=False
