"""
Teste mínimo para validar Incoming Webhook do Microsoft Teams.

Uso:
  python tools/test_webhook.py
  python tools/test_webhook.py --url "https://..."
  python tools/test_webhook.py --timeout 20
"""

from __future__ import annotations

import argparse
import datetime as dt
import os
import sys

# Garante que o pacote pipeline é importável a partir de tools/
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import requests

try:
    from pipeline.config import TEAMS_WEBHOOK_URL as CONFIG_WEBHOOK_URL
except Exception:
    CONFIG_WEBHOOK_URL = ""


def _resolver_url(url_cli: str | None) -> str:
    if url_cli:
        return url_cli.strip()
    if CONFIG_WEBHOOK_URL:
        return CONFIG_WEBHOOK_URL.strip()
    return os.getenv("TEAMS_WEBHOOK_URL", "").strip()


def main() -> int:
    parser = argparse.ArgumentParser(description="Teste mínimo do webhook do Teams")
    parser.add_argument("--url",     default=None, help="URL do webhook (opcional)")
    parser.add_argument("--timeout", type=int, default=15, help="Timeout em segundos")
    args = parser.parse_args()

    webhook_url = _resolver_url(args.url)
    if not webhook_url:
        print("ERRO: TEAMS_WEBHOOK_URL não encontrada (config/.env/--url).")
        return 1

    payload = {
        "text": f"Teste webhook ENERGIMP | {dt.datetime.now().strftime('%d/%m/%Y %H:%M:%S')}"
    }

    print("Enviando teste mínimo para o Teams...")
    try:
        resp = requests.post(webhook_url, json=payload, timeout=args.timeout)
    except requests.exceptions.Timeout:
        print(f"FALHA: timeout após {args.timeout}s.")
        return 1
    except requests.exceptions.RequestException as exc:
        print(f"FALHA: erro de requisição: {exc}")
        return 1

    body = (resp.text or "").strip()
    print(f"HTTP status: {resp.status_code}")
    print(f"Body: {body[:500]}")

    if resp.status_code == 200 and body == "1":
        print("SUCESSO: webhook aceitou a mensagem.")
        return 0

    if "403" in body:
        print("DICA: o endpoint interno do Teams retornou 403 (permissão/bloqueio de webhook).")

    print("FALHA: webhook não confirmou entrega.")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
