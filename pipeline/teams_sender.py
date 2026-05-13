"""
╔══════════════════════════════════════════════════════════╗
║   ENERGIMP – Report Semanal de Pós Operação              ║
║   teams_sender.py – Envio via Microsoft Teams Webhook    ║
╚══════════════════════════════════════════════════════════╝
"""

import re
import json
import pandas as pd
import requests
from .config import TEAMS_WEBHOOK_URL, COMPANY_NAME, REPORT_TITLE
from .logger import get_logger

log = get_logger("teams_sender")


def _get_tipo(resumo: str) -> str:
    """
    Toda ocorrência do banco é COM DESLIGAMENTO.
    A única distinção relevante é Manutenção Corretiva.
    """
    if "MANUTEN" in resumo.upper():
        return "Manutenção"
    return "Desligamento"


def _fmt_dt(dt, fmt: str) -> str:
    try:
        return dt.strftime(fmt) if pd.notna(dt) else "–"
    except Exception:
        return "–"


def _fmt_duracao(dt_inicio, dt_termino) -> str:
    try:
        if pd.isna(dt_termino) or pd.isna(dt_inicio):
            return "Em aberto"
        mins = int((dt_termino - dt_inicio).total_seconds() // 60)
        return f"{mins}min" if mins < 60 else f"{mins // 60}h {mins % 60:02d}min"
    except Exception:
        return "–"


def _bloco_evento(ev: dict, primeiro: bool) -> dict:
    """Retorna um Container Adaptive Card para um único evento."""
    tipo      = _get_tipo(ev["resumo"])
    narrativa = ev.get("narrativa") or "Narrativa não disponível."

    dt_inicio  = _fmt_dt(ev.get("dt_inicio"),  "%d/%m/%Y %H:%M")
    dt_termino = _fmt_dt(ev.get("dt_termino"), "%d/%m/%Y %H:%M")
    duracao    = _fmt_duracao(ev.get("dt_inicio"), ev.get("dt_termino"))

    prot = ev.get("prot_short", "")
    prot_str = prot if prot and prot not in ("–", "NÃO ATUADA", "00", "N/A", "NÃO") else "Não atuada"

    causa_raw = (ev.get("causa") or "").strip()
    causa_txt = causa_raw if causa_raw else "Não informada"

    tipo_label = {
        "Desligamento": "⚡ Desligamento Automático",
        "Manutenção":   "🔧 Manutenção Corretiva",
    }[tipo]

    return {
        "type": "Container",
        "separator": not primeiro,
        "items": [
            {
                "type": "TextBlock",
                "text": f"{ev['num_fmt']}  |  {ev['instalacao_fmt']}",
                "weight": "Bolder",
                "size": "Medium",
                "color": "Accent",
                "wrap": True,
            },
            {
                "type": "TextBlock",
                "text": tipo_label,
                "isSubtle": True,
                "spacing": "None",
                "wrap": True,
            },
            {
                "type": "FactSet",
                "spacing": "Small",
                "facts": [
                    {"title": "Início",   "value": dt_inicio},
                    {"title": "Término",  "value": dt_termino},
                    {"title": "Duração",  "value": duracao},
                    {"title": "Proteção", "value": prot_str},
                    {"title": "Causa", "value": causa_txt},
                ],
            },
            {
                "type": "TextBlock",
                "text": narrativa,
                "wrap": True,
                "spacing": "Small",
            },
        ],
    }


def _bloco_grafico_si(chart_data: list[dict]) -> list[dict]:
    """Elementos Adaptive Card 1.5: título + Chart.HorizontalBar."""
    return [
        {
            "type": "TextBlock",
            "text": "SIs em aberto por complexidade e fase operacional",
            "weight": "Bolder",
            "size": "Medium",
            "separator": True,
            "wrap": True,
        },
        {
            "type": "TextBlock",
            "text": "Estados: Em Análise, Encaminhada, Em Execução",
            "isSubtle": True,
            "wrap": True,
            "spacing": "None",
        },
        {
            "type": "Chart.HorizontalBar",
            "title": "Quantidade de SIs",
            "displayMode": "PartToWhole",
            "color": "categoricalLightBlue",
            "data": chart_data,
        },
    ]


def _montar_card(
    eventos: list[dict],
    data_inicio,
    data_fim,
    html_url: str = "",
    chart_data: list[dict] | None = None,
) -> dict:
    """Monta o payload de Adaptive Card para o Teams Webhook."""
    periodo_str = f"{data_inicio.strftime('%d/%m/%Y')} a {data_fim.strftime('%d/%m/%Y')}"
    total       = len(eventos)

    parques = sorted(set(
        re.sub(r"^(PEOL|SE|SU|LT)-", "", e["instalacao"])
        for e in eventos if _get_tipo(e["resumo"]) == "Desligamento"
    ))
    parques_str = ", ".join(parques) if parques else "Nenhum"

    blocos_eventos = [_bloco_evento(ev, primeiro=(i == 0)) for i, ev in enumerate(eventos)]

    body = [
        {
            "type": "TextBlock",
            "text": f"Report Semanal de Ocorrências - Pós Operação | {COMPANY_NAME}",
            "weight": "Bolder",
            "size": "Large",
            "color": "Attention",
            "wrap": True,
        },
        {
            "type": "TextBlock",
            "text": f"Período: {periodo_str}",
            "isSubtle": True,
            "wrap": True,
        },
        {
            "type": "FactSet",
            "separator": True,
            "facts": [
                {"title": "Total de Ocorrências", "value": str(total)},
                {"title": "Parques Afetados",     "value": parques_str},
            ],
        },
        {
            "type": "TextBlock",
            "text": "Ocorrências do Período",
            "weight": "Bolder",
            "size": "Medium",
            "separator": True,
            "wrap": True,
        },
        *blocos_eventos,
    ]

    if chart_data:
        body.extend(_bloco_grafico_si(chart_data))

    actions = []
    if html_url:
        actions.append({
            "type": "Action.OpenUrl",
            "title": "📄 Acesse o Relatório Semanal de Ocorrências",
            "url": html_url,
        })

    card_version = "1.5" if chart_data else "1.2"
    content = {
        "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
        "type": "AdaptiveCard",
        "version": card_version,
        "body": body,
    }
    if actions:
        content["actions"] = actions

    return {
        "type": "message",
        "attachments": [
            {
                "contentType": "application/vnd.microsoft.card.adaptive",
                "contentUrl": None,
                "content": content,
            }
        ],
    }


def enviar_teams(
    eventos: list[dict],
    data_inicio,
    data_fim,
    html_url: str = "",
    chart_data: list[dict] | None = None,
) -> bool:
    """
    Envia o resumo semanal ao canal do Microsoft Teams via Incoming Webhook.
    html_url: URL do SharePoint (opcional — adiciona botão no card).
    chart_data: pontos {"x","y"} para Chart.HorizontalBar (Adaptive Card 1.5); vazio omite o gráfico.
    Retorna True em caso de sucesso, False caso contrário.
    """
    periodo_str = f"{data_inicio.strftime('%d/%m/%Y')} a {data_fim.strftime('%d/%m/%Y')}"
    print("📨 Enviando para o Microsoft Teams...")
    log.info(
        "Iniciando envio | periodo=%s | eventos=%d | url=%s | chart_pontos=%d",
        periodo_str,
        len(eventos),
        html_url or "sem link",
        len(chart_data) if chart_data else 0,
    )

    payload = _montar_card(
        eventos, data_inicio, data_fim, html_url=html_url, chart_data=chart_data
    )
    log.debug("Payload Teams:\n%s", json.dumps(payload, ensure_ascii=False, indent=2))

    try:
        resp = requests.post(TEAMS_WEBHOOK_URL, json=payload, timeout=15)
        log.debug("Teams HTTP response | status=%d | body=%s", resp.status_code, resp.text[:300])

        if resp.status_code == 200 and resp.text.strip() == "1":
            print("✅ Mensagem enviada ao Teams com sucesso!")
            log.info("Mensagem entregue ao Teams com sucesso")
            return True

        print(f"❌ Teams retornou status {resp.status_code}: {resp.text[:200]}")
        log.error("Falha no webhook | status=%d | body=%s", resp.status_code, resp.text[:300])
        return False

    except requests.exceptions.Timeout:
        print("❌ Timeout ao conectar ao webhook do Teams.")
        log.error("Timeout ao conectar ao webhook do Teams (>15s)")
        return False
    except requests.exceptions.RequestException as e:
        print(f"❌ Erro ao enviar para o Teams: {e}")
        log.error("RequestException ao enviar para o Teams: %s", e, exc_info=True)
        return False
