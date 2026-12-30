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

    reais = reais.rename(columns={"Valor": "Real"})
    df_res = pd.merge(cats_plan, reais, on="Categoria", how="outer")
    df_res["Planejado"] = df_res["Planejado"].fillna(0.0)
    df_res["Real"] = df_res["Real"].fillna(0.0)

    if tipo == "Despesa":
        # Positivo = gastou menos que o planejado (bom)
        df_res["Diferença"] = df_res["Planejado"] - df_res["Real"]
    else:
        # Positivo = ganhou mais que o planejado (bom)
        df_res["Diferença"] = df_res["Real"] - df_res["Planejado"]

    return df_res


def colorir_diferenca(val):
    if val < 0:
        return "background-color: #FEE2E2; color: #7F1D1D; font-weight: 700;"
    elif val > 0:
        return "background-color: #DCFCE7; color: #064E3B; font-weight: 700;"
    return "color: #082921;"


# ==========================================
# CABEÇALHO E CARREGAMENTO
# ==========================================
st.title("💰 Planilha da Paz Financeira")

df_trans = carregar_transacoes()
df_plan = carregar_planejamento()

# Extrai saldo inicial
linha_saldo = df_plan[(df_plan["Tipo"] == "Config") & (df_plan["Categoria"] == "Saldo inicial")]
saldo_inicial = float(linha_saldo["Planejado"].iloc[0]) if not linha_saldo.empty else 0.0

# Listas de categorias atualizadas conforme a aba Planejamento
cats_despesas = df_plan[df_plan["Tipo"] == "Despesa"]["Categoria"].tolist() or CATEGORIAS_DESPESAS_PADRAO
cats_renda = df_plan[df_plan["Tipo"] == "Renda"]["Categoria"].tolist() or CATEGORIAS_RENDA_PADRAO

# Menu em 3 abas
aba_lancar, aba_resumo, aba_planejar = st.tabs([
    "➕ Lançar Gasto / Renda",
    "📊 Resumo & Conferência",
    "⚙️ Saldo Inicial & Planejamento"
])

