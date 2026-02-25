"""
╔══════════════════════════════════════════════════════════╗
║   ENERGIMP – Report Semanal de Pós Operação              ║
║   report_builder.py – Gera HTML compatível com e-mail    ║
╚══════════════════════════════════════════════════════════╝

Layout baseado em <table> para máxima compatibilidade:
  ✔ Gmail  ✔ Outlook  ✔ Apple Mail  ✔ Yahoo Mail
"""

import re
import pandas as pd
from datetime import datetime
from config import COMPANY_NAME, REPORT_TITLE


# ──────────────────────────────────────────────────────────
# Paleta de cores por tipo de evento
# ──────────────────────────────────────────────────────────
TIPO_CONFIG = {
    "Desligamento": {
        "bg":     "#FFF8F0",
        "border": "#E65100",
        "badge":  "#E65100",
        "icon":   "⚡",
        "label":  "Desligamento Automático",
    },
    "Manutenção": {
        "bg":     "#F1F8E9",
        "border": "#2E7D32",
        "badge":  "#2E7D32",
        "icon":   "🔧",
        "label":  "Manutenção Corretiva",
    },
    "Outro": {
        "bg":     "#EEF2FF",
        "border": "#3949AB",
        "badge":  "#3949AB",
        "icon":   "📋",
        "label":  "Ocorrência",
    },
}

PROTECAO_CORES = {
    "51N": "#C62828", "51Q": "#AD1457", "50Q": "#6A1B9A",
    "50N": "#1565C0", "50":  "#E65100", "51":  "#BF360C",
    "51G": "#558B2F", "00":  "#546E7A", "NÃO": "#546E7A",
}


def _get_tipo(resumo: str) -> str:
    r = resumo.upper()
    if "DESLIGAMENTO" in r:
        return "Desligamento"
    if "MANUTEN" in r:
        return "Manutenção"
    return "Outro"


