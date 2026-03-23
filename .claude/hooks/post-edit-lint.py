#!/usr/bin/env python3
"""
Hook: post-edit-lint.py
Evento: PostToolUse (Write / Edit)

Após qualquer edição em arquivos .py, verifica:
  1. Sintaxe Python (py_compile)
  2. Uso de inline_logo=True (proibido no pipeline)
  3. Classificação "Outro" como fallback (proibido — deve ser "Desligamento")

Retorna exit code 0 sempre (hook informativo, não bloqueante).
Imprime avisos no stderr para aparecerem no output do Claude.
"""
import sys
import json
import py_compile
import re
import tempfile
import os

WARNINGS = []

def check_syntax(file_path: str, content: str) -> None:
    if not file_path.endswith(".py"):
        return
    with tempfile.NamedTemporaryFile(mode="w", suffix=".py",
                                     delete=False, encoding="utf-8") as tmp:
        tmp.write(content)
        tmp_path = tmp.name
    try:
        py_compile.compile(tmp_path, doraise=True)
    except py_compile.PyCompileError as e:
        WARNINGS.append(f"SINTAXE INVALIDA em {file_path}: {e}")
    finally:
        os.unlink(tmp_path)

def check_domain_rules(file_path: str, content: str) -> None:
    if "inline_logo=True" in content:
        WARNINGS.append(
            f"{file_path}: inline_logo=True detectado. "
            "Use inline_logo=False para HTML salvo em disco (logo deve ser base64)."
        )
    if re.search(r'["\']Outro["\']', content):
        WARNINGS.append(
            f"{file_path}: classificação 'Outro' detectada. "
            "O fallback correto é 'Desligamento' — todos os eventos são desligamentos."
        )

def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        sys.exit(0)

    tool_input = data.get("tool_input", {})
    file_path = tool_input.get("file_path", "")
    content = tool_input.get("content", "") or tool_input.get("new_string", "")

    if not content:
        sys.exit(0)

    check_syntax(file_path, content)
    check_domain_rules(file_path, content)

    if WARNINGS:
        result = {
            "type": "warn",
            "message": "\n".join(f"⚠️  {w}" for w in WARNINGS)
        }
        print(json.dumps(result))

    sys.exit(0)


if __name__ == "__main__":
    main()