# ==========================================
# ABA 1: LANÇAR GASTO OU RENDA
# ==========================================
with aba_lancar:
    st.subheader("Registrar novo lançamento")
    tipo_lancamento = st.radio(
        "Tipo de movimentação",
        ["Despesa", "Renda"],
        horizontal=True
    )

    categorias_disponiveis = cats_despesas if tipo_lancamento == "Despesa" else cats_renda

    # Inicializa o campo em 0,00
    if "valor_lanc_txt" not in st.session_state:
        st.session_state["valor_lanc_txt"] = "0,00"

    c1, c2 = st.columns(2)
    with c1:
        data_lanc = st.date_input("Data", value=date.today(), key="data_lanc_input")
        st.text_input(
            "Valor (R$) — digite só números (ex.: 150 → 1,50)",
            key="valor_lanc_txt",
            on_change=formatar_campo_centavos,
            args=("valor_lanc_txt",)
        )
        valor_lanc = texto_para_float_centavos(st.session_state["valor_lanc_txt"])
        st.caption(f"Valor considerado: **{fmt_brl(valor_lanc)}**")
    with c2:
        categoria_lanc = st.selectbox("Categoria", options=categorias_disponiveis, key="cat_lanc_input")
        descricao_lanc = st.text_input(
            "Descrição",
            placeholder="Ex.: Supermercado, Conta de luz, Salário...",
            key="desc_lanc_input"
        )

    if st.button("Salvar Lançamento", type="primary"):
        if valor_lanc <= 0:
            st.error("Informe um valor maior que R$ 0,00.")
        else:
            novo = pd.DataFrame([{
                "Data": data_lanc.strftime("%d/%m/%Y"),
                "Tipo": tipo_lancamento,
                "Valor": float(valor_lanc),
                "Descrição": descricao_lanc.strip() or categoria_lanc,
                "Categoria": categoria_lanc
            }])
            df_novo = pd.concat([df_trans, novo], ignore_index=True)
            try:
                salvar_transacoes(df_novo)
                st.session_state["valor_lanc_txt"] = "0,00"
                st.success(f"{tipo_lancamento} de **{fmt_brl(valor_lanc)}** ({categoria_lanc}) salva com sucesso!")
                st.rerun()
            except Exception as e:
                st.error(f"Erro ao salvar na planilha: {e}")

    categorias_disponiveis = cats_despesas if tipo_lancamento == "Despesa" else cats_renda

    with st.form("form_transacao", clear_on_submit=True):
        c1, c2 = st.columns(2)
        with c1:
            data_lanc = st.date_input("Data", value=date.today())
            valor_lanc = st.number_input("Valor (R$)", min_value=0.0, step=10.0, format="%.2f")
        with c2:
            categoria_lanc = st.selectbox("Categoria", options=categorias_disponiveis)
            descricao_lanc = st.text_input("Descrição", placeholder="Ex.: Supermercado, Conta de luz, Salário...")

        enviado = st.form_submit_button("Salvar Lançamento", type="primary")

        if enviado:
            if valor_lanc <= 0:
                st.error("Informe um valor maior que R$ 0,00.")
            else:
                novo = pd.DataFrame([{
                    "Data": data_lanc.strftime("%d/%m/%Y"),
                    "Tipo": tipo_lancamento,
                    "Valor": float(valor_lanc),
                    "Descrição": descricao_lanc.strip() or categoria_lanc,
                    "Categoria": categoria_lanc
                }])
                df_novo = pd.concat([df_trans, novo], ignore_index=True)
                try:
                    salvar_transacoes(df_novo)
                    st.success(f"{tipo_lancamento} de **{fmt_brl(valor_lanc)}** ({categoria_lanc}) salva com sucesso!")
                except Exception as e:
                    st.error(f"Erro ao salvar na planilha: {e}")

    st.divider()
    st.subheader("Últimos lançamentos registrados")
    if df_trans.empty:
        st.info("Nenhum lançamento cadastrado ainda.")
    else:
        df_ultimos = df_trans.iloc[::-1].head(10).copy()
        df_ultimos["Valor"] = df_ultimos["Valor"].apply(fmt_brl)
        st.dataframe(df_ultimos, use_container_width=True, hide_index=True)

