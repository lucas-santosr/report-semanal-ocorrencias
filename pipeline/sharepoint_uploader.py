"""
╔══════════════════════════════════════════════════════════╗
║   ENERGIMP – Report Semanal de Pós Operação              ║
║   sharepoint_uploader.py – Upload via Microsoft Graph    ║
╚══════════════════════════════════════════════════════════╝

Requer app registration no Azure AD (Entra ID) com permissão:
  Sites.ReadWrite.All  (Application, não Delegated)
"""

import os
from urllib.parse import urlparse

import requests

from .config import (
    MS_TENANT_ID, MS_CLIENT_ID, MS_CLIENT_SECRET,
    SHAREPOINT_SITE, SHAREPOINT_FOLDER_PATH,
)
from .logger import get_logger

log = get_logger("sharepoint")

_GRAPH         = "https://graph.microsoft.com/v1.0"
_site_id_cache = ""


def _get_token() -> str:
    """Obtém access token via OAuth2 client credentials."""
    url  = f"https://login.microsoftonline.com/{MS_TENANT_ID}/oauth2/v2.0/token"
    resp = requests.post(url, data={
        "grant_type":    "client_credentials",
        "client_id":     MS_CLIENT_ID,
        "client_secret": MS_CLIENT_SECRET,
        "scope":         "https://graph.microsoft.com/.default",
    }, timeout=30)
    resp.raise_for_status()
    return resp.json()["access_token"]


def _get_site_id(token: str) -> str:
    """Resolve o site_id do SharePoint a partir de SHAREPOINT_SITE."""
    global _site_id_cache
    if _site_id_cache:
        return _site_id_cache

    parsed   = urlparse(SHAREPOINT_SITE)
    hostname = parsed.hostname
    path     = parsed.path

    resp = requests.get(
        f"{_GRAPH}/sites/{hostname}:{path}",
        headers={"Authorization": f"Bearer {token}"},
        timeout=30,
    )
    resp.raise_for_status()
    _site_id_cache = resp.json()["id"]
    log.debug("SharePoint site_id resolvido: %s", _site_id_cache)
    return _site_id_cache


def fazer_upload(local_path: str) -> str:
    """
    Faz upload do arquivo HTML para o SharePoint e retorna
    um link de visualização acessível a toda a organização.

    Retorna a URL de compartilhamento, ou string vazia em caso de falha.
    """
    if not all([MS_TENANT_ID, MS_CLIENT_ID, MS_CLIENT_SECRET,
                SHAREPOINT_SITE, SHAREPOINT_FOLDER_PATH]):
        log.warning("Credenciais do SharePoint incompletas – upload ignorado.")
        print("⚠️  Credenciais do SharePoint não configuradas (ver config). Upload ignorado.")
        return ""

    filename = os.path.basename(local_path)
    print(f"☁️  Enviando '{filename}' ao SharePoint...")
    log.info("Upload iniciado | arquivo=%s | destino=%s", filename, SHAREPOINT_FOLDER_PATH)

    try:
        token   = _get_token()
        site_id = _get_site_id(token)
        headers = {"Authorization": f"Bearer {token}"}

        folder     = SHAREPOINT_FOLDER_PATH.strip("/")
        upload_url = f"{_GRAPH}/sites/{site_id}/drive/root:/{folder}/{filename}:/content"

        with open(local_path, "rb") as f:
            content = f.read()

        up_resp = requests.put(
            upload_url,
            headers={**headers, "Content-Type": "text/html; charset=utf-8"},
            data=content,
            timeout=120,
        )
        up_resp.raise_for_status()
        item_id = up_resp.json()["id"]
        log.info("Upload concluído | item_id=%s | webUrl=%s", item_id, up_resp.json().get("webUrl", ""))

        lk_resp = requests.post(
            f"{_GRAPH}/sites/{site_id}/drive/items/{item_id}/createLink",
            headers={**headers, "Content-Type": "application/json"},
            json={"type": "view", "scope": "organization"},
            timeout=30,
        )
        lk_resp.raise_for_status()
        share_url = lk_resp.json()["link"]["webUrl"]
        log.info("Link organizacional gerado | url=%s", share_url)
        print(f"✅ SharePoint OK! Link: {share_url}")
        return share_url

    except requests.exceptions.HTTPError as e:
        body = e.response.text[:400] if e.response is not None else ""
        log.error("HTTPError no upload ao SharePoint: %s | body=%s", e, body, exc_info=True)
        print(f"❌ Erro HTTP ao enviar ao SharePoint: {e}\n   {body}")
    except requests.exceptions.RequestException as e:
        log.error("RequestException no upload ao SharePoint: %s", e, exc_info=True)
        print(f"❌ Erro de rede ao enviar ao SharePoint: {e}")
    except Exception as e:
        log.error("Erro inesperado no upload ao SharePoint: %s", e, exc_info=True)
        print(f"❌ Erro inesperado ao enviar ao SharePoint: {e}")

    return ""
