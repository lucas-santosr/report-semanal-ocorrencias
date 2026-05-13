"""
╔══════════════════════════════════════════════════════════╗
║   ENERGIMP – Report Semanal de Pós Operação              ║
║   config.py – Todas as configurações do projeto          ║
╚══════════════════════════════════════════════════════════╝
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Carrega .env da raiz do projeto (um nível acima de pipeline/)
_env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=_env_path)


def _ler_teams_url_do_arquivo() -> str:
    """Fallback: lê TEAMS_WEBHOOK_URL direto do .env se load_dotenv não carregar."""
    if not _env_path.exists():
        return ""
    try:
        for line in _env_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("TEAMS_WEBHOOK_URL="):
                valor = line.split("=", 1)[1].strip()
                if valor.startswith('"') and valor.endswith('"'):
                    valor = valor[1:-1]
                elif valor.startswith("'") and valor.endswith("'"):
                    valor = valor[1:-1]
                return valor
    except Exception:
        pass
    return ""


# ──────────────────────────────────────────────────────────
# BANCO DE DADOS (PostgreSQL)
# ──────────────────────────────────────────────────────────
DB_CONFIG = {
    "host":     os.getenv("DB_HOST", "10.51.1.150"),
    "port":     int(os.getenv("DB_PORT", "5432")),
    "dbname":   os.getenv("DB_NAME", "DB_EQM_BI_ENERGIMP"),
    "user":     os.getenv("DB_USER", "bi_energimp"),
    "password": os.getenv("DB_PASSWORD", ""),
    "options":  os.getenv("DB_OPTIONS", "-c search_path=EQM_BI_ENERGIMP"),
}

# ──────────────────────────────────────────────────────────
# IA – Geração de textos
# ──────────────────────────────────────────────────────────
AI_PROVIDER = os.getenv("AI_PROVIDER", "openai")  # "openai" | "gemini"

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL   = os.getenv("OPENAI_MODEL", "gpt-4.1")
# Base da API compatível com OpenAI (ex.: OpenRouter). Vazio = endpoint padrão OpenAI.
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "").strip()
# Modelo alternativo na mesma API (ex.: segundo slug OpenRouter) se o principal falhar.
OPENAI_FALLBACK_MODEL = os.getenv("OPENAI_FALLBACK_MODEL", "").strip()
# Headers opcionais recomendados pelo OpenRouter (https://openrouter.ai/docs).
OPENROUTER_HTTP_REFERER = os.getenv("OPENROUTER_HTTP_REFERER", "").strip()
OPENROUTER_APP_TITLE    = os.getenv("OPENROUTER_APP_TITLE", "").strip()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL   = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")


def _getenv_bool(name: str, default: bool = False) -> bool:
    val = os.getenv(name)
    if val is None:
        return default
    return val.strip().lower() in ("1", "true", "t", "yes", "y", "on")


AI_CACHE_ENABLED   = _getenv_bool("AI_CACHE_ENABLED", True)
AI_CACHE_PATH      = os.getenv("AI_CACHE_PATH", ".cache/ai_narrativas_cache.json")
AI_CACHE_MAX_ITEMS = int(os.getenv("AI_CACHE_MAX_ITEMS", "2000"))

# ──────────────────────────────────────────────────────────
# E-MAIL (SMTP) — desativado no pipeline atual
# ──────────────────────────────────────────────────────────
SMTP_HOST     = os.getenv("SMTP_HOST", "smtp.office365.com")
SMTP_PORT     = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER     = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")

EMAIL_FROM = os.getenv("EMAIL_FROM", "Pós Operação <lucas.rodrigues@energimp.com.br>")
EMAIL_TO   = [e.strip() for e in os.getenv("EMAIL_TO", "lucas.rodrigues@energimp.com.br").split(",") if e.strip()]
EMAIL_CC   = [e.strip() for e in os.getenv("EMAIL_CC", "").split(",") if e.strip()]

# ──────────────────────────────────────────────────────────
# MICROSOFT TEAMS
# ──────────────────────────────────────────────────────────
TEAMS_WEBHOOK_URL = os.getenv("TEAMS_WEBHOOK_URL", "") or _ler_teams_url_do_arquivo()

# ──────────────────────────────────────────────────────────
# SHAREPOINT / MICROSOFT GRAPH API
# ──────────────────────────────────────────────────────────
MS_TENANT_ID     = os.getenv("MS_TENANT_ID",     "")
MS_CLIENT_ID     = os.getenv("MS_CLIENT_ID",     "")
MS_CLIENT_SECRET = os.getenv("MS_CLIENT_SECRET", "")

SHAREPOINT_SITE        = os.getenv("SHAREPOINT_SITE", "")
SHAREPOINT_FOLDER_PATH = os.getenv("SHAREPOINT_FOLDER_PATH", "")

# ──────────────────────────────────────────────────────────
# RELATÓRIO
# ──────────────────────────────────────────────────────────
DAYS_BACK    = int(os.getenv("DAYS_BACK", "7"))
COMPANY_NAME = "ENERGIMP"
REPORT_TITLE = "Report Semanal de Ocorrências - Pós Operação"

# ──────────────────────────────────────────────────────────
# AGENDAMENTO (API – APScheduler em api.py)
# ──────────────────────────────────────────────────────────
# SCHEDULE_MODE: "weekly" (cron) ou "interval" / "hourly" (disparo a cada N horas).
_raw_schedule_mode = os.getenv("SCHEDULE_MODE", "weekly").strip().lower()
if _raw_schedule_mode in ("interval", "hourly"):
    SCHEDULE_MODE = "interval"
else:
    SCHEDULE_MODE = "weekly"

# Em modo interval: período entre execuções (horas). Ignorado em weekly.
SCHEDULE_INTERVAL_HOURS = max(1, min(720, int(os.getenv("SCHEDULE_INTERVAL_HOURS", "1"))))

# Dia da semana: 0–6 ou mon, tue, …, sun (APScheduler; 0 = segunda). Usado só em weekly.
_raw_schedule_dow = os.getenv("SCHEDULE_DAY_OF_WEEK", "mon").strip().lower()
if _raw_schedule_dow.isdigit():
    SCHEDULE_DAY_OF_WEEK = int(_raw_schedule_dow)
else:
    SCHEDULE_DAY_OF_WEEK = _raw_schedule_dow

SCHEDULE_HOUR   = max(0, min(23, int(os.getenv("SCHEDULE_HOUR", "7"))))
SCHEDULE_MINUTE = max(0, min(59, int(os.getenv("SCHEDULE_MINUTE", "0"))))
SCHEDULE_ENABLED = _getenv_bool("SCHEDULE_ENABLED", True)
