from __future__ import annotations

import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

# Permite `streamlit run dashboard.py` sem instalar pacote
ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from finance_core.agent import run_agent, run_simple_context
from finance_core.config import CURRENCY_SYMBOL, FINANCE_DB_PATH, OLLAMA_BASE_URL, OLLAMA_MODEL
from finance_core.database import get_session, init_db
from finance_core.models import Account, Category, TransactionKind
from finance_core import services as svc


def init_app():
    init_db()
    with get_session() as s:
        svc.seed_if_empty(s)


def fmt_money(x: float | Decimal) -> str:
    v = float(x)
    return f"{CURRENCY_SYMBOL} {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


st.set_page_config(
    page_title="Controle financeiro",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


init_app()


with st.sidebar:
    st.header("Período")
    today = date.today()
    year = st.number_input("Ano", min_value=2000, max_value=today.year + 1, value=today.year, step=1)
    _meses = (
        "Janeiro",
        "Fevereiro",
        "Março",
        "Abril",
        "Maio",
        "Junho",
        "Julho",
        "Agosto",
        "Setembro",
        "Outubro",
        "Novembro",
        "Dezembro",
    )
    month = st.selectbox(
        "Mês",
        options=list(range(1, 13)),
        format_func=lambda m: _meses[m - 1],
        index=today.month - 1,
    )
    st.divider()
    with get_session() as _sc:
        n_mes = svc.count_transactions_in_month(_sc, year, month)
    st.metric("Lançamentos no mês selecionado", n_mes)
    st.caption(f"O período do **Dashboard** e das abas segue o mês/ano acima. Confira se coincide com a data do lançamento.")
    with st.expander("Ficheiro de dados (SQLite)"):
        st.code(str(FINANCE_DB_PATH.resolve()), language="text")
    st.divider()
    st.caption(f"Ollama: `{OLLAMA_MODEL}` @ {OLLAMA_BASE_URL}")
    st.caption("Defina `OLLAMA_MODEL` e `OLLAMA_BASE_URL` no arquivo `.env` se necessário.")

periodo_str = f"{year}-{month:02d}"
period_key = f"{year}_{month}"

if "chat_msgs" not in st.session_state:
    st.session_state.chat_msgs = []

page = st.radio(
    "Navegação",
    [
        "Dashboard",
        "Transações",
        "Contas",
        "Categorias",
        "Orçamentos",
        "Assistente (Ollama + LangChain)",
    ],
    horizontal=True,
    label_visibility="collapsed",
)

st.title("Controle financeiro pessoal")


if page == "Dashboard":
    st.caption(f"Visualização do período **{periodo_str}** (altere na barra lateral).")
    with get_session() as s:
        ms = svc.month_summary(s, year, month)
        total_bal = svc.total_balance_all_accounts(s)
        exp_cat = svc.expense_by_category_month(s, year, month)
        inc_cat = svc.income_by_category_month(s, year, month)
        dail = svc.daily_net_series(s, year, month)
        hist = svc.last_n_months_summaries(s, 6)
        last_tx = svc.recent_transactions(s, 12)
        budget_rows = svc.budgets_vs_actual(s, year, month)
        parc_this_month = svc.installment_activity_in_month(s, year, month)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Saldo consolidado", fmt_money(total_bal))
    c2.metric("Receitas no mês", fmt_money(ms.income))
    c3.metric("Despesas no mês", fmt_money(ms.expense))
    c4.metric("Resultado no mês", fmt_money(ms.balance_flow))

    st.subheader("Distribuição do mês")
    col_a, col_b = st.columns(2)
    with col_a:
        if exp_cat:
            df_e = pd.DataFrame(exp_cat)
            fig_p = px.pie(
                df_e,
                names="categoria",
                values="total",
                color="categoria",
                color_discrete_map={r["categoria"]: r["cor"] for r in exp_cat},
                hole=0.45,
                title="Despesas por categoria",
            )
            fig_p.update_traces(textposition="inside", textinfo="percent+label")
            st.plotly_chart(fig_p, use_container_width=True)
        else:
            st.info("Sem despesas neste mês para o gráfico.")

    with col_b:
        if inc_cat:
            df_i = pd.DataFrame(inc_cat)
            fig_i = px.bar(
                df_i,
                x="categoria",
                y="total",
                color="categoria",
                color_discrete_map={r["categoria"]: r["cor"] for r in inc_cat},
                title="Receitas por categoria",
            )
            fig_i.update_layout(showlegend=False)
            st.plotly_chart(fig_i, use_container_width=True)
        else:
            st.info("Sem receitas neste mês para o gráfico.")

    st.subheader("Fluxo diário (líquido acumulado)")
    if not dail.empty and dail["liquido_acumulado"].abs().sum() > 0:
        fig_l = go.Figure()
        fig_l.add_trace(
            go.Scatter(
                x=dail["data"],
                y=dail["liquido_acumulado"],
                mode="lines",
                fill="tozeroy",
                name="Acumulado",
            )
        )
        fig_l.update_layout(margin=dict(l=10, r=10, t=40, b=10), yaxis_title="R$")
        st.plotly_chart(fig_l, use_container_width=True)
    else:
        st.caption("Sem movimentação suficiente para a linha acumulada.")

    st.subheader("Últimos meses")
    if not hist.empty:
        fig_h = px.bar(
            hist,
            x="periodo",
            y=["receitas", "despesas"],
            barmode="group",
            title="Receitas x despesas (6 meses)",
        )
        st.plotly_chart(fig_h, use_container_width=True)

        fig_r = px.line(hist, x="periodo", y="resultado", markers=True, title="Resultado mensal")
        st.plotly_chart(fig_r, use_container_width=True)

    st.subheader("Orçamento x realizado")
    if budget_rows:
        df_b = pd.DataFrame(budget_rows)
        fig_bg = px.bar(
            df_b,
            x="categoria",
            y=["limite", "gasto"],
            barmode="group",
            title="Limite vs gasto",
        )
        st.plotly_chart(fig_bg, use_container_width=True)
    else:
        st.caption("Nenhum orçamento cadastrado para este mês.")

    st.subheader("Parcelamentos (vencimento neste mês)")
    if parc_this_month:
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "Parcela": p["parcela_este_mes"],
                        "Vencimento": p["vencimento"],
                        "Valor mês": p["valor_este_mes"],
                        "Total compra": p["total_geral"],
                        "Nº parc.": p["n_parcelas"],
                        "Conta": p["conta"],
                        "Categoria": p["categoria"],
                        "Descrição": p["resumo"],
                    }
                    for p in parc_this_month
                ]
            ),
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.caption("Nenhuma parcela com vencimento neste mês.")

    st.subheader("Últimas transações")
    if last_tx:
        rows = []
        for t in last_tx:
            rows.append(
                {
                    "Data": t.occurred_on,
                    "Conta": t.account.name,
                    "Categoria": t.category.name if t.category else "",
                    "Tipo": "Receita" if t.kind == TransactionKind.INCOME.value else "Despesa",
                    "Parcela": f"{t.installment_n}/{t.installment_of}"
                    if (t.installment_n and t.installment_of)
                    else "",
                    "Valor": float(t.amount),
                    "Descrição": (t.description or "").split("[Parcela")[0].strip() or (t.description or ""),
                }
            )
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    else:
        st.caption("Sem transações.")


