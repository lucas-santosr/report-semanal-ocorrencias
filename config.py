"""
╔══════════════════════════════════════════════════════════╗
║   ENERGIMP – Report Semanal de Pós Operação              ║
║   config.py – Todas as configurações do projeto          ║
╚══════════════════════════════════════════════════════════╝
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Carrega .env a partir da pasta do projeto (onde está config.py), não do CWD
_env_path = Path(__file__).resolve().parent / ".env"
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
# IA – Geração de textos (escolha ONE_PROVIDER)
# ──────────────────────────────────────────────────────────
AI_PROVIDER = os.getenv("AI_PROVIDER", "openai")  # "openai" | "gemini"

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")        # ← definir em variável de ambiente
OPENAI_MODEL   = os.getenv("OPENAI_MODEL", "gpt-4.1")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")        # ← definir em variável de ambiente
GEMINI_MODEL   = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")

def _getenv_bool(name: str, default: bool = False) -> bool:
    val = os.getenv(name)
    if val is None:
        return default
    return val.strip().lower() in ("1", "true", "t", "yes", "y", "on")

# Cache de narrativas (deduplicação entre execuções)
AI_CACHE_ENABLED   = _getenv_bool("AI_CACHE_ENABLED", True)
AI_CACHE_PATH      = os.getenv("AI_CACHE_PATH", ".cache/ai_narrativas_cache.json")
AI_CACHE_MAX_ITEMS = int(os.getenv("AI_CACHE_MAX_ITEMS", "2000"))

# ──────────────────────────────────────────────────────────
# E-MAIL (SMTP)
# ──────────────────────────────────────────────────────────
SMTP_HOST     = os.getenv("SMTP_HOST", "smtp.gmail.com")       # Gmail
# SMTP_HOST   = "smtp.office365.com"   # Outlook/Microsoft 365
SMTP_PORT     = int(os.getenv("SMTP_PORT", "587"))             # TLS  (SSL → 465)
SMTP_USER     = os.getenv("SMTP_USER", "")                     # ← definir em variável de ambiente
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")                 # Senha de App (Google) ← definir em variável de ambiente

EMAIL_FROM    = os.getenv("EMAIL_FROM", "Pós Operação <lucas.rodrigues@energimp.com.br>")
EMAIL_TO      = [
    "lucas.rodrigues@energimp.com.br",
#    "destinatario2@empresa.com",
]
EMAIL_CC      = []   # cópias (opcional)

# ──────────────────────────────────────────────────────────
# MICROSOFT TEAMS
# ──────────────────────────────────────────────────────────
TEAMS_WEBHOOK_URL = os.getenv("TEAMS_WEBHOOK_URL", "") or _ler_teams_url_do_arquivo()

# ──────────────────────────────────────────────────────────
# SHAREPOINT / MICROSOFT GRAPH API
# ──────────────────────────────────────────────────────────
# Pré-requisito: registrar um app no Azure AD (Entra ID) com permissão
#   Sites.ReadWrite.All  (Application, não Delegated) e conceder admin consent.
#
MS_TENANT_ID     = os.getenv("MS_TENANT_ID",     "")   # ID do tenant (diretório)
MS_CLIENT_ID     = os.getenv("MS_CLIENT_ID",     "")   # ID do app registration
MS_CLIENT_SECRET = os.getenv("MS_CLIENT_SECRET", "")   # Segredo do app

# URL do site SharePoint (sem barra final)
SHAREPOINT_SITE        = os.getenv("SHAREPOINT_SITE", "")
# Caminho da pasta dentro da biblioteca "Documentos Partilhados" (sem barra inicial/final)
SHAREPOINT_FOLDER_PATH = os.getenv("SHAREPOINT_FOLDER_PATH", "")

# ──────────────────────────────────────────────────────────
# RELATÓRIO
# ──────────────────────────────────────────────────────────
DAYS_BACK       = 12     # janela de dias (seg → dom anterior)
COMPANY_NAME    = "ENERGIMP"
REPORT_TITLE    = "Report Semanal de Ocorrências - Pós Operação"
