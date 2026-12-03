import altair as alt
import pandas as pd
import streamlit as st
from utils import carregar_contratacoes, exigir_api, reais_curto

NOMES = {"modalidade": "Modalidade", "municipio": "Município", "orgao": "Órgão"}

exigir_api()

st.title("Estatísticas e Gráficos")
st.caption("Indicadores calculados a partir das contratações da API.")

df = carregar_contratacoes()

c1, c2, c3, c4 = st.columns(4)
c1.metric("Contratações", len(df))
c2.metric("Valor total", reais_curto(df["valor_estimado"].sum()))
c3.metric("Valor médio", reais_curto(df["valor_estimado"].mean()))
c4.metric("Valor mediano", reais_curto(df["valor_estimado"].median()))

sem_disputa = df["modalidade"].isin(["Dispensa", "Inexigibilidade"])
maiores = df.groupby("orgao")["valor_estimado"].sum().nlargest(10).sum()
c1, c2 = st.columns(2)
c1.metric("Dispensa e inexigibilidade (quantidade)", f"{sem_disputa.mean():.1%}")
c2.metric("Valor nos 10 maiores órgãos", f"{maiores / df['valor_estimado'].sum():.1%}")

st.subheader("Valor ou quantidade por categoria")
col_a, col_b = st.columns(2)
dimensao = col_a.selectbox("Agrupar por", list(NOMES), format_func=NOMES.get)
metrica = col_b.radio("Métrica", ["Valor total (R$)", "Quantidade"], horizontal=True)

if metrica == "Quantidade":
    agrupado = df.groupby(dimensao).size().reset_index(name="valor")
else:
    agrupado = df.groupby(dimensao)["valor_estimado"].sum().reset_index(name="valor")
agrupado = agrupado.sort_values("valor", ascending=False).head(15)

st.altair_chart(
    alt.Chart(agrupado)
    .mark_bar()
    .encode(
        x=alt.X("valor:Q", title=metrica),
        y=alt.Y(f"{dimensao}:N", sort="-x", title=None, axis=alt.Axis(labelLimit=320)),
        tooltip=[
            alt.Tooltip(f"{dimensao}:N", title=NOMES[dimensao]),
            alt.Tooltip("valor:Q", title=metrica, format=",.2f"),
        ],
    )
    .interactive(),
    use_container_width=True,
)

st.subheader("Valor estimado por data de publicação")
por_dia = df.groupby("data_publicacao")["valor_estimado"].sum().reset_index()
st.altair_chart(
    alt.Chart(por_dia)
    .mark_line(point=True)
    .encode(
        x=alt.X("data_publicacao:T", title="Data de publicação"),
        y=alt.Y("valor_estimado:Q", title="Valor total (R$)"),
        tooltip=[
            alt.Tooltip("data_publicacao:T", title="Data"),
            alt.Tooltip("valor_estimado:Q", title="Valor total (R$)", format=",.2f"),
        ],
    )
    .interactive(),
    use_container_width=True,
)

st.subheader("Distribuição dos valores")
FAIXAS = ["até 1 mil", "1 mil a 10 mil", "10 mil a 100 mil", "100 mil a 1 mi", "1 mi a 10 mi", "10 mi a 100 mi", "acima de 100 mi"]
faixa = pd.cut(df["valor_estimado"], [0, 1e3, 1e4, 1e5, 1e6, 1e7, 1e8, float("inf")], labels=FAIXAS)
por_faixa = df.assign(faixa=faixa.astype(str)).groupby(["faixa", "modalidade"]).size().reset_index(name="quantidade")
st.altair_chart(
    alt.Chart(por_faixa)
    .mark_bar()
    .encode(
        x=alt.X("faixa:N", sort=FAIXAS, title="Faixa de valor estimado (R$)"),
        y=alt.Y("quantidade:Q", title="Contratações"),
        color=alt.Color("modalidade:N", title="Modalidade"),
        tooltip=["faixa", "modalidade", "quantidade"],
    ),
    use_container_width=True,
)

st.subheader("Dispersão por modalidade (escala logarítmica)")
st.altair_chart(
    alt.Chart(df[["modalidade", "valor_estimado"]])
    .mark_boxplot(size=40)
    .encode(
        x=alt.X("modalidade:N", title=None, axis=alt.Axis(labelAngle=0)),
        y=alt.Y("valor_estimado:Q", scale=alt.Scale(type="log"), title="Valor estimado (R$)"),
        color=alt.Color("modalidade:N", legend=None),
    ),
    use_container_width=True,
)

st.subheader("Estatísticas descritivas do valor estimado")
resumo = df.groupby("modalidade")["valor_estimado"].agg(["count", "mean", "median", "min", "max"])
resumo.columns = ["Quantidade", "Média (R$)", "Mediana (R$)", "Mínimo (R$)", "Máximo (R$)"]
st.dataframe(
    resumo,
    use_container_width=True,
    column_config={c: st.column_config.NumberColumn(format="%.2f") for c in resumo.columns[1:]},
)
