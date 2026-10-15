FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY src/ /app/src/

RUN mkdir -p /app/outputs

ENTRYPOINT ["python"]
