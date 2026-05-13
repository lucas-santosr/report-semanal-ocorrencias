"""
╔══════════════════════════════════════════════════════════════╗
║   ENERGIMP – Report Semanal de Pós Operação                  ║
║   main.py – Pipeline principal (orquestrador)                ║
║                                                              ║
║   USO:                                                       ║
║     python main.py              → execução normal            ║
║     python main.py --dry-run    → gera HTML mas NÃO envia    ║
║     python main.py --no-ai      → narrativa por regras       ║
╚══════════════════════════════════════════════════════════════╝
"""

import sys
import os
import argparse
from datetime import datetime

from pipeline.logger import get_logger, log_execucao, log_erro

log = get_logger("main")


def parse_args():
    p = argparse.ArgumentParser(description="ENERGIMP – Report Semanal de Pós Operação")
    p.add_argument("--dry-run",   action="store_true",
                   help="Gera HTML e salva em arquivo, mas NÃO envia ao Teams.")
    p.add_argument("--save-html", default=None,
                   help="Caminho para salvar o HTML gerado (opcional).")
    p.add_argument("--no-ai",     action="store_true",
                   help="Desativa IA e usa narrativa baseada em regras.")
    return p.parse_args()


def _banner():
    now = datetime.now().strftime("%d/%m/%Y %H:%M")
    print("=" * 60)
    print("  ENERGIMP – Report Semanal de Pós Operação")
    print(f"  Executado em: {now}")
    print("=" * 60)


