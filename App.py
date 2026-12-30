import streamlit as st
from streamlit_gsheets import GSheetsConnection
import pandas as pd
from datetime import date, datetime

st.set_page_config(
    page_title="Planilha da Paz Financeira",
    page_icon="💰",
    layout="wide"
)

# ==========================================
# CSS PERSONALIZADO (Paleta verde + Alto contraste)
# ==========================================
st.markdown("""
<style>
    .stApp {
        background-color: #EEF4F2;
        color: #082921;
    }
    .block-container {
        padding-top: 1.8rem;
        padding-bottom: 2.5rem;
        max-width: 1200px;
    }

    h1, h2, h3, h4, p, label, li {
        color: #082921;
    }
    [data-testid="stWidgetLabel"] p,
    [data-testid="stWidgetLabel"] label {
        color: #082921 !important;
        font-weight: 600 !important;
    }

    /* Cartões de KPI */
    [data-testid="stMetric"] {
        background-color: #FFFFFF !important;
        border: 1px solid #C8DDD7 !important;
        border-radius: 12px !important;
        padding: 16px 20px !important;
        box-shadow: 0 2px 5px rgba(10, 54, 44, 0.05) !important;
    }
    [data-testid="stMetricLabel"] p {
        font-size: 0.92rem !important;
        color: #0A362C !important;
        font-weight: 600 !important;
    }
    [data-testid="stMetricValue"] {
        font-size: 1.85rem !important;
        color: #041A15 !important;
        font-weight: 800 !important;
    }

    /* Correção do fundo preto nos textos pequenos (Plan / Economia) dos KPIs */
    [data-testid="stMetricDelta"] {
        background-color: #E6F4EF !important;
        border-radius: 6px !important;
        padding: 2px 8px !important;
        width: fit-content !important;
    }
    [data-testid="stMetricDelta"] * {
        color: #064E3B !important;
        fill: #064E3B !important;
        font-weight: 600 !important;
    }

    /* Botão principal */
    .stButton > button[kind="primary"],
    .stFormSubmitButton > button {
        background-color: #0A362C !important;
        color: #FFFFFF !important;
        border: none !important;
        font-weight: 600 !important;
        border-radius: 8px !important;
    }
    .stButton > button[kind="primary"]:hover,
    .stFormSubmitButton > button:hover {
        background-color: #135344 !important;
    }
    .stButton > button[kind="primary"] *,
    .stFormSubmitButton > button * {
        color: #FFFFFF !important;
    }

    /* Botão secundário (Atualizar valores) */
    .stButton > button:not([kind="primary"]) {
        background-color: #FFFFFF !important;
        color: #0A362C !important;
        border: 1px solid #0A362C !important;
        font-weight: 600 !important;
        border-radius: 8px !important;
    }

    /* Abas */
    .stTabs [data-baseweb="tab-list"] {
        gap: 20px;
        border-bottom: 2px solid #C8DDD7;
    }
    .stTabs [data-baseweb="tab"] p {
        color: #082921 !important;
        font-weight: 600 !important;
        font-size: 1rem !important;
    }
    .stTabs [aria-selected="true"] {
        border-bottom: 3px solid #0A362C !important;
    }

    /* Campos de formulário e menus suspensos (PC e celular) */
    input, textarea, select {
        color: #041A15 !important;
        background-color: #FFFFFF !important;
    }
    div[data-baseweb="select"] > div,
    div[data-baseweb="popover"],
    div[data-baseweb="popover"] > div,
    ul[data-baseweb="menu"],
    div[role="listbox"],
    li[role="option"] {
        background-color: #FFFFFF !important;
        color: #082921 !important;
    }
    li[role="option"]:hover,
    li[role="option"][aria-selected="true"] {
        background-color: #D1FAE5 !important;
        color: #041A15 !important;
    }

    /* Etiquetas (tags) do multiselect com alto contraste */
    [data-baseweb="tag"] {
        background-color: #0A362C !important;
    }
    [data-baseweb="tag"] * {
        color: #FFFFFF !important;
        fill: #FFFFFF !important;
    }
</style>
""", unsafe_allow_html=True)

# ==========================================
# CONFIGURAÇÕES E CATEGORIAS DA PLANILHA
# ==========================================
ABA_TRANSACOES = "Transacoes"
ABA_PLANEJAMENTO = "Planejamento"

