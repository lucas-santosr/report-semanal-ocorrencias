"""
Agendador automático – executa o report toda segunda-feira às 07:00.
Mantém o processo rodando continuamente (servidor/VM).

Uso:  python scheduler.py
"""
import schedule
import time
import subprocess
import sys
import os

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

def executar_report():
    print(f"\n⏰ Disparando report semanal...")
    result = subprocess.run(
        [sys.executable, os.path.join(SCRIPT_DIR, "main.py")],
        cwd=SCRIPT_DIR
    )
    if result.returncode != 0:
        print("❌ Report falhou!")
    else:
        print("✅ Report enviado com sucesso!")

# Agenda toda segunda-feira às 07:00
schedule.every().monday.at("07:00").do(executar_report)

print("🕐 Agendador iniciado. Report será enviado toda segunda-feira às 07:00.")
print("   (Ctrl+C para encerrar)")

while True:
    schedule.run_pending()
    time.sleep(30)
