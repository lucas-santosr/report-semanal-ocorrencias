"""
╔══════════════════════════════════════════════════════════╗
║   ENERGIMP – Report Semanal de Pós Operação              ║
║   ai_generator.py – Geração de narrativas via IA         ║
║   Suporte: OpenAI (GPT-4o / GPT-4o-mini)                 ║
║            Google Gemini (2.0-flash / 1.5-flash)         ║
╚══════════════════════════════════════════════════════════╝
"""

import re
import time
import pandas as pd
from config import AI_PROVIDER, OPENAI_API_KEY, OPENAI_MODEL, GEMINI_API_KEY, GEMINI_MODEL

# ──────────────────────────────────────────────────────────
# PROMPT SISTEMA – contexto da empresa
# ──────────────────────────────────────────────────────────
SYSTEM_PROMPT = """
Você é um especialista em pós-operação de usinas de geração de energia eólica.
Trabalha no COG (Centro de Operação e Gerenciamento) da empresa ENERGIMP.

Sua tarefa é gerar um texto descritivo CONCISO e PROFISSIONAL de uma ocorrência elétrica,
baseado nos registros cronológicos dos operadores.

REGRAS OBRIGATÓRIAS:
1. O texto deve ter NO MÁXIMO 2 frases.
2. Escreva na 3ª pessoa, voz passiva/impessoal (estilo relatório técnico).
3. Mencione: tipo de evento, disjuntor (se houver), proteção atuada, e resultado.
4. Se houve inspeção de campo, mencione. Caso contrário, diga "sem inspeção presencial".
5. Se houver WTGs que permaneceram em falha após normalização, mencione brevemente.
6. NÃO invente informações. Use apenas o que está nos registros.
7. Use terminologia técnica do setor elétrico brasileiro.
8. Responda APENAS com o texto descritivo. Sem prefixos, sem explicações.

EXEMPLOS DO FORMATO ESPERADO:
- "Desligamento automático do disjuntor 232, atuação da proteção 51N. Realizado teste de recomposição, sem inspeção presencial, com sucesso."
- "Desligamento automático do circuito 01 de COQ (disjuntor 09G2-1), atuação da proteção 50N. Normalização realizada remotamente pelo COG com sucesso; WTG COQ 11 permaneceu em falha de comunicação."
- "Manutenção corretiva da SU 08 devido a botinha da fase B danificada. Substituição realizada pela equipe de campo com sucesso."
"""

USER_PROMPT_TEMPLATE = """
DADOS DO EVENTO:
- Número: {numero_evento}
- Instalação: {instalacao}
- Localização (circuito/equipamento): {localizacao}
- Tipo: {resumo}
- Causa registrada: {causa}
- Proteção atuada: {prot_atuada}
- Data/Hora início: {dt_inicio}
- Data/Hora término: {dt_termino}
- Duração: {duracao}

REGISTROS CRONOLÓGICOS DOS OPERADORES:
{registros_formatados}

Gere o texto descritivo do evento acima.
"""


# ──────────────────────────────────────────────────────────
# GERADOR DE NARRATIVAS
# ──────────────────────────────────────────────────────────

