FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends libpq-dev gcc \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p uploads

EXPOSE 8000

# Forma shell para expandir $PORT: o Render define a porta em que o serviço
# deve escutar (localmente cai no 8000 padrão).
CMD uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}
