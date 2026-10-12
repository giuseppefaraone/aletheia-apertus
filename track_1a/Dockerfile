FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY src/run_experiments.py /app/src/run_experiments.py

RUN mkdir -p /app/data/results

ENTRYPOINT ["python", "/app/src/run_experiments.py"]
