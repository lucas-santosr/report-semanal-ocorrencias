"""
GUI simples para geração do relatório ENERGIMP em HTML,
permitindo escolher a janela de dias (DAYS_BACK) sem usar IDE.

Uso para desenvolvimento:
    python gui_report.py

Depois, empacotar em .exe com PyInstaller (ver README / instruções).
"""

import sys
import os
import threading
import traceback
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime

import webbrowser

from db_connector import buscar_eventos, agrupar_eventos, calcular_janela_semanal
from ai_generator import AIGenerator, _narrativa_fallback
from report_builder import gerar_html_email


def _get_base_dir() -> str:
    """
    Retorna o diretório base da aplicação.
    Compatível com execução normal e com PyInstaller (--onefile).
    """
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        # executável PyInstaller
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

def _default_output_dir() -> Path:
    # Padrão: Downloads do usuário
    downloads = Path.home() / "Downloads"
    downloads.mkdir(parents=True, exist_ok=True)
    return downloads


def _run_pipeline(days_back: int, output_dir: Path, status_var: tk.StringVar) -> None:
    """
    Executa o pipeline completo em thread separada:
      BD → IA → HTML (sem envio de e-mail).
    """
    try:
        status_var.set("Conectando ao banco e buscando eventos...")

        # 1) Janela de datas e busca de dados
        data_inicio, data_fim = calcular_janela_semanal(days_back=days_back)
        df = buscar_eventos(data_inicio, data_fim)
        eventos = agrupar_eventos(df)

        if not eventos:
            status_var.set("Nenhum evento encontrado para o período selecionado.")
            messagebox.showinfo(
                "Relatório ENERGIMP",
                "Nenhum evento encontrado para o período selecionado.",
            )
            return

        # 2) IA / Fallback
        status_var.set("Gerando narrativas (IA)...")
        try:
            gen = AIGenerator()
            eventos = gen.gerar_todos(eventos, delay=0.5)
        except Exception as e:
            # Log no console para diagnóstico
            print(f"⚠️  IA falhou ({e}). Usando narrativa por regras.")
            traceback.print_exc()
            status_var.set("IA indisponível. Usando narrativa por regras...")
            for ev in eventos:
                ev["narrativa"] = _narrativa_fallback(ev)

        # 3) Geração de HTML (logo via arquivo para abrir em navegador)
        status_var.set("Gerando HTML do relatório...")
        html_body = gerar_html_email(
            eventos,
            data_inicio,
            data_fim,
            inline_logo=False,  # usa logo_energimp.png no mesmo diretório
        )

        fname = f"report_energimp_{data_fim.strftime('%Y%m%d')}_d{days_back}.html"
        output_dir.mkdir(parents=True, exist_ok=True)
        save_path = output_dir / fname

        save_path.write_text(html_body, encoding="utf-8")

        status_var.set(f"Relatório gerado: {save_path}")

        # Abre no navegador padrão
        webbrowser.open(save_path.as_uri())

        messagebox.showinfo(
            "Relatório ENERGIMP",
            f"Relatório gerado com sucesso!\n\nArquivo:\n{save_path}",
        )
    except Exception as e:
        status_var.set("Erro ao gerar relatório.")
        traceback.print_exc()
        messagebox.showerror(
            "Erro ao gerar relatório",
            f"Ocorreu um erro durante a geração do relatório:\n\n{e}",
        )


def _on_generate_click(days_entry: tk.Entry, output_dir_var: tk.StringVar, btn: ttk.Button, status_var: tk.StringVar) -> None:
    try:
        days_str = days_entry.get().strip()
        days_back = int(days_str)
        if days_back <= 0:
            raise ValueError
    except ValueError:
        messagebox.showwarning(
            "Valor inválido",
            "Informe um número inteiro de dias maior que zero.",
        )
        return

    btn.config(state="disabled")
    status_var.set("Iniciando geração do relatório...")

    def worker():
        try:
            output_dir = Path(output_dir_var.get()).expanduser()
            _run_pipeline(days_back, output_dir, status_var)
        finally:
            # Reabilita botão ao final
            btn.config(state="normal")

    threading.Thread(target=worker, daemon=True).start()


def main():
    root = tk.Tk()
    root.title("ENERGIMP – Gerador de Relatório Semanal")
    root.resizable(False, False)

    # Centralizar janela aproximadamente
    width, height = 520, 250
    screen_w = root.winfo_screenwidth()
    screen_h = root.winfo_screenheight()
    x = int((screen_w - width) / 2)
    y = int((screen_h - height) / 2)
    root.geometry(f"{width}x{height}+{x}+{y}")

    frame = ttk.Frame(root, padding=16)
    frame.pack(fill="both", expand=True)

    title_lbl = ttk.Label(
        frame,
        text="ENERGIMP – Report Semanal de Ocorrências",
        font=("Segoe UI", 11, "bold"),
    )
    title_lbl.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 8))

    desc_lbl = ttk.Label(
        frame,
        text=(
            "Selecione a quantidade de dias para trás (DAYS_BACK)\n"
            "e clique em 'Gerar relatório' para criar o HTML e abrir no navegador."
        ),
        justify="left",
    )
    desc_lbl.grid(row=1, column=0, columnspan=2, sticky="w", pady=(0, 10))

    ttk.Label(frame, text="Janela (dias para trás):").grid(
        row=2, column=0, sticky="w"
    )
    days_entry = ttk.Entry(frame, width=10)
    days_entry.insert(0, "7")
    days_entry.grid(row=2, column=1, sticky="w")

    # Pasta de saída (default: Downloads)
    output_dir_var = tk.StringVar(value=str(_default_output_dir()))

    ttk.Label(frame, text="Pasta de saída:").grid(row=3, column=0, sticky="w", pady=(8, 0))

    output_entry = ttk.Entry(frame, textvariable=output_dir_var, width=40)
    output_entry.grid(row=3, column=1, sticky="w", pady=(8, 0))

    def choose_output_dir():
        selected = filedialog.askdirectory(title="Selecione a pasta para salvar o relatório")
        if selected:
            output_dir_var.set(selected)

    ttk.Button(frame, text="Selecionar...", command=choose_output_dir).grid(row=3, column=1, sticky="e", pady=(8, 0))

    status_var = tk.StringVar(value="")
    status_lbl = ttk.Label(frame, textvariable=status_var, foreground="#555555")
    status_lbl.grid(row=4, column=0, columnspan=2, sticky="w", pady=(10, 4))

    generate_btn = ttk.Button(
        frame,
        text="Gerar relatório",
        command=lambda: _on_generate_click(days_entry, output_dir_var, generate_btn, status_var),
    )
    generate_btn.grid(row=5, column=0, columnspan=2, pady=(8, 0))

    # Foco inicial no campo de dias
    days_entry.focus()

    root.mainloop()


if __name__ == "__main__":
    main()

