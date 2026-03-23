Executa o pipeline em modo dry-run e inspeciona o resultado.

## Passos

1. Rode o pipeline sem envios externos:
   ```bash
   PYTHONIOENCODING=utf-8 python main.py --dry-run
   ```

2. Identifique o arquivo HTML gerado (ex: `dist/report_energimp_YYYYMMDD_dN.html`) e abra no navegador.

3. Verifique no HTML:
   - Cabeçalho com período correto
   - Total de ocorrências no sumário
   - Cards de evento com Início, Término, Duração e Proteção
   - Narrativas completas (não truncadas)
   - Logo carregada (base64, não caminho relativo)

4. Verifique no console:
   - Número de eventos coletados faz sentido para o período
   - Cache da IA: hits, misses, novos
   - Nenhum `UnicodeEncodeError` (se houver, usar `PYTHONIOENCODING=utf-8`)

5. Teste também com fallback de regras:
   ```bash
   PYTHONIOENCODING=utf-8 python main.py --dry-run --no-ai
   ```

## Critérios de aprovação

- HTML abre sem erros no navegador
- Layout correto em todos os eventos
- Narrativas coerentes com os dados
- Sem stack traces no console
