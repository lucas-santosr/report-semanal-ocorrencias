Diagnostica e corrige problemas com o envio para o Microsoft Teams.

## Diagnóstico inicial

1. Verifique se `TEAMS_WEBHOOK_URL` está no `.env`:
   ```bash
   python -c "from config import TEAMS_WEBHOOK_URL; print(bool(TEAMS_WEBHOOK_URL))"
   ```

2. Teste o webhook isoladamente (sem rodar o pipeline completo):
   ```bash
   PYTHONIOENCODING=utf-8 python test_teams_webhook.py
   ```

3. Se o teste falhar com código HTTP, verifique:
   - **400 Bad Request** → problema no payload JSON (ver regras abaixo)
   - **401/403** → webhook expirado ou revogado → recriar no Teams
   - **429** → rate limit → aguardar alguns minutos

## Regras críticas do Adaptive Card v1.2 (Teams)

- `"separator"` é **propriedade** de um elemento, não um tipo: use `"separator": true` no próximo elemento.
- Cores válidas: `"Default"`, `"Dark"`, `"Light"`, `"Accent"` é **INVÁLIDO** — use `"Attention"`, `"Good"`, `"Warning"`.
- `"actions"` ficam **fora** do `"body"`, como chave separada dentro de `"content"`.
- Narrativas devem ser **completas** — nunca truncar com `[:500]` ou similar.

## Validar o payload gerado

Adicione temporariamente no `teams_sender.py` antes do `requests.post`:
```python
import json
print(json.dumps(payload, ensure_ascii=False, indent=2))
```

Cole o payload no [Adaptive Card Designer](https://adaptivecards.io/designer/) para validar visualmente.

## Após corrigir

Rode o pipeline completo para confirmar entrega:
```bash
PYTHONIOENCODING=utf-8 python main.py
```
