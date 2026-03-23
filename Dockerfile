FROM python:3.11-slim

WORKDIR /app

# Dependências do sistema (psycopg2-binary não precisa de libpq-dev)
RUN apt-get update && apt-get install -y --no-install-recommends \
    tzdata \
    && rm -rf /var/lib/apt/lists/*

ENV TZ=America/Sao_Paulo
ENV PYTHONIOENCODING=utf-8
ENV PYTHONUNBUFFERED=1

# Instala dependências Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copia o código
COPY . .

# Cria diretórios de runtime (volumes vão sobrescrever em produção)
RUN mkdir -p dist logs .cache

EXPOSE 8000

CMD ["uvicorn", "api:app", "--host", "0.0.0.0", "--port", "8000"]
