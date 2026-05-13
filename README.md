# ENERGIMP - Report Semanal de Pos Operacao

Pipeline em Python para automatizar o report semanal de ocorrencias de pos-operacao da ENERGIMP, com:

- coleta de eventos no PostgreSQL;
- geracao de narrativas por IA (OpenAI ou Gemini), com fallback por regras;
- montagem de HTML compativel com Outlook/Gmail;
- publicacao no SharePoint via Microsoft Graph;
- notificacao no Microsoft Teams por Adaptive Card.

Responsavel: Lucas Rodrigues (COG - Centro de Operacao da Geracao / Pos Operacao)

---

## Sumario

- [Visao geral](#visao-geral)
- [Arquitetura e fluxo](#arquitetura-e-fluxo)
- [Estrutura de pastas](#estrutura-de-pastas)
- [Pre-requisitos](#pre-requisitos)
- [Instalacao local](#instalacao-local)
- [Configuracao de ambiente (.env)](#configuracao-de-ambiente-env)
- [Como executar (CLI)](#como-executar-cli)
- [Como executar (API HTTP)](#como-executar-api-http)
- [Docker](#docker)
- [Agendamento](#agendamento)
- [Integracoes externas](#integracoes-externas)
- [Observabilidade e logs](#observabilidade-e-logs)
- [Troubleshooting](#troubleshooting)
- [Seguranca](#seguranca)
- [Roadmap e decisoes de arquitetura](#roadmap-e-decisoes-de-arquitetura)

---

## Visao geral

O projeto gera semanalmente um arquivo HTML com ocorrencias de desligamento e manutencao, usando dados do banco operacional e regras de negocio da Pos Operacao.

Entradas principais:
- dados do PostgreSQL;
- configuracoes via `.env`.

Saidas principais:
- arquivo HTML em `dist/`;
- upload do HTML para SharePoint (opcional, conforme credenciais);
- mensagem de resumo no Teams (opcional, conforme webhook).

---

## Arquitetura e fluxo

Fluxo principal:

1. `main.py` calcula janela temporal e coleta eventos no banco.
2. `pipeline.ai_generator` gera narrativa por evento:
   - usando OpenAI ou Gemini, ou
   - fallback por regras se `--no-ai` ou falha na IA.
3. `pipeline.report_builder` monta HTML baseado em `table`.
4. HTML e salvo em `dist/report_energimp_YYYYMMDD_dN.html`.
5. Se nao for `--dry-run`:
   - faz upload para SharePoint;
   - envia card para Teams com resumo e link.

Entrada alternativa:
- `api.py` expoe o pipeline via FastAPI (`/api/report/*`) e roda scheduler semanal via APScheduler.

---

## Estrutura de pastas

```text
energimp_report/
|- main.py                        # Entrypoint CLI
|- api.py                         # Entrypoint HTTP (FastAPI + APScheduler)
|- Dockerfile
|- docker-compose.yml
|- requirements.txt
|- README.md
|- .env                           # Nao versionar
|
|- pipeline/
|  |- __init__.py
|  |- config.py                   # Leitura centralizada de variaveis de ambiente
|  |- logger.py                   # Logging e utilitarios de log
|  |- db_connector.py             # Consulta/transformacao de eventos no PostgreSQL
|  |- ai_generator.py             # Narrativas por IA + fallback + cache
|  |- report_builder.py           # Geracao de HTML do report
|  |- teams_sender.py             # Envio Adaptive Card para Teams
|  |- sharepoint_uploader.py      # Upload no SharePoint via Graph API
|  |- email_sender.py             # Preservado (envio desativado no pipeline atual)
|
|- tools/
|  |- scheduler.py                # Agendamento local alternativo
|  |- test_webhook.py             # Teste isolado do webhook Teams
|  |- gui_report.py               # Interface local (Tkinter)
|
|- dist/                          # Relatorios HTML gerados
|- logs/                          # Logs do processo
|- .cache/                        # Cache de narrativas IA
|- docs/
|  |- ADR-001-pipeline-architecture.md
|  |- ADR-002-teams-adaptive-card.md
|  |- ADR-003-logo-base64.md
|  |- ADR-004-email-disabled.md
```

---

## Pre-requisitos

- Python 3.10+ (recomendado 3.11 para paridade com Dockerfile).
- Acesso de rede para:
  - PostgreSQL (`10.51.1.150:5432`);
  - endpoints Microsoft (Graph/SharePoint/Teams);
  - endpoint do provedor de IA (OpenAI ou Gemini).
- Credenciais validas para banco e integracoes desejadas.

Dependencias Python (resumo):
- `psycopg2-binary`, `pandas`, `python-dotenv`;
- `openai` e/ou `google-generativeai`;
- `fastapi`, `uvicorn`, `apscheduler`, `schedule`.

---

## Instalacao local

No PowerShell, dentro da raiz do projeto:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1

pip install --upgrade pip
pip install -r requirements.txt
```

Se houver bloqueio de script no PowerShell:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

---

## Configuracao de ambiente (.env)

Todas as variaveis sao centralizadas em `pipeline/config.py`.

Exemplo completo de `.env`:

```env
# -----------------------------
# Banco de dados (PostgreSQL)
# -----------------------------
DB_HOST=10.51.1.150
DB_PORT=5432
DB_NAME=DB_EQM_BI_ENERGIMP
DB_USER=bi_energimp
DB_PASSWORD=SUA_SENHA
DB_OPTIONS=-c search_path=EQM_BI_ENERGIMP

# -----------------------------
# Janela do relatorio
# -----------------------------
DAYS_BACK=7

# -----------------------------
# Agendamento (API / APScheduler em api.py)
# -----------------------------
SCHEDULE_ENABLED=true
# weekly = cron semanal | interval (ou hourly) = a cada N horas (testes)
SCHEDULE_MODE=weekly
SCHEDULE_DAY_OF_WEEK=mon
SCHEDULE_HOUR=7
SCHEDULE_MINUTE=0
# Usado apenas se SCHEDULE_MODE=interval (ou hourly); padrao 1
# SCHEDULE_INTERVAL_HOURS=1

# -----------------------------
# IA
# -----------------------------
AI_PROVIDER=openai
OPENAI_API_KEY=sk-or-v1-...
OPENAI_MODEL=openai/gpt-oss-120b:free
# OpenRouter (SDK OpenAI + base_url). Deixe vazio para API oficial OpenAI.
OPENAI_BASE_URL=https://openrouter.ai/api/v1
OPENAI_FALLBACK_MODEL=minimax/minimax-m2.5:free
# Opcional no OpenRouter (ver documentacao):
# OPENROUTER_HTTP_REFERER=https://seu-site-ou-repo
# OPENROUTER_APP_TITLE=ENERGIMP Report

GEMINI_API_KEY=
GEMINI_MODEL=gemini-2.0-flash

AI_CACHE_ENABLED=true
AI_CACHE_PATH=.cache/ai_narrativas_cache.json
AI_CACHE_MAX_ITEMS=2000

# -----------------------------
# Microsoft Teams
# -----------------------------
TEAMS_WEBHOOK_URL=https://...IncomingWebhook/...

# -----------------------------
# SharePoint / Microsoft Graph
# -----------------------------
MS_TENANT_ID=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
MS_CLIENT_ID=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
MS_CLIENT_SECRET=SEU_SECRET
SHAREPOINT_SITE=https://energimpsa.sharepoint.com/sites/PlanejamentodaOperao
SHAREPOINT_FOLDER_PATH=01 - Operacao/1.1 COG.../1.3 Pos operacao/report semanal operacao

# -----------------------------
# SMTP (preservado, envio desativado)
# -----------------------------
SMTP_HOST=smtp.office365.com
SMTP_PORT=587
SMTP_USER=
SMTP_PASSWORD=
EMAIL_FROM=Pos Operacao <lucas.rodrigues@energimp.com.br>
EMAIL_TO=lucas.rodrigues@energimp.com.br
EMAIL_CC=
```

Importante:
- nunca commite `.env`;
- nunca commite chaves/senhas/certificados;
- mantenha `MS_CLIENT_SECRET` e chaves de IA apenas em ambiente seguro.

---

## Como executar (CLI)

Com venv ativo:

```powershell
python main.py
```

Flags disponiveis:

- `--dry-run`: gera e salva HTML, mas nao envia para SharePoint/Teams.
- `--no-ai`: nao chama IA e usa narrativa por regras.
- `--save-html <caminho>`: salva o HTML em caminho customizado.

Exemplos:

```powershell
# Geracao local sem envio externo
python main.py --dry-run

# Geracao local sem IA
python main.py --dry-run --no-ai

# Execucao completa (SharePoint + Teams, se configurados)
python main.py

# Salvar em arquivo especifico
python main.py --dry-run --save-html C:\temp\report_teste.html
```

Saida padrao:
- HTML em `dist/report_energimp_YYYYMMDD_dN.html` (quando `--save-html` nao e informado).

---

## Como executar (API HTTP)

Subir API local:

```powershell
uvicorn api:app --host 0.0.0.0 --port 8000
```

Endpoints:

- `GET /api/report/health` - status do servico.
- `POST /api/report/run?dry_run=false&no_ai=false` - dispara pipeline em background.
- `GET /api/report/run/{job_id}` - status de uma execucao.
- `GET /api/report/jobs?limit=20` - historico de execucoes em memoria.
- `GET /api/report/logs?lines=100` - ultimas linhas do log.
- `GET /api/report/schedule` - configuracao do agendamento e proximo disparo.
- `GET /api/report/docs` - Swagger UI.

Exemplos com `curl`:

```bash
curl http://localhost:8000/api/report/health
curl -X POST "http://localhost:8000/api/report/run?dry_run=true&no_ai=true"
curl "http://localhost:8000/api/report/jobs?limit=10"
curl "http://localhost:8000/api/report/schedule"
```

Notas:
- os jobs da API ficam em memoria (`_jobs`), entao sao perdidos ao reiniciar processo/container;
- o agendamento via APScheduler usa `SCHEDULE_MODE`: `weekly` (cron: dia/hora/minuto, padrao segunda 07:00, fuso `America/Sao_Paulo`) ou `interval` / `hourly` (`SCHEDULE_INTERVAL_HOURS`, ex.: 1). Com `SCHEDULE_ENABLED=false`, nao ha disparo automatico — use `POST /api/report/run` para executar manualmente.

---

## Docker

### Build e subida

```bash
docker compose build
docker compose up -d
```

### O que o `docker-compose.yml` faz

- expoe `8000:8000`;
- le variaveis de `.env`;
- persiste:
  - `./dist -> /app/dist`
  - `./logs -> /app/logs`
  - `./.cache -> /app/.cache`
- conecta na rede externa `energimp-net`.

Criar a rede, se necessario:

```bash
docker network create energimp-net
```

Health check manual:

```bash
curl http://localhost:8000/api/report/health
```

---

## Agendamento

Existem duas opcoes:

1. **APScheduler em `api.py`**  
   Quando `SCHEDULE_ENABLED=true` (padrao), a API registra um job ao subir. Variaveis no `.env` (lidas em `pipeline/config.py`):

   | Variavel | Descricao |
   |----------|-----------|
   | `SCHEDULE_ENABLED` | `true`/`false` — liga ou desliga o disparo automatico |
   | `SCHEDULE_MODE` | `weekly` (padrao) = cron semanal; `interval` ou `hourly` = disparo a cada `SCHEDULE_INTERVAL_HOURS` horas |
   | `SCHEDULE_INTERVAL_HOURS` | Em modo `interval`/`hourly`: horas entre execucoes (1–720; padrao 1). Ignorado em `weekly` |
   | `SCHEDULE_DAY_OF_WEEK` | Modo `weekly`: dia `mon`…`sun` ou `0`…`6` (APScheduler; `0` = segunda) |
   | `SCHEDULE_HOUR` | Modo `weekly`: hora local (0–23), fuso `America/Sao_Paulo` |
   | `SCHEDULE_MINUTE` | Modo `weekly`: minuto (0–59) |

   Exemplo teste a cada 1 hora: `SCHEDULE_MODE=interval` e `SCHEDULE_INTERVAL_HOURS=1`.

   Consulta em runtime: `GET /api/report/schedule` (configuracao e `next_run` quando o scheduler esta ativo).

2. **`tools/scheduler.py` (alternativa local)**  
   Para execucao fora da API:

```powershell
python tools/scheduler.py
```

Use apenas uma estrategia de agendamento em producao para evitar execucoes duplicadas.

---

## Integracoes externas

### PostgreSQL

- Banco: `DB_EQM_BI_ENERGIMP`
- Schema: `EQM_BI_ENERGIMP`
- Regra de dominio: os eventos retornados ja sao de desligamento.

Teste de conexao:

```powershell
python -c "from pipeline.db_connector import testar_conexao; testar_conexao()"
```

### OpenAI / Gemini

- selecao via `AI_PROVIDER` (`openai` ou `gemini`);
- com `AI_PROVIDER=openai`, e possivel usar **OpenRouter** (ou outro provedor compativel): defina `OPENAI_BASE_URL` (ex.: `https://openrouter.ai/api/v1`), `OPENAI_MODEL` e `OPENAI_API_KEY` daquele provedor; use `OPENAI_FALLBACK_MODEL` para um segundo slug se o principal falhar;
- headers opcionais OpenRouter: `OPENROUTER_HTTP_REFERER`, `OPENROUTER_APP_TITLE`;
- fallback automatico por regras em falha da IA;
- cache local reduz custo e latencia.

### SharePoint (Microsoft Graph)

Necessario configurar:
- `MS_TENANT_ID`
- `MS_CLIENT_ID`
- `MS_CLIENT_SECRET`
- `SHAREPOINT_SITE`
- `SHAREPOINT_FOLDER_PATH`

Permissao esperada no app registration:
- `Sites.ReadWrite.All` (Application Permission), com admin consent.

### Microsoft Teams

Necessario:
- `TEAMS_WEBHOOK_URL` valido de Incoming Webhook.

Teste isolado do webhook:

```powershell
python tools/test_webhook.py
```

---

## Observabilidade e logs

- Arquivo padrao: `logs/energimp_report.log`
- Rotacao diaria (configurada no logger do projeto)
- API permite leitura rapida via `GET /api/report/logs`

Boas praticas:
- revisar erro de integracao (Teams/Graph) antes de considerar falha de negocio;
- acompanhar taxa de cache de IA para controle de custo/tempo;
- monitorar tamanho de `dist/` e politica de retencao.

---

## Troubleshooting

### 1) Erro de conexao no banco

Verificar:
- `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`;
- conectividade de rede/VPN/firewall;
- permissao de usuario no banco/schema.

### 2) Erro de autenticacao no SharePoint/Graph (401/403)

Verificar:
- tenant/client id/secret;
- permissao `Sites.ReadWrite.All`;
- admin consent concedido;
- URL correta em `SHAREPOINT_SITE`.

### 3) Webhook Teams falhando

Verificar:
- URL completa de webhook em `TEAMS_WEBHOOK_URL`;
- politica do tenant para Incoming Webhooks;
- conectividade de saida do host/container.

### 4) Problemas de encoding no Windows

Executar com:

```powershell
$env:PYTHONIOENCODING="utf-8"
python main.py --dry-run
```

### 5) Nenhum evento encontrado

Pode ser comportamento esperado para a janela configurada. Ajuste `DAYS_BACK` e valide no banco.

---

## Seguranca

- nao versionar `.env`, secrets ou chaves privadas;
- usar credenciais com menor privilegio possivel;
- rotacionar segredos periodicamente;
- isolar webhook Teams e app registration por ambiente (hml/prod) quando possivel.

---

## Roadmap e decisoes de arquitetura

Documentos de decisao em `docs/`:
- `ADR-001-pipeline-architecture.md`
- `ADR-002-teams-adaptive-card.md`
- `ADR-003-logo-base64.md`
- `ADR-004-email-disabled.md`

Estado atual:
- Teams: funcionando;
- SharePoint: implementado (depende de credenciais validas no `.env`);
- Email SMTP: desativado no pipeline atual, modulo preservado.

---

## Comandos rapidos

```powershell
# instalar dependencias
pip install -r requirements.txt

# teste de banco
python -c "from pipeline.db_connector import testar_conexao; testar_conexao()"

# teste de webhook
python tools/test_webhook.py

# dry-run local
python main.py --dry-run

# execucao completa
python main.py

# API local
uvicorn api:app --host 0.0.0.0 --port 8000

# Docker
docker compose build
docker compose up -d
```
