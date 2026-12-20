"""Data Pilot: painel de vendas + conversa com os dados.  Rode com:  streamlit run app.py"""
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv

from src import metrics as m
from src.chat import ErroChat, conversar
from src.prepare import carregar_dados

load_dotenv()
st.set_page_config(page_title="Data Pilot", page_icon="📊", layout="wide")


@st.cache_data
def dados():
    return carregar_dados()


df = dados()
menu = st.sidebar.radio("Menu", ["Painel", "Conversa com os dados"])
st.sidebar.caption("O Python calcula; a IA só explica.")

# ------------------------------------------------------------------ PAINEL
if menu == "Painel":
    st.title("📊 Data Pilot: painel de vendas")
    categoria = st.selectbox("Categoria", ["Todas"] + sorted(df["categoria"].unique()))
    recorte = m.filtrar(df, categoria)

    c1, c2, c3 = st.columns(3)
    c1.metric("Receita total", m.brl(m.receita_total(recorte)))
    c2.metric("Pedidos", f"{m.total_pedidos(recorte):,}".replace(",", "."))
    c3.metric("Ticket médio", m.brl(m.ticket_medio(recorte)))
    c4, c5, c6 = st.columns(3)
    c4.metric("Clientes únicos", f"{m.clientes_unicos(recorte):,}".replace(",", "."))
    c5.metric("Taxa de cancelamento", m.pct(m.taxa_cancelamento(recorte)))
    c6.metric("Receita média por cliente", m.brl(m.receita_media_por_cliente(recorte)))

    mensal = m.receita_por_mes(recorte)
    fig = px.line(mensal, x="mes", y="receita", markers=True, title="Receita por mês",
                  labels={"mes": "Mês", "receita": "Receita (R$)"})
    st.plotly_chart(fig)

    top = m.top_cidades(recorte, 5).sort_values("receita")
    fig2 = px.bar(top, x="receita", y="cidade", orientation="h", title="Top 5 cidades por receita",
                  labels={"cidade": "Cidade", "receita": "Receita (R$)"})
    st.plotly_chart(fig2)

# ------------------------------------------------------------------ CHAT
else:
    st.title("💬 Converse com os dados")
    st.caption("Exemplos: “Qual a receita total?”, “Qual o ticket médio de Moda?”, "
               "“Quais as 3 cidades que mais vendem?”, “Qual a receita em março de 2025?”")

    if "historico" not in st.session_state:
        st.session_state.historico = []   # lista de {role, content, chamadas?}

    for msg in st.session_state.historico:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("chamadas"):
                with st.expander("Ferramentas usadas"):
                    for c in msg["chamadas"]:
                        st.code(f'{c["ferramenta"]}({c["argumentos"]})\n→ {c["resultado"]}', language="python")

    pergunta = st.chat_input("Pergunte algo sobre as vendas…")
    if pergunta:
        st.session_state.historico.append({"role": "user", "content": pergunta})
        with st.chat_message("user"):
            st.markdown(pergunta)
        with st.chat_message("assistant"):
            try:
                with st.spinner("Pensando…"):
                    texto_msgs = [{"role": x["role"], "content": x["content"]} for x in st.session_state.historico]
                    resposta, chamadas = conversar(texto_msgs, df)
                st.markdown(resposta or "_(o modelo não retornou texto)_")
                if chamadas:
                    with st.expander("Ferramentas usadas"):
                        for c in chamadas:
                            st.code(f'{c["ferramenta"]}({c["argumentos"]})\n→ {c["resultado"]}', language="python")
                st.session_state.historico.append({"role": "assistant", "content": resposta, "chamadas": chamadas})
            except ErroChat as erro:
                st.error(str(erro))