def _fmt_duracao(dt_inicio, dt_termino) -> str:
    if pd.isna(dt_termino) or pd.isna(dt_inicio):
        return "Em aberto"
    mins = int((dt_termino - dt_inicio).total_seconds() // 60)
    return f"{mins}min" if mins < 60 else f"{mins//60}h{mins%60:02d}min"


def _prot_cor(prot_short: str) -> str:
    for k, c in PROTECAO_CORES.items():
        if prot_short.startswith(k):
            return c
    return "#546E7A"


# ──────────────────────────────────────────────────────────
# BUILDER PRINCIPAL
# ──────────────────────────────────────────────────────────

def gerar_html_email(eventos: list[dict], data_inicio, data_fim, inline_logo: bool = True) -> str:
    """
    Retorna string HTML completa pronta para ser enviada
    como corpo de e-mail (HTML compatível com Outlook/Gmail).
    """
    periodo_str  = f"{data_inicio.strftime('%d/%m/%Y')} a {data_fim.strftime('%d/%m/%Y')}"
    gerado_em    = datetime.now().strftime("%d/%m/%Y às %H:%M")
    logo_src     = "cid:logo_energimp" if inline_logo else "logo_energimp.png"

    total     = len(eventos)
    n_deslig  = sum(1 for e in eventos if _get_tipo(e["resumo"]) == "Desligamento")
    n_manut   = sum(1 for e in eventos if _get_tipo(e["resumo"]) == "Manutenção")
    n_outros  = total - n_deslig - n_manut

    parques = sorted(set(
        re.sub(r"^(PEOL|SE|SU|LT)-", "", e["instalacao"])
        for e in eventos if _get_tipo(e["resumo"]) == "Desligamento"
    ))

    # ── Blocos de eventos ──────────────────────────────
    blocos_html = ""
    for ev in eventos:
        blocos_html += _bloco_evento(ev)

    # ── Tags de parques ────────────────────────────────
    parques_tags = "".join(
        f'<span style="display:inline-block;background:#1a3c5e;color:#fff;'
        f'font-size:11px;font-weight:700;padding:3px 10px;border-radius:20px;'
        f'margin:2px 3px;letter-spacing:.5px;">{p}</span>'
        for p in parques
    ) or '<span style="color:#718096;">Nenhum</span>'

    outros_cell = ""
    if n_outros > 0:
        outros_cell = f"""
        <td width="25%" style="padding:0 6px;text-align:center;">
          <div style="background:#EEF2FF;border:1px solid #C5CAE9;border-radius:10px;padding:12px 8px;">
            <div style="font-size:28px;font-weight:800;color:#3949AB;line-height:1;">{n_outros}</div>
            <div style="font-size:10px;color:#718096;text-transform:uppercase;margin-top:3px;">Outros</div>
          </div>
        </td>"""

    # ── HTML COMPLETO ──────────────────────────────────
    html = f"""<!DOCTYPE html>
<html lang="pt-BR" xmlns="http://www.w3.org/1999/xhtml">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta http-equiv="X-UA-Compatible" content="IE=edge">
  <title>{REPORT_TITLE} – {COMPANY_NAME}</title>
  <!--[if mso]>
  <noscript><xml><o:OfficeDocumentSettings>
    <o:PixelsPerInch>96</o:PixelsPerInch>
  </o:OfficeDocumentSettings></xml></noscript>
  <![endif]-->
  <style type="text/css">
    body, table, td, p, a {{ -webkit-text-size-adjust:100%; -ms-text-size-adjust:100%; }}
    table, td {{ mso-table-lspace:0pt; mso-table-rspace:0pt; }}
    img {{ -ms-interpolation-mode:bicubic; border:0; }}
    @media only screen and (max-width:620px) {{
      .container {{ width:100% !important; }}
      .stat-cell  {{ display:block !important; width:48% !important; margin:4px 1% !important; }}
      .event-meta {{ display:block !important; }}
    }}
  </style>
</head>
<body style="margin:0;padding:0;background:#F0F4F8;font-family:'Segoe UI',Helvetica,Arial,sans-serif;">

<!-- pré-cabeçalho invisível -->
<div style="display:none;max-height:0;overflow:hidden;color:#F0F4F8;">
  {REPORT_TITLE} | {COMPANY_NAME} | {periodo_str} | {total} ocorrências
</div>

<!-- Wrapper externo -->
<table width="100%" cellpadding="0" cellspacing="0" border="0"
       style="background:#F0F4F8;padding:24px 0;">
  <tr><td align="center">

    <!-- Container principal 680px -->
    <table class="container" width="680" cellpadding="0" cellspacing="0" border="0"
           style="max-width:680px;width:100%;">


      <!-- ════ CABEÇALHO ════ -->
      <tr>
        <td style="background:linear-gradient(135deg,#1a3c5e 0%,#0d2640 100%);
                   border-radius:14px 14px 0 0;padding:32px 36px 24px;position:relative;">
          <table width="100%" cellpadding="0" cellspacing="0" border="0">
            <tr>
              <!-- Logo -->
              <td valign="middle">
                <img src="{logo_src}"
                     alt="{COMPANY_NAME}"
                     style="display:block;height:40px;">
              </td>
              <!-- Título + Período -->
              <td align="right" valign="middle">
                <div style="font-size:12px;color:rgba(255,255,255,.8);font-weight:600;">
                  {REPORT_TITLE}</div>
                <div style="font-size:19px;font-weight:800;color:#ffffff;margin:4px 0;">
                  📅 {periodo_str}</div>
                <div style="font-size:10px;color:rgba(255,255,255,.5);">
                  Gerado em {gerado_em}</div>
              </td>
            </tr>
          </table>
          <!-- barra verde decorativa -->
          <div style="height:3px;background:#00a651;border-radius:2px;
                      width:100px;margin-top:18px;"></div>
        </td>
      </tr>


      <!-- ════ SUMÁRIO ESTATÍSTICO ════ -->
      <tr>
        <td style="background:#ffffff;padding:20px 36px;
                   border-left:1px solid #dce3ed;border-right:1px solid #dce3ed;">
          <table width="100%" cellpadding="0" cellspacing="0" border="0">
            <tr>
              <!-- Total -->
              <td class="stat-cell" width="25%" style="padding:0 6px;text-align:center;">
                <div style="background:#EBF4FF;border:1px solid #BFD5F0;
                            border-radius:10px;padding:12px 8px;">
                  <div style="font-size:28px;font-weight:800;color:#1a3c5e;line-height:1;">{total}</div>
                  <div style="font-size:10px;color:#718096;text-transform:uppercase;margin-top:3px;">
                    Total Ocorrências</div>
                </div>
              </td>
              <!-- Desligamentos -->
              <td class="stat-cell" width="25%" style="padding:0 6px;text-align:center;">
                <div style="background:#FFF3E0;border:1px solid #FFCC80;
                            border-radius:10px;padding:12px 8px;">
                  <div style="font-size:28px;font-weight:800;color:#E65100;line-height:1;">{n_deslig}</div>
                  <div style="font-size:10px;color:#718096;text-transform:uppercase;margin-top:3px;">
                    Desligamentos</div>
                </div>
              </td>
              {outros_cell if n_outros > 0 else ""}
            </tr>
          </table>
          <!-- Parques afetados -->
          <div style="margin-top:16px;padding-top:14px;border-top:1px solid #EEF2F7;">
            <div style="font-size:10px;color:#718096;text-transform:uppercase;
                        letter-spacing:.5px;margin-bottom:6px;">
              Parques com desligamentos</div>
            {parques_tags}
          </div>
        </td>
      </tr>


      <!-- ════ TÍTULO SEÇÃO EVENTOS ════ -->
      <tr>
        <td style="background:#f8fafc;padding:16px 36px 8px;
                   border-left:1px solid #dce3ed;border-right:1px solid #dce3ed;
                   border-top:2px solid #00a651;">
          <table cellpadding="0" cellspacing="0" border="0">
            <tr>
              <td style="width:4px;background:#00a651;border-radius:2px;">&nbsp;</td>
              <td style="padding-left:10px;font-size:14px;font-weight:700;
                         color:#1a3c5e;">Ocorrências do Período</td>
            </tr>
          </table>
        </td>
      </tr>


      <!-- ════ EVENTOS ════ -->
      <tr>
        <td style="background:#f8fafc;padding:8px 36px 24px;
                   border-left:1px solid #dce3ed;border-right:1px solid #dce3ed;">
          {blocos_html}
        </td>
      </tr>


      <!-- ════ RODAPÉ ════ -->
      <tr>
        <td style="background:#1a3c5e;padding:18px 36px;
                   border-radius:0 0 14px 14px;text-align:center;">
          <div style="font-size:12px;color:rgba(255,255,255,.85);font-weight:700;
                      letter-spacing:1px;">{COMPANY_NAME}</div>
          <div style="font-size:10px;color:rgba(255,255,255,.55);margin-top:4px;
                      line-height:1.8;">
            {REPORT_TITLE} &nbsp;|&nbsp; {periodo_str}<br>
            Este relatório é gerado automaticamente a partir do banco de dados do EQM - Equipment.<br>
            <em>Documento de uso interno.</em>
          </div>
        </td>
      </tr>

    </table><!-- /container -->
  </td></tr>
</table><!-- /wrapper -->

</body>
</html>"""

    return html


# ──────────────────────────────────────────────────────────
# Bloco HTML de um evento individual
# ──────────────────────────────────────────────────────────

def _bloco_evento(ev: dict) -> str:
    tipo   = _get_tipo(ev["resumo"])
    cfg    = TIPO_CONFIG.get(tipo, TIPO_CONFIG["Outro"])
    duracao = _fmt_duracao(ev["dt_inicio"], ev["dt_termino"])
    prot_cor = _prot_cor(ev["prot_short"])

    h_inicio  = ev["dt_inicio"].strftime("%d/%m %Hh%M")  if pd.notna(ev["dt_inicio"])  else "–"
    h_termino = ev["dt_termino"].strftime("%Hh%M")        if pd.notna(ev["dt_termino"]) else "–"

    # Badge de proteção
    prot_badge = ""
    if ev["prot_short"] not in ("–", "NÃO ATUADA", "00", "N/A", "NÃO"):
        prot_badge = (
            f'<span style="display:inline-block;background:{prot_cor};color:#fff;'
            f'font-size:10px;font-weight:800;padding:2px 9px;border-radius:20px;'
            f'letter-spacing:.5px;white-space:nowrap;">{ev["prot_short"]}</span>'
        )

    # Duração formatada
    dur_color = "#E65100" if tipo == "Desligamento" else "#2E7D32"
    dur_badge = (
        f'<span style="font-size:11px;font-weight:700;color:{dur_color};">'
        f'⏱ {duracao}</span>'
    )

    # Timeline HTML (todos os registros)
    tl_rows = ""
    for entry in ev["timeline"]:
        # suporta dict (db_connector) e tuple (generate_report legacy)
        if isinstance(entry, dict):
            dt     = entry.get("data_hora")
            hora   = dt.strftime("%H:%M") if pd.notna(dt) else "–"
            desc   = entry["desc_fato"]
            texto  = entry["texto"]
        else:  # tuple: (datetime, texto, desc_fato)
            dt     = entry[0]
            hora   = dt.strftime("%H:%M") if pd.notna(dt) else "–"
            texto  = str(entry[1]) if len(entry) > 1 else ""
            desc   = str(entry[2]) if len(entry) > 2 else ""
        texto   = texto.replace("\n", "<br>")
        # Remove prefixo INÍCIO/TÉRMINO do texto
        texto   = re.sub(r"^(INÍCIO|TÉRMINO)\s*[-–]\s*", "", texto).strip()

        if desc == "INÍCIO":
            dot_color = "#E65100"
            badge_html = ('<span style="background:#FFEBE5;color:#BF360C;font-size:9px;'
                          'font-weight:800;padding:1px 6px;border-radius:10px;'
                          'margin-right:4px;letter-spacing:.5px;">INÍCIO</span>')
        elif desc == "TÉRMINO":
            dot_color = "#2E7D32"
            badge_html = ('<span style="background:#E8F5E9;color:#1B5E20;font-size:9px;'
                          'font-weight:800;padding:1px 6px;border-radius:10px;'
                          'margin-right:4px;letter-spacing:.5px;">TÉRMINO</span>')
        else:
            dot_color = "#CBD5E0"
            badge_html = ""

        tl_rows += f"""
        <tr>
          <td valign="top" style="width:38px;padding:5px 6px 5px 0;
              text-align:right;font-size:10px;font-weight:700;color:#A0AEC0;
              white-space:nowrap;">{hora}</td>
          <td valign="top" style="width:10px;padding-top:8px;">
            <div style="width:8px;height:8px;background:{dot_color};
                        border-radius:50%;"></div>
          </td>
          <td style="padding:5px 0 5px 8px;font-size:11.5px;color:#4A5568;
                     border-left:2px solid #EDF2F7;line-height:1.6;">
            {badge_html}{texto}
          </td>
        </tr>"""

    return f"""
    <!-- EVENTO {ev['num_fmt']} -->
    <table width="100%" cellpadding="0" cellspacing="0" border="0"
           style="background:#ffffff;border-left:4px solid {cfg['border']};
                  border-radius:8px;margin-bottom:14px;
                  box-shadow:0 1px 4px rgba(0,0,0,.08);">

      <!-- Cabeçalho do card -->
      <tr>
        <td style="background:{cfg['bg']};padding:12px 16px;
                   border-radius:6px 6px 0 0;">
          <table width="100%" cellpadding="0" cellspacing="0" border="0">
            <tr>
              <!-- Ícone + Número + Instalação -->
              <td valign="middle">
                <table cellpadding="0" cellspacing="0" border="0">
                  <tr>
                    <td style="font-size:20px;padding-right:10px;">{cfg['icon']}</td>
                    <td valign="middle">
                      <div style="font-size:17px;font-weight:800;color:#1a3c5e;
                                  line-height:1.1;">{ev['num_fmt']}</div>
                      <div style="font-size:10px;color:#718096;font-weight:600;
                                  text-transform:uppercase;letter-spacing:.5px;
                                  margin-top:1px;">{ev['instalacao_fmt']}</div>
                    </td>
                  </tr>
                </table>
              </td>
              <!-- Tempo + Proteção -->
              <td align="right" valign="middle">
                <div style="font-size:12px;font-weight:600;color:#4A5568;
                            margin-bottom:4px;">{h_inicio} → {h_termino}</div>
                <table cellpadding="0" cellspacing="0" border="0"
                       style="float:right;">
                  <tr>
                    <td style="padding-right:6px;">{dur_badge}</td>
                    <td>{prot_badge}</td>
                  </tr>
                </table>
              </td>
            </tr>
          </table>
        </td>
      </tr>

      <!-- Narrativa IA -->
      <tr>
        <td style="padding:12px 16px 8px;">
          <table width="100%" cellpadding="0" cellspacing="0" border="0">
            <tr>
              <td valign="top" style="width:16px;font-size:14px;
                  color:{cfg['border']};padding-right:6px;padding-top:2px;">➡</td>
              <td style="font-size:13px;color:#2D3748;line-height:1.75;">
                {ev['narrativa'] or '<em style="color:#A0AEC0;">Narrativa não disponível.</em>'}
              </td>
            </tr>
          </table>
        </td>
      </tr>

      <!-- Timeline expansível -->
      <tr>
        <td style="padding:0 16px 14px;">
          <details style="cursor:pointer;">
            <summary style="font-size:11px;font-weight:600;color:{cfg['border']};
                            cursor:pointer;list-style:none;padding:4px 0;">
              📋 Ver registro completo ({len(ev['timeline'])} entradas)
            </summary>
            <div style="margin-top:8px;padding:10px;background:#F7FAFC;
                        border-radius:6px;border:1px solid #EDF2F7;">
              <table width="100%" cellpadding="0" cellspacing="0" border="0">
                {tl_rows}
              </table>
            </div>
          </details>
        </td>
      </tr>

    </table>"""
