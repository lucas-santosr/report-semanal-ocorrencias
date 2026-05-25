"""
╔══════════════════════════════════════════════════════════╗
║   ENERGIMP – Report Semanal de Pós Operação              ║
║   db_connector.py – Conexão e query ao PostgreSQL        ║
╚══════════════════════════════════════════════════════════╝
"""

import re
import psycopg2
import pandas as pd
from datetime import datetime, timedelta
from .config import DB_CONFIG, DAYS_BACK


# ──────────────────────────────────────────────────────────
# SQL – Query base (últimos N dias, dinâmico)
# ──────────────────────────────────────────────────────────
SQL_QUERY = """
SELECT
    e.cod_evento,
    e.cod_evento_pai,
    e.desc_num_evento                             AS numero_evento,
    e.cod_si,
    e.cod_instalacao                              AS instalacao,
    e.desc_localizacao                            AS localizacao,
    e.desc_resumo                                 AS resumo,
    e.desc_causa                                  AS causa,
    c.resposta                                    AS prot_atuada,
    TO_CHAR(
        (TO_TIMESTAMP(
            r.data_registro || ' ' || r.hora_registro,
            'YYYY-MM-DD HH24:MI:SS'
        ) AT TIME ZONE 'America/Sao_Paulo'),
        'DD/MM/YYYY HH24:MI:SS'
    )                                             AS data_hora,
    r.desc_registro                               AS registro_tempos,
    r.desc_fato
FROM "EQM_BI_ENERGIMP".bi_evento e
INNER JOIN "EQM_BI_ENERGIMP".bi_evento_registro r
    ON e.cod_evento = r.cod_evento
INNER JOIN "EQM_BI_ENERGIMP".bi_ativo a
    ON e.cod_ativo = a.cod_ativo
LEFT JOIN "EQM_BI_ENERGIMP".bi_evento_carac c
    ON  c.cod_evento = e.cod_evento
    AND c.cod_carac  = '160'
WHERE
    e.data_inicio >= %(data_inicio)s
    AND e.data_inicio <  %(data_fim)s
    AND e.principal = 'Sim'
    AND e.text_evento_tipo IN (
        'GERAÇÃO > OCORRÊNCIA > BOP > COM DESLIGAMENTO',
        'GERAÇÃO > OCORRÊNCIA > BOP > ORIGEM EXTERNA > COM DESLIGAMENTO'
    )
    AND e.desc_evento_estado = 'Disponível'
    AND a.desc_especie = 'FUNÇÃO OPERACIONAL'
    AND a.desc_familia IN (
        'LINHA DE TRANSMISSÃO',
        'LINHA DE TRANSMISSÃO 138kV',
        'LINHA DE TRANSMISSÃO 69kV',
        'DISJUNTOR',
        'UNIDADE GERADORA',
        'SUBESTAÇÃO',
        'USINA',
        'TRANSFORMADOR',
        'REDE DE MÉDIA TENSÃO',
        'REDE MT DE DISTRIBUIÇÃO AÉREA'
    )
    AND e.cod_instalacao NOT LIKE '%%SU%%'
    AND e.desc_localizacao NOT LIKE '%%SU%%'
ORDER BY
    e.cod_evento,
    data_hora;
"""

# Agregação de SIs para gráfico no Adaptive Card (Teams)
SQL_SI_COMPLEXIDADE_FASE = """
SELECT
    si.desc_si_natureza AS complexidade,
    CASE
        WHEN si.cod_equipe_direito_modificacao = 'COG'     THEN 'Em Tempo Real'
        WHEN si.cod_equipe_direito_modificacao = 'PRE-POS' THEN 'Em Pré Operação'
        ELSE si.cod_equipe_direito_modificacao
    END AS fase_operacional,
    COUNT(*) AS qtde_sis
FROM "EQM_BI_ENERGIMP".bi_si si
WHERE
    si.desc_si_estado IN ('Em Análise', 'Encaminhada', 'Em Execução')
    AND EXTRACT(YEAR FROM si.data_inicio) IN (2025, 2026)
GROUP BY
    si.desc_si_natureza,
    si.cod_equipe_direito_modificacao
ORDER BY
    si.desc_si_natureza,
    fase_operacional;
"""


def calcular_janela_semanal(days_back: int = DAYS_BACK):
    """
    Retorna (data_inicio, data_fim) para a janela do relatório.
    Quando rodado na segunda-feira, captura os 7 dias anteriores
    (segunda anterior → domingo).
    """
    hoje        = datetime.now().date()
    data_fim    = hoje
    data_inicio = hoje - timedelta(days=days_back)
    return data_inicio, data_fim


def buscar_eventos(data_inicio=None, data_fim=None) -> pd.DataFrame:
    """
    Conecta ao PostgreSQL e retorna DataFrame com todas as linhas
    do período informado.
    """
    if data_inicio is None or data_fim is None:
        data_inicio, data_fim = calcular_janela_semanal()

    print(f"🔌 Conectando ao banco {DB_CONFIG['host']}:{DB_CONFIG['port']} "
          f"/ {DB_CONFIG['dbname']}...")

    conn = psycopg2.connect(**DB_CONFIG)
    try:
        df = pd.read_sql_query(
            SQL_QUERY,
            conn,
            params={"data_inicio": data_inicio, "data_fim": data_fim},
        )
    finally:
        conn.close()

    print(f"✅ {len(df)} linhas retornadas | "
          f"{df['cod_evento'].nunique()} eventos únicos")
    return df


