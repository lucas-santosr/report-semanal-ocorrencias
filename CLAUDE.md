# ENERGIMP – Report Semanal de Pós Operação

## Visão geral

Pipeline Python que automatiza o **Report Semanal de Ocorrências – Pós Operação** da ENERGIMP:
1. Coleta eventos de desligamento do PostgreSQL
2. Gera narrativas com IA (OpenAI GPT-4.1 ou Gemini)
3. Constrói HTML responsivo
4. Publica no SharePoint via Microsoft Graph
5. Notifica no Microsoft Teams via Adaptive Card

**Responsável:** Lucas Rodrigues · COG – Centro de Operação da Geração / Pós Operação

---

## Estrutura de pastas

```
energimp_report/
├── main.py                  ← entrypoint CLI (uso local e Docker)
├── api.py                   ← entrypoint HTTP/Docker (FastAPI + APScheduler)
├── logo_energimp.png
│
├── pipeline/                ← núcleo do negócio (importado por main.py e api.py)
│   ├── config.py            – todas as variáveis de ambiente (lê .env)
│   ├── logger.py            – logging centralizado com rotação diária
│   ├── db_connector.py      – query PostgreSQL → lista de eventos agrupados
│   ├── ai_generator.py      – narrativas via IA + fallback por regras + cache
│   ├── report_builder.py    – HTML 100% baseado em <table> (Outlook/Gmail)
│   ├── teams_sender.py      – Adaptive Card para Microsoft Teams via webhook
│   ├── sharepoint_uploader.py – upload ao SharePoint via Microsoft Graph API
│   └── email_sender.py      – SMTP (DESATIVADO; preservado para reativação)
│
├── tools/                   ← utilitários locais, NÃO entram no Docker
│   ├── scheduler.py         – agendador semanal (alternativa ao APScheduler do api.py)
│   ├── gui_report.py        – interface Tkinter para uso sem IDE
│   ├── gui_report.spec      – spec PyInstaller para gerar .exe
│   └── test_webhook.py      – teste isolado do webhook Teams
│
├── nginx/report.conf        ← bloco location para proxy no nginx
└── docs/ADR-*.md            ← decisões de arquitetura
```

**Fluxo:** `main.py` → coleta → IA → HTML → salva em `dist/` → SharePoint → Teams

---

## Regras de domínio (CRÍTICO)

- **Todos** os eventos do banco já são desligamentos (`text_evento_tipo = 'GERAÇÃO > OCORRÊNCIA > BOP > COM DESLIGAMENTO'`).
- Classificação: `"Manutenção"` se resumo contém `"MANUTEN"`, senão `"Desligamento"`. **NÃO existe classe "Outro".**
- Prefixos de parques (`PEOL-`, `SE-`, `SU-`, `LT-`) são removidos apenas para exibição.
- A janela temporal é configurável via `DAYS_BACK` (padrão: 12 dias).

---

## Convenções de código

- **Python 3.10+**, `python-dotenv`, `psycopg2`, `pandas`, `requests`.
- Todas as configurações passam por `config.py` – nunca hardcode de credenciais.
- Logs via `logger.py` (`get_logger`, `log_execucao`, `log_erro`).
- HTML salvo em `dist/report_energimp_YYYYMMDD_dN.html`.
- Logo: sempre `base64` data URI (`inline_logo=False`) – nunca caminho relativo.
- Rodar no Windows com `PYTHONIOENCODING=utf-8` para evitar UnicodeEncodeError com emojis.

---

## Estado atual e pendências

| Item | Estado |
|---|---|
| Teams (Adaptive Card) | Funcionando |
| SharePoint upload | Implementado – aguardando credenciais Azure AD no `.env` |
| E-mail (SMTP) | **DESATIVADO** – `email_sender.py` preservado para reativação futura |
| Cache IA | Funcionando – `.cache/ai_narrativas_cache.json` |

---

## O que NUNCA fazer

- Nunca commitar `.env`, chaves privadas ou qualquer credencial.
- Nunca usar `inline_logo=True` no HTML salvo em disco.
- Nunca usar `{"type": "Separator"}` como elemento em Adaptive Card v1.2 – usar `"separator": true` como propriedade no elemento seguinte.
- Nunca usar `"color": "Accent"` em Adaptive Card v1.2 – usar `"Attention"`, `"Good"`, `"Warning"`, etc.
- Nunca usar `spread de lista (*[...])` dentro de dict Python.
- Nunca refatorar código além do que foi pedido.
- Nunca adicionar flags CLI além das já existentes (`--dry-run`, `--no-ai`, `--save-html`).
- Nunca classificar evento como `"Outro"` – o fallback correto é `"Desligamento"`.

---

## Infraestrutura

- **PostgreSQL:** `10.51.1.150:5432` · DB `DB_EQM_BI_ENERGIMP` · schema `EQM_BI_ENERGIMP`
- **SharePoint:** `energimpsa.sharepoint.com/sites/PlanejamentodaOperao` · pasta `01 - Operação/1.1 COG.../1.3 Pós operação/report semanal operação`
- **Teams:** webhook em `TEAMS_WEBHOOK_URL` no `.env`
- **Logs:** `logs/energimp_report.log` · rotação diária · 30 dias de histórico
- **Credenciais Graph API:** `MS_TENANT_ID`, `MS_CLIENT_ID`, `MS_CLIENT_SECRET` · permissão `Sites.ReadWrite.All`

---

## Comandos úteis

```bash
# Teste local sem envio (recomendado antes de qualquer mudança)
PYTHONIOENCODING=utf-8 python main.py --dry-run

# Teste sem IA (fallback por regras)
PYTHONIOENCODING=utf-8 python main.py --dry-run --no-ai

# Execução completa
PYTHONIOENCODING=utf-8 python main.py

# Testar conexão com banco
PYTHONIOENCODING=utf-8 python -c "from pipeline.db_connector import testar_conexao; testar_conexao()"

# Testar webhook do Teams isoladamente
PYTHONIOENCODING=utf-8 python tools/test_webhook.py

# Docker
docker compose build
docker compose up -d
curl http://localhost:8000/api/report/health
```