elif page == "Transações":
    with get_session() as s:
        accounts = svc.list_accounts(s)
        categories = svc.list_categories(s)
        start, end = svc._month_bounds(year, month)
        txs = svc.transactions_in_range(s, start, end)

    if not accounts:
        st.warning("Cadastre ao menos uma conta na aba **Contas**.")
    st.subheader("Nova transação")
    if accounts:
        with st.form("add_tx", clear_on_submit=True):
            c1, c2, c3 = st.columns(3)
            acc = c1.selectbox("Conta", options=accounts, format_func=lambda a: a.name)
            kind = c2.selectbox("Tipo", options=[TransactionKind.INCOME.value, TransactionKind.EXPENSE.value])
            cats = [c for c in categories if c.kind == kind]
            if not cats:
                st.error("Não há categoria para este tipo. Cadastre em **Categorias**.")
                cat = None
            else:
                cat = c3.selectbox("Categoria", options=cats, format_func=lambda c: c.name)
            v1, v2, v3, v4 = st.columns(4)
            nparc = v1.number_input("Parcelas", min_value=1, max_value=60, value=1, step=1)
            amount = v2.number_input(
                "Valor (total se parcelado)" if nparc > 1 else "Valor",
                min_value=0.01,
                value=10.0,
                step=0.01,
            )
            od = v3.date_input("1ª data / única", value=date.today())
            desc = v4.text_input("Descrição", "")
            submitted = st.form_submit_button("Salvar")
            if submitted and cat is not None:
                with get_session() as s2:
                    if nparc <= 1:
                        svc.add_transaction(
                            s2,
                            account_id=acc.id,
                            category_id=cat.id,
                            amount=Decimal(str(amount)),
                            kind=kind,
                            occurred_on=od,
                            description=desc or None,
                        )
                        st.success("Transação registrada.")
                    else:
                        svc.add_installment_series(
                            s2,
                            acc.id,
                            cat.id,
                            Decimal(str(amount)),
                            kind,
                            od,
                            int(nparc),
                            desc or None,
                        )
                        st.success(f"{int(nparc)} parcelas registradas (valor total R$ {amount:.2f}).")
                st.rerun()

    st.subheader(f"Transações em {periodo_str}")
    if txs:
        for t in txs:
            cols = st.columns([3, 1, 1])
            with cols[0]:
                tipo = "Receita" if t.kind == TransactionKind.INCOME.value else "Despesa"
                catn = t.category.name if t.category else "—"
                par_badge = (
                    f" **`[{t.installment_n}/{t.installment_of}]`**"
                    if (t.installment_n and t.installment_of)
                    else ""
                )
                desc_short = (t.description or "").split("[Parcela")[0].strip() or (t.description or "")
                st.write(
                    f"**{t.occurred_on}** · {t.account.name} · **{tipo}** · {catn}{par_badge} · **{fmt_money(t.amount)}** — {desc_short}"
                )
            with cols[1]:
                if st.button("Excluir", key=f"del_{t.id}_{period_key}"):
                    with get_session() as sd:
                        svc.delete_transaction(sd, t.id)
                    st.rerun()
            with cols[2]:
                if t.installment_group_id:
                    if st.button(
                        "Excluir todas",
                        key=f"dall_{t.id}_{period_key}",
                        help="Remove todas as parcelas deste parcelamento",
                    ):
                        with get_session() as sd:
                            svc.delete_installment_group(sd, t.installment_group_id)
                        st.rerun()
    else:
        st.info("Nenhuma transação neste mês.")