# ==========================================
# ABA 2: RESUMO & CONFERÊNCIA
# ==========================================
with aba_resumo:
    col_t, col_b = st.columns([4, 1])
    with col_t:
        st.subheader("Resumo do Mês e Conferência")
    with col_b:
        if st.button("🔄 Atualizar valores", use_container_width=True):
            st.cache_data.clear()
            st.rerun()

    # Totais
    total_despesas_real = float(df_trans[df_trans["Tipo"] == "Despesa"]["Valor"].sum())
    total_renda_real = float(df_trans[df_trans["Tipo"] == "Renda"]["Valor"].sum())
    economia_mes = total_renda_real - total_despesas_real
    saldo_final = saldo_inicial + economia_mes

    total_despesas_plan = float(df_plan[df_plan["Tipo"] == "Despesa"]["Planejado"].sum())
    total_renda_plan = float(df_plan[df_plan["Tipo"] == "Renda"]["Planejado"].sum())

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Saldo Inicial", fmt_brl(saldo_inicial))
    k2.metric("Renda Real", fmt_brl(total_renda_real), delta=f"Plan: {fmt_brl(total_renda_plan)}")
    k3.metric("Despesas Reais", fmt_brl(total_despesas_real), delta=f"Plan: {fmt_brl(total_despesas_plan)}", delta_color="inverse")
    k4.metric("Saldo Final", fmt_brl(saldo_final), delta=f"Economia: {fmt_brl(economia_mes)}")

    st.divider()

    # Tabelas Planejado x Real x Diferença
    col_d, col_r = st.columns(2)
    with col_d:
        st.markdown("### Despesas por Categoria")
        df_res_desp = montar_resumo(df_trans, df_plan, "Despesa")
        st.dataframe(
            df_res_desp.style
            .format({"Planejado": fmt_brl, "Real": fmt_brl, "Diferença": fmt_brl})
            .map(colorir_diferenca, subset=["Diferença"]),
            use_container_width=True,
            hide_index=True
        )

    with col_r:
        st.markdown("### Renda por Categoria")
        df_res_renda = montar_resumo(df_trans, df_plan, "Renda")
        st.dataframe(
            df_res_renda.style
            .format({"Planejado": fmt_brl, "Real": fmt_brl, "Diferença": fmt_brl})
            .map(colorir_diferenca, subset=["Diferença"]),
            use_container_width=True,
            hide_index=True
        )

    st.divider()
    st.markdown("### Extrato Completo para Conferência")
    f1, f2, f3 = st.columns(3)
    with f1:
        f_tipo = st.multiselect("Filtrar por Tipo", options=["Despesa", "Renda"])
    with f2:
        todas_cats = sorted(df_trans["Categoria"].dropna().unique().tolist())
        f_cat = st.multiselect("Filtrar por Categoria", options=todas_cats)
    with f3:
        f_busca = st.text_input("Buscar descrição")

    df_conf = df_trans.copy()
    if f_tipo:
        df_conf = df_conf[df_conf["Tipo"].isin(f_tipo)]
    if f_cat:
        df_conf = df_conf[df_conf["Categoria"].isin(f_cat)]
    if f_busca:
        df_conf = df_conf[df_conf["Descrição"].str.contains(f_busca, case=False, na=False)]

    if df_conf.empty:
        st.info("Nenhum lançamento encontrado com esses filtros.")
    else:
        df_conf_exib = df_conf.iloc[::-1].copy()
        df_conf_exib["Valor"] = df_conf_exib["Valor"].apply(fmt_brl)
        st.dataframe(df_conf_exib, use_container_width=True, hide_index=True)

    st.divider()
    st.markdown("### ✏️ Editar ou Excluir Lançamento")

    if df_trans.empty:
        st.info("Não há lançamentos para editar ou excluir.")
    else:
        # Lista os lançamentos mais recentes primeiro, mantendo o ID original da linha
        opcoes_edicao = [
            f"ID {idx} | {row['Data']} | {row['Tipo']} | {fmt_brl(row['Valor'])} | {row['Categoria']} — {row['Descrição']}"
            for idx, row in df_trans.iloc[::-1].iterrows()
        ]
        escolha = st.selectbox(
            "Selecione o lançamento que deseja corrigir ou remover:",
            options=opcoes_edicao,
            key="sel_editar_transacao"
        )
        idx_sel = int(escolha.split(" | ")[0].replace("ID ", ""))
        item_atual = df_trans.loc[idx_sel]

        # Converte a data salva para o formato date_input
        try:
            data_atual_obj = datetime.strptime(str(item_atual["Data"]).strip(), "%d/%m/%Y").date()
        except ValueError:
            data_atual_obj = date.today()

        tipo_atual = str(item_atual["Tipo"]) if str(item_atual["Tipo"]) in ["Despesa", "Renda"] else "Despesa"
        idx_tipo = 0 if tipo_atual == "Despesa" else 1

        c_e1, c_e2 = st.columns(2)
        with c_e1:
            edit_data = st.date_input("Data", value=data_atual_obj, key=f"ed_data_{idx_sel}")
            edit_tipo = st.radio("Tipo", ["Despesa", "Renda"], index=idx_tipo, horizontal=True, key=f"ed_tipo_{idx_sel}")
            edit_valor = st.number_input("Valor (R$)", min_value=0.0, value=float(item_atual["Valor"]), step=10.0, format="%.2f", key=f"ed_val_{idx_sel}")
        with c_e2:
            cats_ed = cats_despesas if edit_tipo == "Despesa" else cats_renda
            cat_atual = str(item_atual["Categoria"])
            idx_cat = cats_ed.index(cat_atual) if cat_atual in cats_ed else 0
            edit_cat = st.selectbox("Categoria", options=cats_ed, index=idx_cat, key=f"ed_cat_{idx_sel}")
            edit_desc = st.text_input("Descrição", value=str(item_atual["Descrição"]), key=f"ed_desc_{idx_sel}")

        col_btn_salvar, col_btn_excluir = st.columns([1, 1])

        with col_btn_salvar:
            if st.button("💾 Salvar Alteração", type="primary", use_container_width=True):
                if edit_valor <= 0:
                    st.error("Informe um valor maior que R$ 0,00.")
                else:
                    for col in ["Data", "Tipo", "Descrição", "Categoria"]:
                        df_trans[col] = df_trans[col].fillna("").astype(str)

                    df_trans.at[idx_sel, "Data"] = edit_data.strftime("%d/%m/%Y")
                    df_trans.at[idx_sel, "Tipo"] = str(edit_tipo)
                    df_trans.at[idx_sel, "Valor"] = float(edit_valor)
                    df_trans.at[idx_sel, "Categoria"] = str(edit_cat)
                    df_trans.at[idx_sel, "Descrição"] = str(edit_desc).strip() or str(edit_cat)

                    try:
                        salvar_transacoes(df_trans)
                        st.success(f"Lançamento **ID {idx_sel}** atualizado com sucesso!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Erro ao atualizar na planilha: {e}")

        with col_btn_excluir:
            confirmar_exclusao = st.checkbox("Confirmar exclusão deste lançamento", key=f"conf_del_{idx_sel}")
            if st.button("🗑️ Excluir Lançamento", disabled=not confirmar_exclusao, use_container_width=True):
                df_sem_item = df_trans.drop(index=idx_sel).reset_index(drop=True)
                try:
                    salvar_transacoes(df_sem_item)
                    st.success(f"Lançamento **ID {idx_sel}** excluído com sucesso!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Erro ao excluir na planilha: {e}")
                    
