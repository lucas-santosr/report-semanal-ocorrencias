# ADR-001 – Arquitetura modular do pipeline

**Data:** 2026-03
**Status:** Aceito

## Contexto

O Report Semanal de Pós Operação precisava ser automatizado: coletar dados do banco, gerar narrativas e distribuir para múltiplos canais (e-mail, Teams, SharePoint). A primeira versão usava planilhas Excel como fonte intermediária.

## Decisão

Pipeline Python modular com um orquestrador central (`main.py`) que delega cada etapa a um módulo especializado. Configuração 100% via variáveis de ambiente (`config.py` + `.env`).

## Consequências

**Positivo:**
- Cada módulo pode ser testado isoladamente.
- Adicionar um novo canal de distribuição não altera o núcleo do pipeline.
- `--dry-run` permite validar HTML localmente sem nenhum efeito colateral externo.

**Negativo / Trade-offs:**
- `main.py` cresce com cada novo passo — precisa de disciplina para não virar "God Object".
- Dependência do PostgreSQL online para qualquer execução real (sem mock local).

## Alternativas descartadas

- **Airflow / Prefect:** over-engineering para um pipeline semanal de baixo volume.
- **Excel como fonte:** eliminado — dado que o banco já tem tudo que é necessário com mais fidelidade.
- **Monolito (tudo em main.py):** inviabilizaria debug e reuso de módulos.