class AIGenerator:
    """
    Gera narrativas para eventos usando OpenAI ou Gemini.
    Inicializar uma vez e chamar .gerar(evento) para cada evento.
    """

    def __init__(self):
        self.provider = AI_PROVIDER.lower()
        self._client  = None
        self._init_client()

    def _init_client(self):
        if self.provider == "openai":
            try:
                from openai import OpenAI
                self._client = OpenAI(api_key=OPENAI_API_KEY)
                print(f"🤖 IA: OpenAI ({OPENAI_MODEL}) inicializado.")
            except ImportError:
                raise ImportError("Execute: pip install openai")

        elif self.provider == "gemini":
            try:
                import google.generativeai as genai
                genai.configure(api_key=GEMINI_API_KEY)
                self._client = genai.GenerativeModel(
                    model_name=GEMINI_MODEL,
                    system_instruction=SYSTEM_PROMPT,
                )
                print(f"🤖 IA: Google Gemini ({GEMINI_MODEL}) inicializado.")
            except ImportError:
                raise ImportError("Execute: pip install google-generativeai")
        else:
            raise ValueError(f"AI_PROVIDER inválido: '{self.provider}'. Use 'openai' ou 'gemini'.")

    # ── prompt builder ──────────────────────────────────

    @staticmethod
    def _montar_prompt(evento: dict) -> str:
        """Monta o prompt de usuário com os dados do evento."""
        registros_fmt = ""
        for entry in evento["timeline"]:
            dt    = entry.get("data_hora")
            hora  = dt.strftime("%d/%m %H:%M") if pd.notna(dt) else "–"
            marca = f"[{entry['desc_fato']}] " if entry["desc_fato"] in ("INÍCIO", "TÉRMINO") else ""
            texto = entry["texto"].replace("\n", " | ")
            registros_fmt += f"  • {hora} – {marca}{texto}\n"

        duracao = _fmt_duracao(evento["dt_inicio"], evento["dt_termino"])

        return USER_PROMPT_TEMPLATE.format(
            numero_evento      = evento["numero_evento"],
            instalacao         = evento["instalacao"],
            localizacao        = evento["localizacao"],
            resumo             = evento["resumo"],
            causa              = evento["causa"] or "Não informada",
            prot_atuada        = evento["prot_atuada"] or "Não informada",
            dt_inicio          = evento["dt_inicio"].strftime("%d/%m/%Y %H:%M") if pd.notna(evento["dt_inicio"])  else "–",
            dt_termino         = evento["dt_termino"].strftime("%d/%m/%Y %H:%M") if pd.notna(evento["dt_termino"]) else "Em aberto",
            duracao            = duracao,
            registros_formatados = registros_fmt or "  (sem registros detalhados)",
        )

    # ── chamada à API ────────────────────────────────────

    def _chamar_openai(self, prompt_user: str) -> str:
        response = self._client.chat.completions.create(
            model    = OPENAI_MODEL,
            messages = [
                {"role": "system",  "content": SYSTEM_PROMPT},
                {"role": "user",    "content": prompt_user},
            ],
            # Alguns modelos novos da OpenAI não permitem alterar a temperatura
            # (apenas o valor padrão = 1). Por isso não passamos explicitamente.
            max_completion_tokens = 300,
        )
        return response.choices[0].message.content.strip()

    def _chamar_gemini(self, prompt_user: str) -> str:
        response = self._client.generate_content(
            prompt_user,
            generation_config={
                "temperature":     0.3,
                "max_output_tokens": 300,
            },
        )
        return response.text.strip()

    # ── método público ───────────────────────────────────

    def gerar(self, evento: dict, retry: int = 3) -> str:
        """
        Gera a narrativa para um evento.
        Faz até `retry` tentativas em caso de erro da API.
        """
        prompt = self._montar_prompt(evento)
        for tentativa in range(1, retry + 1):
            try:
                if self.provider == "openai":
                    texto = self._chamar_openai(prompt)
                else:
                    texto = self._chamar_gemini(prompt)
                return texto
            except Exception as e:
                print(f"  ⚠️  Tentativa {tentativa}/{retry} falhou: {e}")
                if tentativa < retry:
                    time.sleep(2 ** tentativa)   # backoff exponencial
        # fallback: retorna texto padrão baseado nos dados
        return _narrativa_fallback(evento)

    def gerar_todos(self, eventos: list[dict], delay: float = 0.5) -> list[dict]:
        """
        Gera narrativas para todos os eventos.
        `delay` segundos entre chamadas para respeitar rate-limits.
        """
        total = len(eventos)
        for i, ev in enumerate(eventos, 1):
            print(f"  🔄 [{i}/{total}] Gerando narrativa: {ev['num_fmt']} – {ev['instalacao_fmt']}")
            ev["narrativa"] = self.gerar(ev)
            if i < total:
                time.sleep(delay)
        return eventos


# ──────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────

def _fmt_duracao(dt_inicio, dt_termino) -> str:
    if pd.isna(dt_termino) or pd.isna(dt_inicio):
        return "Em aberto"
    d    = dt_termino - dt_inicio
    mins = int(d.total_seconds() // 60)
    if mins < 60:
        return f"{mins} min"
    return f"{mins // 60}h{mins % 60:02d}min"


def _get_texto_entry(entry) -> str:
    """Extrai texto de entry de timeline (suporta dict ou tuple)."""
    if isinstance(entry, dict):
        return entry.get("texto", "")
    elif isinstance(entry, (list, tuple)) and len(entry) >= 2:
        return str(entry[1])
    return str(entry)


def _narrativa_fallback(evento: dict) -> str:
    """Narrativa simples por regras – usada como fallback se a IA falhar."""
    resumo     = evento["resumo"].strip().rstrip(".")
    prot_short = evento["prot_short"]
    duracao    = _fmt_duracao(evento["dt_inicio"], evento["dt_termino"])
    todos_reg  = " ".join(_get_texto_entry(e) for e in evento["timeline"])

    # Detectar disjuntor
    m = re.search(r"(?:DJ|[Dd]isjuntor|DISJ)[.\s-]*(\d{2,4})", todos_reg)
    djn = m.group(1) if m else None

    if "Desligamento" in resumo:
        dj_txt = f" do disjuntor {djn}" if djn else ""
        prot_txt = f", atuação da proteção {prot_short}" if prot_short not in ("–", "NÃO ATUADA", "00") else ""
        insp = "sem inspeção presencial"
        if any(k in todos_reg.lower() for k in ["inspe", "vistoria", "campo foi"]):
            insp = "com inspeção presencial"
        return (f"Desligamento automático{dj_txt}{prot_txt}. "
                f"Realizado teste de recomposição, {insp}, com sucesso.")
    else:
        return f"{resumo}. Serviço concluído em {duracao}."
