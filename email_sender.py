"""
╔══════════════════════════════════════════════════════════╗
║   ENERGIMP – Report Semanal de Pós Operação              ║
║   email_sender.py – Envio via SMTP (HTML no corpo)       ║
╚══════════════════════════════════════════════════════════╝
"""

import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text      import MIMEText
from email.mime.image     import MIMEImage
from datetime             import datetime
from config import (
    SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD,
    EMAIL_FROM, EMAIL_TO, EMAIL_CC, COMPANY_NAME, REPORT_TITLE
)


def montar_email(html_body: str, data_inicio, data_fim) -> MIMEMultipart:
    """
    Monta o objeto MIMEMultipart com:
      • Parte plain-text  (fallback para clientes sem HTML)
      • Parte HTML        (corpo visual principal)
    """
    periodo_str = (f"{data_inicio.strftime('%d/%m/%Y')} "
                   f"a {data_fim.strftime('%d/%m/%Y')}")
    assunto = (
        f"⚡ {REPORT_TITLE} – {COMPANY_NAME} "
        f"| {periodo_str}"
    )

    msg = MIMEMultipart("alternative")   # "alternative" = plain + html
    msg["Subject"] = assunto
    msg["From"]    = EMAIL_FROM
    msg["To"]      = ", ".join(EMAIL_TO)
    if EMAIL_CC:
        msg["Cc"] = ", ".join(EMAIL_CC)

    # ── Parte 1: Plain text (fallback) ──────────────────
    plain_text = (
        f"{REPORT_TITLE} – {COMPANY_NAME}\n"
        f"Período: {periodo_str}\n\n"
        f"Este relatório contém formatação HTML.\n"
        f"Abra em um cliente de e-mail com suporte a HTML para visualizar corretamente.\n\n"
        f"Gerado automaticamente pelo sistema COG em "
        f"{datetime.now().strftime('%d/%m/%Y às %H:%M')}."
    )
    msg.attach(MIMEText(plain_text, "plain", "utf-8"))

    # ── Parte 2: HTML (visual principal) ────────────────
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    # ── Logo inline (cid:logo_energimp) ─────────────────
    logo_path = os.path.join(os.path.dirname(__file__), "logo_energimp.png")
    if os.path.exists(logo_path):
        try:
            with open(logo_path, "rb") as f:
                img = MIMEImage(f.read())
            img.add_header("Content-ID", "<logo_energimp>")
            img.add_header("Content-Disposition", "inline", filename="logo_energimp.png")
            msg.attach(img)
        except Exception as e:
            # Falha ao anexar logo não deve impedir envio do e-mail
            print(f"⚠️ Não foi possível anexar o logo inline: {e}")
    else:
        print(f"⚠️ Arquivo de logo não encontrado em: {logo_path}")

    return msg


def enviar_email(msg: MIMEMultipart, usar_ssl: bool = False):
    """
    Envia o e-mail.
      usar_ssl=False  → porta 587 com STARTTLS  (padrão Gmail/Outlook)
      usar_ssl=True   → porta 465 com SSL direto
    """
    destinatarios = EMAIL_TO + EMAIL_CC
    print(f"📧 Enviando para: {', '.join(destinatarios)}")
    print(f"   Host: {SMTP_HOST}:{SMTP_PORT}  |  TLS: {not usar_ssl}")

    try:
        if usar_ssl:
            import ssl
            ctx = ssl.create_default_context()
            with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, context=ctx) as server:
                server.login(SMTP_USER, SMTP_PASSWORD)
                server.sendmail(EMAIL_FROM, destinatarios, msg.as_string())
        else:
            with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
                server.ehlo()
                server.starttls()
                server.ehlo()
                server.login(SMTP_USER, SMTP_PASSWORD)
                server.sendmail(EMAIL_FROM, destinatarios, msg.as_string())

        print("✅ E-mail enviado com sucesso!")

    except smtplib.SMTPAuthenticationError:
        print("❌ Erro de autenticação. Verifique SMTP_USER e SMTP_PASSWORD no config.py.")
        raise
    except smtplib.SMTPException as e:
        print(f"❌ Erro SMTP: {e}")
        raise
    except Exception as e:
        print(f"❌ Erro inesperado: {e}")
        raise
