Revisa um módulo do pipeline antes de integrar mudanças.

## Checklist de revisão

Ao revisar qualquer arquivo do projeto, verifique:

### Segurança
- [ ] Nenhuma credencial hardcoded (senhas, tokens, chaves de API)
- [ ] Nenhuma URL de banco, SharePoint ou Teams hardcoded — tudo vem de `config.py`
- [ ] Nenhum `.env` referenciado diretamente no código

### Regras de domínio
- [ ] Fallback de classificação usa `"Desligamento"`, não `"Outro"`
- [ ] Prefixos de parques (`PEOL-`, `SE-`, `SU-`, `LT-`) removidos apenas na exibição
- [ ] HTML usa `inline_logo=False` (logo em base64)

### Qualidade de código
- [ ] Nenhuma refatoração além do solicitado
- [ ] Nenhuma flag CLI nova além das existentes
- [ ] Logs via `log_execucao` / `log_erro` do `logger.py`
- [ ] Sem `print` de dados sensíveis

### Adaptive Card (se alterou `teams_sender.py`)
- [ ] Sem `{"type": "Separator"}` como elemento
- [ ] Sem `"color": "Accent"`
- [ ] `"actions"` fora do `"body"`
- [ ] Narrativas não truncadas

### Teste
- [ ] Módulo pode ser testado com `--dry-run` antes de enviar
- [ ] Sem efeitos colaterais em modo dry-run