def run():
    _banner()
    args = parse_args()
    log.info("=" * 50)
    log.info("Pipeline iniciado | dry_run=%s | no_ai=%s", args.dry_run, args.no_ai)

    # ── 1. Coletar dados ───────────────────────────────────
    try:
        log_execucao(log, "COLETA", "conectando ao PostgreSQL")
        print("\n🗄️  Fonte: Banco de dados PostgreSQL")
        from pipeline.db_connector import buscar_eventos, agrupar_eventos, calcular_janela_semanal
        data_inicio, data_fim = calcular_janela_semanal()
        df     = buscar_eventos(data_inicio, data_fim)
        eventos = agrupar_eventos(df)
        log.info("Coleta concluída | periodo=%s → %s | eventos=%d",
                 data_inicio, data_fim, len(eventos))
    except Exception as e:
        log_erro(log, "COLETA", e)
        print(f"❌ Falha na coleta de dados: {e}")
        sys.exit(1)

    if not eventos:
        log.warning("Nenhum evento encontrado para o período. Encerrando.")
        print("⚠️  Nenhum evento encontrado para o período. Encerrando.")
        sys.exit(0)

    print(f"\n📊 {len(eventos)} eventos | {data_inicio} → {data_fim}\n")

    # ── 2. Gerar narrativas via IA ─────────────────────────
    if args.no_ai:
        log_execucao(log, "IA", "desativada – usando fallback por regras")
        print("🔇 IA desativada – usando narrativa por regras (fallback).")
        from pipeline.ai_generator import _narrativa_fallback
        for ev in eventos:
            ev["narrativa"] = _narrativa_fallback(ev)
    else:
        log_execucao(log, "IA", "gerando narrativas")
        print("🤖 Gerando narrativas com IA...")
        try:
            from pipeline.ai_generator import AIGenerator
            gen    = AIGenerator()
            eventos = gen.gerar_todos(eventos, delay=0.5)
            log.info("Narrativas geradas com sucesso | total=%d", len(eventos))
        except Exception as e:
            log_erro(log, "IA", e)
            print(f"⚠️  IA falhou ({e}). Usando narrativa por regras.")
            from pipeline.ai_generator import _narrativa_fallback
            for ev in eventos:
                ev["narrativa"] = _narrativa_fallback(ev)

    # ── 3. Gerar HTML ──────────────────────────────────────
    try:
        log_execucao(log, "HTML", "gerando relatório")
        print("\n🎨 Gerando HTML do relatório...")
        from pipeline.report_builder import gerar_html_email
        html_body = gerar_html_email(eventos, data_inicio, data_fim, inline_logo=False)
        log.info("HTML gerado | tamanho=%d bytes", len(html_body))
    except Exception as e:
        log_erro(log, "HTML", e)
        print(f"❌ Falha ao gerar HTML: {e}")
        sys.exit(1)

    # ── 3a. Salvar HTML ────────────────────────────────────
    save_path = args.save_html or f"dist/report_energimp_{data_fim.strftime('%Y%m%d')}_d{len(eventos)}.html"
    try:
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        with open(save_path, "w", encoding="utf-8") as f:
            f.write(html_body)
        print(f"💾 HTML salvo em: {save_path}")
        log.info("HTML salvo em: %s", save_path)
    except Exception as e:
        log_erro(log, "SALVAR HTML", e)
        print(f"⚠️  Não foi possível salvar o HTML: {e}")

    # ── 4. E-mail (DESATIVADO temporariamente) ─────────────
    # TODO: reativar quando configuração SMTP estiver pronta
    log.info("Envio de e-mail DESATIVADO (pendente configuração SMTP)")
    print("\n📧 Envio de e-mail desativado temporariamente.")

    # ── 5. Upload ao SharePoint ────────────────────────────
    sharepoint_url = ""
    if args.dry_run:
        log.info("dry-run ativo – upload ao SharePoint ignorado")
        print("🔔 Modo DRY-RUN: upload ao SharePoint ignorado.")
    else:
        try:
            log_execucao(log, "SHAREPOINT", "fazendo upload do HTML")
            from pipeline.sharepoint_uploader import fazer_upload
            sharepoint_url = fazer_upload(save_path)
            if sharepoint_url:
                log.info("SharePoint: arquivo publicado | url=%s", sharepoint_url)
            else:
                log.warning("SharePoint: upload não realizado (credenciais ausentes ou erro)")
        except Exception as e:
            log_erro(log, "SHAREPOINT", e)
            print(f"❌ Erro inesperado no upload ao SharePoint: {e}")

    # ── 6. Enviar para o Microsoft Teams ───────────────────
    if args.dry_run:
        log.info("dry-run ativo – envio ao Teams ignorado")
        print("🔔 Modo DRY-RUN: Teams NÃO notificado.")
    else:
        from pipeline.config import TEAMS_WEBHOOK_URL
        if TEAMS_WEBHOOK_URL:
            try:
                log_execucao(log, "TEAMS", "enviando Adaptive Card")
                from pipeline.teams_sender import enviar_teams
                from pipeline.db_connector import buscar_si_chart_por_complexidade_fase
                chart_pts: list[dict] | None = None
                try:
                    chart_pts = buscar_si_chart_por_complexidade_fase()
                    log.info("Teams: dados do gráfico SIs | barras=%d", len(chart_pts))
                except Exception as ex_chart:
                    log.warning("Teams: gráfico SIs omitido (falha na query) | %s", ex_chart)
                ok = enviar_teams(
                    eventos,
                    data_inicio,
                    data_fim,
                    html_url=sharepoint_url,
                    chart_data=chart_pts,
                )
                if ok:
                    log.info("Teams: mensagem entregue com sucesso")
                else:
                    log.error("Teams: webhook retornou falha (ver teams_sender log acima)")
            except Exception as e:
                log_erro(log, "TEAMS", e)
                print(f"❌ Erro inesperado ao enviar para o Teams: {e}")
        else:
            log.warning("TEAMS_WEBHOOK_URL não configurada – envio ignorado")
            print("⚠️  TEAMS_WEBHOOK_URL não definida. Configure no .env para habilitar.")

    log.info("Pipeline concluído com sucesso")
    print("\n✅ Pipeline concluído com sucesso!")


if __name__ == "__main__":
    run()
