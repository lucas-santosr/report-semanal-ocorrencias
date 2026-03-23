#!/usr/bin/env python3
"""
Hook: check-secrets.py
Evento: PreToolUse (Write / Edit)

Lê o input JSON do stdin e bloqueia se o conteúdo tentar escrever
credenciais hardcoded ou o arquivo .env no repositório.

Retorna exit code 2 (bloqueio) com mensagem de erro se detectar risco.
"""
import sys
import json
import re

BLOCKED_PATTERNS = [
    (r'(?i)(password|passwd|secret|api_key|apikey|token)\s*=\s*["\'][^"\']{6,}["\']',
     "credencial hardcoded"),
    (r'(?i)sk-[A-Za-z0-9]{20,}',
     "chave OpenAI"),
    (r'(?i)AIza[A-Za-z0-9_\-]{35}',
     "chave Google/Gemini"),
    (r'(?i)client_secret\s*=\s*["\'][^"\']{8,}["\']',
     "client_secret Azure AD"),
]

def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        sys.exit(0)  # não bloqueia se não conseguir parsear

    tool = data.get("tool_name", "")
    tool_input = data.get("tool_input", {})

    # Bloquear escrita direta no .env
    file_path = tool_input.get("file_path", "")
    if file_path.endswith(".env") and not file_path.endswith(".env.example"):
        msg = {
            "type": "block",
            "message": (
                "BLOQUEADO: tentativa de escrever no arquivo .env.\n"
                "O .env nunca deve ser modificado por Claude — edite manualmente."
            )
        }
        print(json.dumps(msg))
        sys.exit(2)

    # Verificar conteúdo para padrões de credenciais
    content = tool_input.get("content", "") or tool_input.get("new_string", "")
    for pattern, label in BLOCKED_PATTERNS:
        if re.search(pattern, content):
            msg = {
                "type": "block",
                "message": (
                    f"BLOQUEADO: possível {label} detectada no conteúdo.\n"
                    "Credenciais devem estar apenas no .env, nunca no código."
                )
            }
            print(json.dumps(msg))
            sys.exit(2)

    sys.exit(0)


if __name__ == "__main__":
    main()
