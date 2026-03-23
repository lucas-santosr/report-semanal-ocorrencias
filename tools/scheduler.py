"""
Agendador automático – executa o report toda segunda-feira às 07:00.
Mantém o processo rodando continuamente (servidor/VM sem Docker).

Para uso com Docker, o scheduler já está embutido em api.py (APScheduler).

Uso:  python tools/scheduler.py
"""
import schedule
import time
import subprocess
import sys
import os

# main.py está na raiz do projeto (um nível acima de tools/)
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def executar_report():
    print("\n⏰ Disparando report semanal...")
    result = subprocess.run(
        [sys.executable, os.path.join(ROOT_DIR, "main.py")],
        cwd=ROOT_DIR,
    )
    if result.returncode != 0:
        print("❌ Report falhou!")
    else:
        print("✅ Report enviado com sucesso!")


schedule.every().monday.at("07:00").do(executar_report)

print("🕐 Agendador iniciado. Report será enviado toda segunda-feira às 07:00.")
print("   (Ctrl+C para encerrar)")

while True:
    schedule.run_pending()
    time.sleep(30)
