"""
╔══════════════════════════════════════════════════════════════╗
║   ENERGIMP – Report Semanal de Pós Operação                  ║
║   main.py – Pipeline principal (orquestrador)                ║
║                                                              ║
║   USO:                                                       ║
║     python main.py              → execução normal            ║
║     python main.py --dry-run    → gera HTML mas NÃO envia    ║
╚══════════════════════════════════════════════════════════════╝
"""

import sys
import os
import argparse
from datetime import datetime

# ── Adiciona pasta do projeto ao path ──────────────────────
sys.path.insert(0, os.path.dirname(__file__))


def parse_args():
    p = argparse.ArgumentParser(description="ENERGIMP – Report Semanal de Pós Operação")
    p.add_argument("--dry-run",    action="store_true",
                   help="Gera HTML e salva em arquivo, mas NÃO envia e-mail.")
    p.add_argument("--save-html",  default=None,
                   help="Caminho para salvar o HTML gerado (opcional).")
    p.add_argument("--no-ai",      action="store_true",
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

    # ── 1. Coletar dados ───────────────────────────────────
    print("\n🗄️  Fonte: Banco de dados PostgreSQL")
    from db_connector import buscar_eventos, agrupar_eventos, calcular_janela_semanal
    data_inicio, data_fim = calcular_janela_semanal()
    df = buscar_eventos(data_inicio, data_fim)
    eventos = agrupar_eventos(df)

    if not eventos:
        print("⚠️  Nenhum evento encontrado para o período. Encerrando.")
        sys.exit(0)

    print(f"\n📊 {len(eventos)} eventos | "
          f"{data_inicio} → {data_fim}\n")

    # ── 2. Gerar narrativas via IA ─────────────────────────
    if args.no_ai:
        print("🔇 IA desativada – usando narrativa por regras (fallback).")
        from ai_generator import _narrativa_fallback
        for ev in eventos:
            ev["narrativa"] = _narrativa_fallback(ev)
    else:
        print("🤖 Gerando narrativas com IA...")
        try:
            from ai_generator import AIGenerator
            gen = AIGenerator()
            eventos = gen.gerar_todos(eventos, delay=0.5)
        except Exception as e:
            print(f"⚠️  IA falhou ({e}). Usando narrativa por regras.")
            from ai_generator import _narrativa_fallback
            for ev in eventos:
                ev["narrativa"] = _narrativa_fallback(ev)

    # ── 3. Gerar HTML ──────────────────────────────────────
    print("\n🎨 Gerando HTML do relatório...")
    from report_builder import gerar_html_email
    # Em modo dry-run (sem envio), usamos caminho de arquivo para a logo
    # para que o preview do HTML no navegador carregue a imagem local.
    html_body = gerar_html_email(
        eventos,
        data_inicio,
        data_fim,
        inline_logo=not args.dry_run,
    )

    # ── 3a. Salvar HTML (opcional) ─────────────────────────
    save_path = args.save_html
    if args.dry_run and not save_path:
        save_path = f"report_energimp_{data_fim.strftime('%Y%m%d')}.html"

    if save_path:
        with open(save_path, "w", encoding="utf-8") as f:
            f.write(html_body)
        print(f"💾 HTML salvo em: {save_path}")

    # ── 4. Enviar e-mail ───────────────────────────────────
    if args.dry_run:
        print("\n🔔 Modo DRY-RUN: e-mail NÃO foi enviado.")
        print(f"   Abra o arquivo '{save_path}' no navegador para visualizar.")
    else:
        print("\n📧 Montando e enviando e-mail...")
        from email_sender import montar_email, enviar_email
        msg = montar_email(html_body, data_inicio, data_fim)
        enviar_email(msg)

    print("\n✅ Pipeline concluído com sucesso!")


if __name__ == "__main__":
    run()
