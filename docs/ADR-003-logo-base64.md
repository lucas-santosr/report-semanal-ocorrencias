# ADR-003 – Logo sempre em base64 no HTML

**Data:** 2026-03
**Status:** Aceito

## Contexto

O HTML gerado é salvo em `dist/` e publicado no SharePoint. A logo da ENERGIMP precisa aparecer tanto no HTML aberto localmente quanto quando publicado online.

## Decisão

A logo é sempre embarcada como **data URI base64** no HTML (`inline_logo=False` no `report_builder.py` — o parâmetro controla se a logo vem de CID para e-mail ou base64 para arquivo).

`report_builder.py` lê `logo_energimp.png` e converte para base64 na geração do HTML.

## Consequências

**Positivo:**
- HTML é completamente portável — funciona em qualquer pasta, no SharePoint, por e-mail.
- Sem dependência de arquivo externo após a geração.

**Negativo / Trade-offs:**
- Aumenta o tamanho do HTML (~50–100 KB a mais dependendo da resolução da logo).
- Toda regeneração re-embarca a logo.

## Por que não CID (`inline_logo=True`)

CID (Content-ID) é a forma correta de embarcar imagens em **e-mails MIME multipart**. Como o envio de e-mail está desativado no pipeline atual, CID não se aplica. Quando o SMTP for reativado, o parâmetro `inline_logo=True` deverá ser passado apenas para o caminho de e-mail.
