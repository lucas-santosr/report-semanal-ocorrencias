"""
╔══════════════════════════════════════════════════════════╗
║   ENERGIMP – Report Semanal de Pós Operação              ║
║   config.py – Todas as configurações do projeto          ║
╚══════════════════════════════════════════════════════════╝
"""

import os
from dotenv import load_dotenv

# Carrega variáveis de ambiente do arquivo .env (se existir)
load_dotenv()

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
# RELATÓRIO
# ──────────────────────────────────────────────────────────
DAYS_BACK       = 7     # janela de dias (seg → dom anterior)
COMPANY_NAME    = "ENERGIMP"
REPORT_TITLE    = "Report Semanal de Ocorrências - Pós Operação"