elif page == "Contas":
    st.subheader("Nova conta")
    with st.form("add_acc"):
        n1, n2, n3, n4 = st.columns(4)
        name = n1.text_input("Nome")
        at = n2.selectbox(
            "Tipo",
            options=["checking", "savings", "credit", "cash", "investment"],
            format_func=lambda x: {"checking": "Corrente", "savings": "Poupança", "credit": "Crédito", "cash": "Dinheiro", "investment": "Investimento"}.get(x, x),
        )
        bal = n3.number_input("Saldo inicial", value=0.0, step=0.01)
        inst = n4.text_input("Instituição", "")
        if st.form_submit_button("Criar conta") and name.strip():
            with get_session() as s:
                s.add(
                    Account(
                        name=name.strip(),
                        account_type=at,
                        initial_balance=Decimal(str(bal)),
                        institution=inst or None,
                    )
                )
            st.success("Conta criada.")
            st.rerun()

    with get_session() as s:
        accs = svc.list_accounts(s)
    st.subheader("Contas e saldo atual")
    rows = []
    for a in accs:
        with get_session() as s2:
            bal = svc.account_balance(s2, a)
        rows.append(
            {
                "Nome": a.name,
                "Tipo": a.account_type,
                "Saldo atual": float(bal),
                "Instituição": a.institution or "",
            }
        )
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)