COL_TRANSACOES = ["Data", "Tipo", "Valor", "Descrição", "Categoria"]
COL_PLANEJAMENTO = ["Tipo", "Categoria", "Planejado"]

CATEGORIAS_DESPESAS_PADRAO = [
    "Alimentação",
    "Presentes",
    "Saúde",
    "Moradia",
    "Transporte",
    "Pessoal",
    "Animais de estimação",
    "Serviços de utilidade pública",
    "Viagens",
    "Débito",
    "Outros",
    "Categoria personalizada 1",
    "Categoria personalizada 2",
    "Categoria personalizada 3",
]

CATEGORIAS_RENDA_PADRAO = [
    "Poupança",
    "Pagamento",
    "Bônus",
    "Juros",
    "Outros",
    "Categoria personalizada",
]

# Conexão com o Google Sheets
conn = st.connection("gsheets", type=GSheetsConnection)


def fmt_brl(valor):
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def texto_para_float_centavos(texto):
    """Converte apenas os dígitos digitados em reais (ex.: '125' -> 1.25)."""
    digitos = "".join(ch for ch in str(texto) if ch.isdigit())
    if not digitos:
        return 0.0
    return int(digitos) / 100.0


def formatar_campo_centavos(chave_session):
    """Callback que move a vírgula automaticamente a partir dos centavos."""
    texto_atual = st.session_state.get(chave_session, "")
    valor_float = texto_para_float_centavos(texto_atual)
    st.session_state[chave_session] = (
        f"{valor_float:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    )


def carregar_transacoes():
    try:
        df = conn.read(worksheet=ABA_TRANSACOES, ttl=0)
    except Exception:
        return pd.DataFrame(columns=COL_TRANSACOES)

    if df is None or df.empty:
        return pd.DataFrame(columns=COL_TRANSACOES)

    df = df.dropna(how="all")
    for col in COL_TRANSACOES:
        if col not in df.columns:
            df[col] = ""

    df["Data"] = df["Data"].fillna("").astype(str)
    df["Tipo"] = df["Tipo"].fillna("Despesa").astype(str)
    df["Descrição"] = df["Descrição"].fillna("").astype(str)
    df["Categoria"] = df["Categoria"].fillna("Outros").astype(str)
    df["Valor"] = pd.to_numeric(df["Valor"], errors="coerce").fillna(0.0)
    return df[COL_TRANSACOES]


def salvar_transacoes(df_atualizado):
    conn.update(worksheet=ABA_TRANSACOES, data=df_atualizado)
    st.cache_data.clear()


def carregar_planejamento():
    base_linhas = (
        [{"Tipo": "Config", "Categoria": "Saldo inicial", "Planejado": 0.0}]
        + [{"Tipo": "Despesa", "Categoria": c, "Planejado": 0.0} for c in CATEGORIAS_DESPESAS_PADRAO]
        + [{"Tipo": "Renda", "Categoria": c, "Planejado": 0.0} for c in CATEGORIAS_RENDA_PADRAO]
    )
    df_padrao = pd.DataFrame(base_linhas)

    try:
        df = conn.read(worksheet=ABA_PLANEJAMENTO, ttl=0)
    except Exception:
        return df_padrao

    if df is None or df.empty:
        return df_padrao

    df = df.dropna(how="all")
    for col in COL_PLANEJAMENTO:
        if col not in df.columns:
            df[col] = ""

    df["Tipo"] = df["Tipo"].fillna("").astype(str)
    df["Categoria"] = df["Categoria"].fillna("").astype(str)
    df["Planejado"] = pd.to_numeric(df["Planejado"], errors="coerce").fillna(0.0)
    return df[COL_PLANEJAMENTO]


def salvar_planejamento(df_plan):
    conn.update(worksheet=ABA_PLANEJAMENTO, data=df_plan)
    st.cache_data.clear()


def montar_resumo(df_trans, df_plan, tipo):
    cats_plan = df_plan[df_plan["Tipo"] == tipo][["Categoria", "Planejado"]].copy()
    if tipo == "Despesa":
        reais = df_trans[df_trans["Tipo"] == "Despesa"].groupby("Categoria", as_index=False)["Valor"].sum()
    else:
        reais = df_trans[df_trans["Tipo"] == "Renda"].groupby("Categoria", as_index=False)["Valor"].sum()

    reais = reais.rename(columns={"
