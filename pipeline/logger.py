"""
╔══════════════════════════════════════════════════════════╗
║   ENERGIMP – Report Semanal de Pós Operação              ║
║   logger.py – Logging centralizado do pipeline           ║
╚══════════════════════════════════════════════════════════╝
"""

import logging
import os
from logging.handlers import TimedRotatingFileHandler

# logs/ fica na raiz do projeto (um nível acima de pipeline/)
_LOG_DIR  = os.path.join(os.path.dirname(__file__), "..", "logs")
_LOG_FILE = os.path.join(_LOG_DIR, "energimp_report.log")

_FMT  = "%(asctime)s | %(levelname)-8s | %(name)-20s | %(message)s"
_DFMT = "%Y-%m-%d %H:%M:%S"


def _build_handler_file() -> logging.Handler:
    os.makedirs(_LOG_DIR, exist_ok=True)
    h = TimedRotatingFileHandler(
        _LOG_FILE,
        when="midnight",
        interval=1,
        backupCount=30,
        encoding="utf-8",
    )
    h.suffix = "%Y-%m-%d"
    h.setFormatter(logging.Formatter(_FMT, datefmt=_DFMT))
    return h


def _build_handler_console() -> logging.Handler:
    h = logging.StreamHandler()
    h.setFormatter(logging.Formatter(_FMT, datefmt=_DFMT))
    return h


def get_logger(name: str = "energimp") -> logging.Logger:
    """
    Retorna (ou reutiliza) o logger com o nome dado.
    Saídas: arquivo logs/energimp_report.log  +  console.
    """
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger
    logger.setLevel(logging.DEBUG)
    logger.addHandler(_build_handler_file())
    logger.addHandler(_build_handler_console())
    logger.propagate = False
    return logger


def log_execucao(logger: logging.Logger, etapa: str, detalhe: str = "") -> None:
    """Registra início de etapa no padrão >>> ETAPA | detalhe."""
    msg = f">>> {etapa}"
    if detalhe:
        msg += f" | {detalhe}"
    logger.info(msg)


def log_erro(logger: logging.Logger, etapa: str, exc: Exception) -> None:
    """Registra erro com traceback completo."""
    logger.error(f"FALHA em '{etapa}': {exc}", exc_info=True)
