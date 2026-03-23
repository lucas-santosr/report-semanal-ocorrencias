Diagnostica problemas com o upload para o SharePoint via Microsoft Graph.

## Pré-requisitos no .env

```bash
MS_TENANT_ID=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
MS_CLIENT_ID=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
MS_CLIENT_SECRET=seu_client_secret
SHAREPOINT_SITE=https://energimpsa.sharepoint.com/sites/PlanejamentodaOperao
SHAREPOINT_FOLDER_PATH=01 - Operação/1.1 COG - Centro de Operação da Geração/1.3 Pós operação/report semanal operação
```

## Diagnóstico por código de erro

| Código | Causa | Solução |
|---|---|---|
| 401 | Token inválido ou credenciais erradas | Verificar `MS_CLIENT_ID` / `MS_CLIENT_SECRET` |
| 403 | Permissão insuficiente | Garantir `Sites.ReadWrite.All` com admin consent no Azure AD |
| 404 | Site ou pasta não encontrada | Revisar `SHAREPOINT_SITE` e `SHAREPOINT_FOLDER_PATH` |
| 409 Conflict | Arquivo já existe | Normal — o uploader deve usar `PUT` para sobrescrever |

## Verificar token OAuth2 manualmente

```python
import requests, os
from dotenv import load_dotenv
load_dotenv()

url = f"https://login.microsoftonline.com/{os.getenv('MS_TENANT_ID')}/oauth2/v2.0/token"
r = requests.post(url, data={
    "grant_type": "client_credentials",
    "client_id": os.getenv("MS_CLIENT_ID"),
    "client_secret": os.getenv("MS_CLIENT_SECRET"),
    "scope": "https://graph.microsoft.com/.default"
})
print(r.status_code, r.json().get("token_type"), "expires_in:", r.json().get("expires_in"))
```

## Teste isolado do upload

```bash
PYTHONIOENCODING=utf-8 python sharepoint_uploader.py
```

## Fluxo esperado no console (sucesso)

```
☁️  Enviando 'report_energimp_YYYYMMDD_dN.html' ao SharePoint...
✅ SharePoint OK! Link: https://energimpsa.sharepoint.com/...
```
