from datetime import date

import pandas as pd
import requests
import streamlit as st
from utils import (
    COLUNAS_CONTRATACOES,
    EXEMPLO_UPLOAD_PATH,
    carregar_contratacoes,
    enviar_contratacao,
    exigir_api,
    separar_linhas,
)

LIMITE_LINHAS = 500

exigir_api()

st.title("Upload e Download de Dados")
st.caption("Os envios usam a rota POST /contratacoes da API; o download usa GET /contratacoes.")

st.subheader("Enviar uma contratação")
with st.form("form_contratacao", clear_on_submit=True):
    c1, c2 = st.columns(2)
    id_contratacao = c1.text_input("ID da contratação")
    data_publicacao = c2.date_input("Data de publicação", value=date.today())
    orgao = c1.text_input("Órgão")
    modalidade = c2.text_input("Modalidade")
    uf = c1.text_input("UF", max_chars=2)
    municipio = c2.text_input("Município")
    objeto = st.text_input("Objeto")
    valor_estimado = c1.number_input("Valor estimado (R$)", min_value=0.0, step=1000.0, format="%.2f")
    fornecedor = c2.text_input("Fornecedor")
    cnpj_fornecedor = c1.text_input("CNPJ do fornecedor")
    enviado = st.form_submit_button("Enviar para a API")

if enviado:
    dados = (
        {
            "id_contratacao": id_contratacao,
            "data_publicacao": data_publicacao.isoformat(),
            "orgao": orgao,
            "uf": uf,
            "municipio": municipio,
            "modalidade": modalidade,
            "objeto": objeto,
            "valor_estimado": valor_estimado,
            "fornecedor": fornecedor,
            "cnpj_fornecedor": cnpj_fornecedor,
        }
    )
    try:
        resposta = enviar_contratacao(dados)
    except requests.RequestException:
        st.error("Não foi possível falar com a API.")
        st.stop()
    if resposta.status_code == 201:
        st.success("Contratação enviada.")
    elif resposta.status_code == 409:
        st.error("Já existe uma contratação com esse ID.")
    else:
        st.error("Dados inválidos: preencha todos os campos e use um valor maior que zero.")

st.divider()
st.subheader("Enviar um CSV de contratações")
with open(EXEMPLO_UPLOAD_PATH, "rb") as f:
    st.download_button(
        "Baixar CSV de exemplo",
        data=f.read(),
        file_name="exemplo_upload_contratacoes.csv",
        mime="text/csv",
    )

arquivo = st.file_uploader("Arquivo CSV (até 500 linhas, datas no formato AAAA-MM-DD)", type="csv")
if arquivo is not None:
    try:
        df_novo = pd.read_csv(arquivo, dtype=str, sep=None, engine="python", encoding="utf-8-sig")
    except Exception as erro:
        st.error(f"Não foi possível ler o CSV (use UTF-8): {erro}")
    else:
        faltando = set(COLUNAS_CONTRATACOES) - set(df_novo.columns)
        if faltando:
            st.error(f"Faltam colunas no arquivo: {', '.join(sorted(faltando))}")
        elif df_novo.empty or len(df_novo) > LIMITE_LINHAS:
            st.error(f"O arquivo precisa ter de 1 a {LIMITE_LINHAS} linhas.")
        else:
            validas, invalidas = separar_linhas(df_novo)
            st.dataframe(validas, use_container_width=True, hide_index=True)
            if not invalidas.empty:
                st.warning(f"{len(invalidas)} linha(s) com campo vazio, data ou valor inválido não serão enviadas.")
                st.dataframe(invalidas, use_container_width=True, hide_index=True)
            if not validas.empty and st.button(f"Enviar {len(validas)} linha(s) para a API"):
                contagem = {201: 0, 409: 0, "erro": 0}
                barra = st.progress(0.0)
                for n, registro in enumerate(validas.to_dict("records"), 1):
                    try:
                        codigo = enviar_contratacao(registro).status_code
                    except requests.RequestException:
                        codigo = "erro"
                    contagem[codigo if codigo in contagem else "erro"] += 1
                    barra.progress(n / len(validas))
                st.success(f"{contagem[201]} enviadas, {contagem[409]} já existentes, {contagem['erro']} com erro.")

st.divider()
st.subheader("Baixar a base atual")
df_atual = carregar_contratacoes()
st.write(f"{len(df_atual)} contratações na base (PNCP + enviadas).")
st.download_button(
    "Baixar base completa (CSV)",
    data=df_atual.to_csv(index=False).encode("utf-8"),
    file_name="contratacoes_base_completa.csv",
    mime="text/csv",
)
