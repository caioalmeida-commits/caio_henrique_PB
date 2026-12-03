import altair as alt
import streamlit as st
from utils import carregar_atipicas, carregar_contratacoes, exigir_api

exigir_api()

st.title("🚩 Contratações Atípicas")
st.caption("Valor estimado muito acima do padrão da mesma modalidade (z-score modificado do logaritmo do valor maior que 3,5).")
st.warning("Sinalização não significa irregularidade. A regra compara objetos diferentes dentro da mesma modalidade: confira sempre a fonte no PNCP.")

atipicas = carregar_atipicas()
base = carregar_contratacoes()

opcoes = sorted(atipicas["modalidade"].unique())
modalidades = st.multiselect("Modalidade", opcoes, default=opcoes)
filtradas = atipicas[atipicas["modalidade"].isin(modalidades)]

c1, c2, c3 = st.columns(3)
c1.metric("Sinalizadas", len(filtradas))
c2.metric("Parte da base", f"{len(atipicas) / len(base):.2%}")
c3.metric("Órgãos distintos", filtradas["orgao"].nunique())

if filtradas.empty:
    st.info("Nenhuma contratação para o filtro atual.")
    st.stop()

st.altair_chart(
    alt.Chart(filtradas)
    .mark_circle(size=70)
    .encode(
        x=alt.X("data_publicacao:T", title="Data de publicação"),
        y=alt.Y("valor_estimado:Q", scale=alt.Scale(type="log"), title="Valor estimado (R$, escala log)"),
        color=alt.Color("modalidade:N", title="Modalidade"),
        tooltip=["orgao", "modalidade", alt.Tooltip("valor_estimado:Q", format=",.2f"), "vezes_a_mediana"],
    )
    .interactive(),
    use_container_width=True,
)

st.subheader("Explicação de uma contratação")
escolhida = st.selectbox(
    "Contratação",
    filtradas.index,
    format_func=lambda i: f"{filtradas.at[i, 'orgao']} | R$ {filtradas.at[i, 'valor_estimado']:,.2f} | {filtradas.at[i, 'id_contratacao']}",
)
linha = filtradas.loc[escolhida]
st.info(linha["explicacao"].replace("$", "\\$"))
origem = "frase do modelo Qwen3-0.6B, conferida por código" if linha["origem_frase"] == "modelo" else "começo do objeto original (a frase do modelo foi reprovada na conferência)"
st.caption(f"Os valores são calculados pelo código. Descrição do objeto: {origem}.")
with st.expander("Objeto completo"):
    st.write(linha["objeto"])
st.link_button("Abrir no PNCP", linha["url"])

st.subheader("Todas as sinalizadas")
st.dataframe(
    filtradas[["data_publicacao", "orgao", "modalidade", "valor_estimado", "vezes_a_mediana", "objeto", "url"]],
    use_container_width=True,
    hide_index=True,
    column_config={"url": st.column_config.LinkColumn("PNCP", display_text="abrir")},
)
st.download_button("⬇️ Baixar sinalizadas (CSV)", filtradas.to_csv(index=False).encode("utf-8"), "contratacoes_atipicas.csv", "text/csv")
