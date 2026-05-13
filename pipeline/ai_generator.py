"""
╔══════════════════════════════════════════════════════════╗
║   ENERGIMP – Report Semanal de Pós Operação              ║
║   ai_generator.py – Geração de narrativas via IA         ║
║   Suporte: OpenAI (GPT-4o / GPT-4o-mini)                 ║
║            Google Gemini (2.0-flash / 1.5-flash)         ║
╚══════════════════════════════════════════════════════════╝
"""

import re
import os
import json
import hashlib
import time
import pandas as pd
from .config import (
    AI_PROVIDER,
    OPENAI_API_KEY,
    OPENAI_MODEL,
    OPENAI_BASE_URL,
    OPENAI_FALLBACK_MODEL,
    OPENROUTER_HTTP_REFERER,
    OPENROUTER_APP_TITLE,
    GEMINI_API_KEY,
    GEMINI_MODEL,
    AI_CACHE_ENABLED,
    AI_CACHE_PATH,
    AI_CACHE_MAX_ITEMS,
)

# ──────────────────────────────────────────────────────────
# PROMPT SISTEMA – contexto da empresa
# ──────────────────────────────────────────────────────────
SYSTEM_PROMPT = """
Você é um especialista em pós-operação de usinas de geração de energia eólica.
Trabalha no COG (Centro de Operação da Geração) da empresa ENERGIMP.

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
        self._cache_enabled   = AI_CACHE_ENABLED
        self._cache_max_items = max(100, AI_CACHE_MAX_ITEMS)
        self._cache: dict[str, str] = {}
        self._cache_hits        = 0
        self._cache_misses      = 0
        self._cache_new_entries = 0

        # Cache fica na raiz do projeto (um nível acima de pipeline/)
        self._cache_path = os.path.abspath(
            os.path.join(os.path.dirname(__file__), "..", AI_CACHE_PATH)
        )

        self._load_cache()
        self._init_client()

    def _current_model_name(self) -> str:
        if self.provider != "openai":
            return GEMINI_MODEL
        if OPENAI_FALLBACK_MODEL:
            return f"{OPENAI_MODEL}|fb:{OPENAI_FALLBACK_MODEL}"
        return OPENAI_MODEL

    @staticmethod
    def _norm_txt(texto: str) -> str:
        texto = (texto or "").strip()
        return re.sub(r"\s+", " ", texto)

    @staticmethod
    def _fmt_dt_cache(dt) -> str:
        if pd.isna(dt):
            return ""
        try:
            return dt.strftime("%Y-%m-%d %H:%M")
        except Exception:
            return str(dt)

    def _fingerprint_evento(self, evento: dict) -> str:
        timeline_norm = []
        for entry in evento.get("timeline", []):
            if isinstance(entry, dict):
                timeline_norm.append({
                    "data_hora": self._fmt_dt_cache(entry.get("data_hora")),
                    "desc_fato": self._norm_txt(str(entry.get("desc_fato", ""))),
                    "texto":     self._norm_txt(str(entry.get("texto", ""))),
                })
            else:
                timeline_norm.append({"texto": self._norm_txt(_get_texto_entry(entry))})

        payload = {
            "instalacao":  self._norm_txt(str(evento.get("instalacao", ""))),
            "localizacao": self._norm_txt(str(evento.get("localizacao", ""))),
            "resumo":      self._norm_txt(str(evento.get("resumo", ""))),
            "causa":       self._norm_txt(str(evento.get("causa", ""))),
            "prot_atuada": self._norm_txt(str(evento.get("prot_atuada", ""))),
            "dt_inicio":   self._fmt_dt_cache(evento.get("dt_inicio")),
            "dt_termino":  self._fmt_dt_cache(evento.get("dt_termino")),
            "timeline":    timeline_norm,
        }
        raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def _build_cache_key(self, evento: dict) -> str:
        return f"{self.provider}:{self._current_model_name()}:{self._fingerprint_evento(evento)}"

    def _load_cache(self) -> None:
        if not self._cache_enabled or not os.path.exists(self._cache_path):
            return
        try:
            with open(self._cache_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                self._cache = {str(k): str(v) for k, v in data.items() if isinstance(v, str)}
                print(f"🧠 Cache IA carregado: {len(self._cache)} narrativas.")
        except Exception as e:
            print(f"⚠️  Não foi possível carregar cache de IA ({e}). Continuando sem cache.")
            self._cache = {}

    def _save_cache(self) -> None:
        if not self._cache_enabled:
            return
        try:
            os.makedirs(os.path.dirname(self._cache_path), exist_ok=True)
            with open(self._cache_path, "w", encoding="utf-8") as f:
                json.dump(self._cache, f, ensure_ascii=False)
        except Exception as e:
            print(f"⚠️  Não foi possível salvar cache de IA ({e}).")

    def _init_client(self):
        if self.provider == "openai":
            try:
                from openai import OpenAI

                client_kw: dict = {"api_key": OPENAI_API_KEY}
                if OPENAI_BASE_URL:
                    client_kw["base_url"] = OPENAI_BASE_URL
                hdrs = {}
                if OPENROUTER_HTTP_REFERER:
                    hdrs["HTTP-Referer"] = OPENROUTER_HTTP_REFERER
                if OPENROUTER_APP_TITLE:
                    hdrs["X-Title"] = OPENROUTER_APP_TITLE
                if hdrs:
                    client_kw["default_headers"] = hdrs

                self._client = OpenAI(**client_kw)
                dest = "OpenRouter" if "openrouter" in OPENAI_BASE_URL.lower() else "API OpenAI-compatível"
                if OPENAI_BASE_URL:
                    print(f"🤖 IA: {dest} | modelo={OPENAI_MODEL}" + (
                        f" | fallback={OPENAI_FALLBACK_MODEL}" if OPENAI_FALLBACK_MODEL else ""
                    ) + f" | base={OPENAI_BASE_URL}")
                else:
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

    @staticmethod
    def _montar_prompt(evento: dict) -> str:
        registros_fmt = ""
        for entry in evento["timeline"]:
            dt    = entry.get("data_hora")
            hora  = dt.strftime("%d/%m %H:%M") if pd.notna(dt) else "–"
            marca = f"[{entry['desc_fato']}] " if entry["desc_fato"] in ("INÍCIO", "TÉRMINO") else ""
            texto = entry["texto"].replace("\n", " | ")
            registros_fmt += f"  • {hora} – {marca}{texto}\n"

        duracao = _fmt_duracao(evento["dt_inicio"], evento["dt_termino"])

        return USER_PROMPT_TEMPLATE.format(
            numero_evento        = evento["numero_evento"],
            instalacao           = evento["instalacao"],
            localizacao          = evento["localizacao"],
            resumo               = evento["resumo"],
            causa                = evento["causa"] or "Não informada",
            prot_atuada          = evento["prot_atuada"] or "Não informada",
            dt_inicio            = evento["dt_inicio"].strftime("%d/%m/%Y %H:%M") if pd.notna(evento["dt_inicio"])  else "–",
            dt_termino           = evento["dt_termino"].strftime("%d/%m/%Y %H:%M") if pd.notna(evento["dt_termino"]) else "Em aberto",
            duracao              = duracao,
            registros_formatados = registros_fmt or "  (sem registros detalhados)",
        )

    @staticmethod
    def _extrair_texto_openai(response) -> str:
        if not getattr(response, "choices", None):
            raise ValueError("Resposta da IA sem choices")
        msg = response.choices[0].message
        content = getattr(msg, "content", None) if msg is not None else None
        if content is None or not str(content).strip():
            raise ValueError("Conteúdo vazio da IA")
        return str(content).strip()

    def _openai_completion(self, prompt_user: str, model: str) -> str:
        response = self._client.chat.completions.create(
            model    = model,
            messages = [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user",   "content": prompt_user},
            ],
            max_completion_tokens = 300,
        )
        return self._extrair_texto_openai(response)

    def _chamar_openai(self, prompt_user: str) -> str:
        try:
            return self._openai_completion(prompt_user, OPENAI_MODEL)
        except Exception as e_primary:
            if not OPENAI_FALLBACK_MODEL:
                raise
            print(
                f"  ⚠️  Modelo principal '{OPENAI_MODEL}' falhou ({e_primary!s}); "
                f"tentando fallback '{OPENAI_FALLBACK_MODEL}'…"
            )
            return self._openai_completion(prompt_user, OPENAI_FALLBACK_MODEL)

    def _chamar_gemini(self, prompt_user: str) -> str:
        response = self._client.generate_content(
            prompt_user,
            generation_config={"temperature": 0.3, "max_output_tokens": 300},
        )
        return response.text.strip()

    def gerar(self, evento: dict, retry: int = 3) -> str:
        """Gera a narrativa para um evento com até `retry` tentativas."""
        cache_key = self._build_cache_key(evento)
        if self._cache_enabled and cache_key in self._cache:
            self._cache_hits += 1
            return self._cache[cache_key]

        self._cache_misses += 1
        prompt = self._montar_prompt(evento)
        for tentativa in range(1, retry + 1):
            try:
                texto = self._chamar_openai(prompt) if self.provider == "openai" else self._chamar_gemini(prompt)
                if self._cache_enabled and texto:
                    self._cache[cache_key] = texto
                    self._cache_new_entries += 1
                return texto
            except Exception as e:
                print(f"  ⚠️  Tentativa {tentativa}/{retry} falhou: {e}")
                if tentativa < retry:
                    time.sleep(2 ** tentativa)

        texto = _narrativa_fallback(evento)
        if self._cache_enabled and texto:
            self._cache[cache_key] = texto
            self._cache_new_entries += 1
        return texto

    def gerar_todos(self, eventos: list[dict], delay: float = 0.5) -> list[dict]:
        """Gera narrativas para todos os eventos com `delay` entre chamadas."""
        total = len(eventos)
        for i, ev in enumerate(eventos, 1):
            print(f"  🔄 [{i}/{total}] Gerando narrativa: {ev['num_fmt']} – {ev['instalacao_fmt']}")
            ev["narrativa"] = self.gerar(ev)
            if i < total:
                time.sleep(delay)

        if self._cache_enabled and self._cache_new_entries > 0:
            if len(self._cache) > self._cache_max_items:
                excesso = len(self._cache) - self._cache_max_items
                for _ in range(excesso):
                    self._cache.pop(next(iter(self._cache)))
            self._save_cache()

        if self._cache_enabled:
            print(
                f"🧠 Cache IA | hits={self._cache_hits} | misses={self._cache_misses} | "
                f"novos={self._cache_new_entries} | total={len(self._cache)}"
            )
        return eventos


# ──────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────

def _fmt_duracao(dt_inicio, dt_termino) -> str:
    if pd.isna(dt_termino) or pd.isna(dt_inicio):
        return "Em aberto"
    mins = int((dt_termino - dt_inicio).total_seconds() // 60)
    return f"{mins} min" if mins < 60 else f"{mins // 60}h{mins % 60:02d}min"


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

    m = re.search(r"(?:DJ|[Dd]isjuntor|DISJ)[.\s-]*(\d{2,4})", todos_reg)
    djn = m.group(1) if m else None

    if "Desligamento" in resumo:
        dj_txt   = f" do disjuntor {djn}" if djn else ""
        prot_txt = f", atuação da proteção {prot_short}" if prot_short not in ("–", "NÃO ATUADA", "00") else ""
        insp = "com inspeção presencial" if any(k in todos_reg.lower() for k in ["inspe", "vistoria", "campo foi"]) else "sem inspeção presencial"
        return (f"Desligamento automático{dj_txt}{prot_txt}. "
                f"Realizado teste de recomposição, {insp}, com sucesso.")
    return f"{resumo}. Serviço concluído em {duracao}."