# ==========================================
# ABA 3: SALDO INICIAL & PLANEJAMENTO
# ==========================================
with aba_planejar:
    st.subheader("Configurar Saldo Inicial e Metas Planejadas")
    st.caption("Edite os valores abaixo e clique em **Salvar Planejamento** para atualizar a aba Resumo automaticamente.")

    novo_saldo_inicial = st.number_input(
        "Saldo inicial do mês (R$)",
        value=float(saldo_inicial),
        step=100.0,
        format="%.2f"
    )

    c_pd, c_pr = st.columns(2)
    with c_pd:
        st.markdown("#### Planejamento de Despesas")
        df_edit_desp = df_plan[df_plan["Tipo"] == "Despesa"][["Categoria", "Planejado"]].reset_index(drop=True)
        df_edit_desp = st.data_editor(
            df_edit_desp,
            use_container_width=True,
            hide_index=True,
            num_rows="dynamic",
            key="editor_despesas"
        )

    with c_pr:
        st.markdown("#### Planejamento de Renda")
        df_edit_renda = df_plan[df_plan["Tipo"] == "Renda"][["Categoria", "Planejado"]].reset_index(drop=True)
        df_edit_renda = st.data_editor(
            df_edit_renda,
            use_container_width=True,
            hide_index=True,
            num_rows="dynamic",
            key="editor_renda"
        )

    if st.button("Salvar Planejamento", type="primary"):
        df_cfg = pd.DataFrame([{"Tipo": "Config", "Categoria": "Saldo inicial", "Planejado": float(novo_saldo_inicial)}])
        df_edit_desp["Tipo"] = "Despesa"
        df_edit_renda["Tipo"] = "Renda"

        df_plan_final = pd.concat(
            [df_cfg, df_edit_desp[COL_PLANEJAMENTO], df_edit_renda[COL_PLANEJAMENTO]],
            ignore_index=True
        )
        df_plan_final["Planejado"] = pd.to_numeric(df_plan_final["Planejado"], errors="coerce").fillna(0.0)
        try:
            salvar_planejamento(df_plan_final)
            st.success("Saldo inicial e planejamento salvos com sucesso!")
        except Exception as e:
            st.error(f"Erro ao salvar planejamento: {e}")
