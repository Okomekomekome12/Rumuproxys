FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY index.py index.html ./

RUN useradd -m appuser
USER appuser

CMD ["sh", "-c", "gunicorn index:app --bind 0.0.0.0:${PORT:-8000} --workers 1 --threads 4 --timeout 30"]