elif page == "Categorias":
    st.subheader("Nova categoria")
    with st.form("add_cat"):
        c1, c2, c3 = st.columns(3)
        cn = c1.text_input("Nome da categoria")
        ck = c2.selectbox("Natureza", options=[TransactionKind.INCOME.value, TransactionKind.EXPENSE.value])
        col = c3.color_picker("Cor", value="#64748b")
        if st.form_submit_button("Criar") and cn.strip():
            with get_session() as s:
                s.add(Category(name=cn.strip(), kind=ck, color=col))
            st.success("Categoria criada.")
            st.rerun()

    with get_session() as s:
        cats = svc.list_categories(s)
    st.subheader("Categorias cadastradas")
    rows = [{"Nome": c.name, "Tipo": c.kind, "Cor": c.color or ""} for c in cats]
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)


elif page == "Orçamentos":
    with get_session() as s:
        exp_cats = [c for c in svc.list_categories(s) if c.kind == TransactionKind.EXPENSE.value]
    if not exp_cats:
        st.warning("Cadastre categorias de despesa antes de definir orçamentos.")
    else:
        st.subheader(f"Limite para {periodo_str}")
        with st.form("budget_form"):
            bc = st.selectbox("Categoria de despesa", options=exp_cats, format_func=lambda c: c.name)
            lim = st.number_input("Limite (R$)", min_value=0.01, value=500.0, step=10.0)
            if st.form_submit_button("Salvar orçamento"):
                with get_session() as s2:
                    svc.upsert_budget(s2, bc.id, year, month, Decimal(str(lim)))
                st.success("Orçamento salvo.")
                st.rerun()

        with get_session() as s3:
            bva = svc.budgets_vs_actual(s3, year, month)
        if bva:
            st.subheader("Acompanhamento")
            st.dataframe(pd.DataFrame(bva), use_container_width=True, hide_index=True)
        else:
            st.caption("Nenhum orçamento para este mês.")


elif page == "Assistente (Ollama + LangChain)":
    st.subheader("Chat com seus dados (ferramentas LangChain + modelo local)")
    mode = st.radio(
        "Modo",
        ["Agente (ferramentas)", "Somente contexto (mais compatível)"],
        horizontal=True,
    )
    if mode.startswith("Somente"):
        st.warning(
            "**Somente contexto** não grava no banco. Para **cadastrar transações** use **Agente (ferramentas)** "
            "e confira na resposta a linha **«Confirmado no sistema»** ou **«OK: … registrada»**."
        )
    if st.button("Limpar conversa"):
        st.session_state.chat_msgs = []
        st.rerun()

    for role, text in st.session_state.chat_msgs:
        with st.chat_message(role):
            st.markdown(text)

    user_q = st.chat_input("Pergunte ou peça para registrar algo (ex.: 'qual meu saldo', 'resumo de 2026-03')...")
    if user_q:
        st.session_state.chat_msgs.append(("user", user_q))
        with get_session() as sctx:
            ctx = svc.dashboard_context_text(sctx, year, month)
        try:
            if mode.startswith("Agente"):
                reply = run_agent(f"Período de referência do usuário na tela: {periodo_str}. " + user_q)
            else:
                reply = run_simple_context(
                    f"Período de referência: {periodo_str}. " + user_q,
                    ctx,
                )
        except Exception as e:
            reply = f"Erro ao chamar o Ollama/LangChain: {e}\n\nTente o modo **Somente contexto** ou verifique se o Ollama está rodando."
        st.session_state.chat_msgs.append(("assistant", reply))
        st.rerun()
