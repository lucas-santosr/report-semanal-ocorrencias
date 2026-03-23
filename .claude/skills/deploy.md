Guia de deploy e operação do container Docker.

## Pré-requisitos no servidor

```bash
# 1. Criar a rede compartilhada com o nginx (só na primeira vez)
docker network create energimp-net
```

## Build e inicialização

```bash
# Build da imagem
docker compose build

# Subir o container em background
docker compose up -d

# Verificar se subiu
docker compose ps
curl http://localhost:8000/api/report/health
```

## Configurar o nginx

Copie `nginx/report.conf` para o diretório de configuração do seu nginx
(ou inclua o bloco `location` no `server {}` existente):

```bash
cp nginx/report.conf /etc/nginx/conf.d/energimp-report.conf
nginx -t && nginx -s reload
```

Após isso, o endpoint estará disponível em:
- `https://seudominio.com.br/api/report/health`
- `https://seudominio.com.br/api/report/docs` (Swagger UI)

## Uso da API

```bash
# Health check
curl https://seudominio.com.br/api/report/health

# Disparar pipeline completo
curl -X POST https://seudominio.com.br/api/report/run

# Disparar dry-run (sem Teams/SharePoint)
curl -X POST "https://seudominio.com.br/api/report/run?dry_run=true"

# Verificar status de uma execução
curl https://seudominio.com.br/api/report/run/{job_id}

# Ver últimas 50 linhas do log
curl "https://seudominio.com.br/api/report/logs?lines=50"
```

## Atualizar após mudança de código

```bash
docker compose down
docker compose build --no-cache
docker compose up -d
```

## Logs do container

```bash
# Log do uvicorn/FastAPI (stdout do container)
docker compose logs -f energimp-report

# Log do pipeline (arquivo dentro do volume montado)
tail -f logs/energimp_report.log
```

## Parar / remover

```bash
docker compose down          # para e remove o container (volumes preservados)
docker compose down -v       # ⚠️ remove também os volumes anônimos
```