def agrupar_eventos(df: pd.DataFrame) -> list[dict]:
    """
    Agrupa o DataFrame (1 linha por registro) em uma lista de dicts,
    onde cada dict representa 1 evento com todos os seus registros.
    """
    df = df.drop_duplicates()
    df["data_hora"] = pd.to_datetime(df["data_hora"], dayfirst=True)

    eventos = []
    for cod, grp in df.groupby("cod_evento"):
        grp = grp.sort_values("data_hora")
        first = grp.iloc[0]

        inicio_rows  = grp[grp["desc_fato"] == "INÍCIO"]
        termino_rows = grp[grp["desc_fato"] == "TÉRMINO"]
        dt_inicio  = inicio_rows["data_hora"].min()  if not inicio_rows.empty  else grp["data_hora"].min()
        dt_termino = termino_rows["data_hora"].max() if not termino_rows.empty else pd.NaT

        timeline = []
        for _, row in grp.iterrows():
            rt = _limpar_texto(row["registro_tempos"])
            if rt:
                timeline.append({
                    "data_hora": row["data_hora"],
                    "texto":     rt,
                    "desc_fato": str(row["desc_fato"]) if pd.notna(row["desc_fato"]) else "",
                })

        eventos.append({
            "cod_evento":      cod,
            "numero_evento":   str(first["numero_evento"]) if pd.notna(first["numero_evento"]) else "",
            "num_fmt":         _fmt_num_evento(first["numero_evento"]),
            "instalacao":      str(first["instalacao"]) if pd.notna(first["instalacao"]) else "",
            "instalacao_fmt":  _fmt_instalacao(first["instalacao"], first["localizacao"]),
            "localizacao":     str(first["localizacao"]) if pd.notna(first["localizacao"]) else "",
            "resumo":          _limpar_texto(first["resumo"]) if pd.notna(first["resumo"]) else "",
            "causa":           _limpar_texto(first["causa"])  if pd.notna(first["causa"])  else "",
            "prot_atuada":     str(first["prot_atuada"])      if pd.notna(first["prot_atuada"]) else "",
            "prot_short":      _fmt_protecao_short(first["prot_atuada"]),
            "dt_inicio":       dt_inicio,
            "dt_termino":      dt_termino,
            "timeline":        timeline,
            "narrativa":       "",
        })

    eventos.sort(key=lambda e: e["dt_inicio"])
    return eventos


# ──────────────────────────────────────────────────────────
# Helpers internos
# ──────────────────────────────────────────────────────────

def _limpar_texto(t) -> str:
    if not isinstance(t, str):
        return str(t) if pd.notna(t) else ""
    return t.replace("_x000D_\n", "\n").replace("_x000D_", "\n").strip()


def _fmt_num_evento(numero_evento) -> str:
    """COG 2026/1832 → 1832/2026"""
    if not numero_evento or not isinstance(numero_evento, str):
        return "–"
    m = re.search(r"(\d{4})/(\d+)", numero_evento)
    return f"{m.group(2)}/{m.group(1)}" if m else str(numero_evento)


def _fmt_instalacao(instalacao, localizacao) -> str:
    """PEOL-AMP + C1 → AMP C1"""
    inst = re.sub(r"^(PEOL|SE|SU|LT)-", "", str(instalacao)).strip() if pd.notna(instalacao) else ""
    loc  = str(localizacao).strip() if pd.notna(localizacao) else ""
    return f"{inst} {loc}".strip()


def _fmt_protecao_short(prot) -> str:
    """'51N - Sobrecorrente...' → '51N'"""
    if not isinstance(prot, str):
        return "–"
    m = re.match(r"^([\w/]+)", prot.strip())
    return m.group(1) if m else prot.strip()


_COR_FASE_SI_CHART = {
    "Em Tempo Real": "categoricalLightBlue",
    "Em Pré Operação": "categoricalGreen",
}


def _cor_si_chart_por_fase(fase: str) -> str:
    return _COR_FASE_SI_CHART.get(fase.strip(), "neutral")


def buscar_si_chart_por_complexidade_fase(max_barras: int = 40) -> list[dict]:
    """
    Executa a agregação de SIs por natureza e fase operacional.
    Retorna lista de pontos {"x", "y", "color"} para Chart.HorizontalBar no Teams.
    """
    conn = psycopg2.connect(**DB_CONFIG)
    try:
        df = pd.read_sql_query(SQL_SI_COMPLEXIDADE_FASE, conn)
    finally:
        conn.close()

    if df.empty:
        return []

    pontos: list[dict] = []
    for _, row in df.iterrows():
        c = str(row["complexidade"]).strip() if pd.notna(row["complexidade"]) else ""
        fase = str(row["fase_operacional"]).strip() if pd.notna(row["fase_operacional"]) else ""
        try:
            n = int(row["qtde_sis"])
        except (TypeError, ValueError, KeyError):
            continue
        if n < 0:
            continue
        label = f"{c} — {fase}" if c and fase else (c or fase or "—")
        if len(label) > 120:
            label = label[:117] + "..."
        pontos.append({"x": label, "y": n, "color": _cor_si_chart_por_fase(fase)})

    pontos.sort(key=lambda p: p["y"], reverse=True)
    if len(pontos) > max_barras:
        pontos = pontos[:max_barras]
    return pontos


# ──────────────────────────────────────────────────────────
# Teste rápido de conexão
# ──────────────────────────────────────────────────────────

def testar_conexao():
    print("🔌 Testando conexão com o banco de dados...")
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        conn.close()
        print("✅ Conexão com o banco estabelecida com sucesso.")
    except Exception as e:
        print("❌ Falha ao conectar ao banco:")
        print(e)


if __name__ == "__main__":
    testar_conexao()
