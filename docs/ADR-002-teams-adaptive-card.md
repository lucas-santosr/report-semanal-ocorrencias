# ADR-002 – Notificação via Adaptive Card no Microsoft Teams

**Data:** 2026-03
**Status:** Aceito

## Contexto

A equipe acompanha os relatórios pelo Microsoft Teams. A alternativa mais simples seria uma mensagem de texto com link, mas o volume de eventos (potencialmente 10+) exige uma apresentação estruturada.

## Decisão

Usar **Adaptive Card v1.2** com um `Container` por evento, contendo: parque, tipo, Início, Término, Duração, Proteção e narrativa completa. Um botão de ação abre o HTML completo no SharePoint.

## Restrições descobertas em produção

- `{"type": "Separator"}` **não é um elemento válido** em v1.2. O separador é a propriedade `"separator": true` no elemento seguinte.
- `"color": "Accent"` é inválido em v1.2. Usar: `"Default"`, `"Dark"`, `"Light"`, `"Attention"`, `"Good"`, `"Warning"`.
- `"actions"` ficam **fora** do `"body"`, como chave separada dentro de `"content"`.
- Narrativas nunca devem ser truncadas no card — o usuário quer o texto completo da IA.

## Consequências

- Card estruturado melhora a leitura rápida pelo time de operação.
- Limite de tamanho do Teams pode ser atingido com muitos eventos + narrativas longas (monitorar).
- Validação visual pode ser feita no [Adaptive Card Designer](https://adaptivecards.io/designer/) antes de rodar o pipeline.
