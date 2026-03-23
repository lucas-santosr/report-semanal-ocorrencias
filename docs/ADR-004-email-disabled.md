# ADR-004 – Envio de e-mail desativado temporariamente

**Data:** 2026-03
**Status:** Aceito (pendente reativação)

## Contexto

`email_sender.py` foi desenvolvido para enviar o HTML do relatório via SMTP (Office 365). O módulo está completo, mas o envio foi desativado no pipeline principal enquanto as configurações SMTP do tenant não estão finalizadas.

## Decisão

- `email_sender.py` é preservado no repositório sem modificações.
- `main.py` imprime `"Envio de e-mail desativado temporariamente."` e segue o pipeline.
- Um `TODO` explícito marca o ponto de reativação no `main.py`.

## Para reativar

1. Configurar no `.env`:
   ```
   SMTP_HOST=smtp.office365.com
   SMTP_PORT=587
   SMTP_USER=usuario@energimp.com.br
   SMTP_PASSWORD=senha_app_ou_oauth
   EMAIL_TO=destinatarios@energimp.com.br
   ```
2. Em `main.py`, substituir o bloco `# ── 4. E-mail (DESATIVADO)` pela chamada a `email_sender.enviar_email(...)`.
3. Passar `inline_logo=True` no `gerar_html_email` **somente** para o caminho de e-mail.

## Consequências

- Módulo mantido no repo evita retrabalho quando SMTP estiver disponível.
- Risco baixo: o código morto não é executado no pipeline atual.
