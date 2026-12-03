import streamlit as st
from utils import carregar_noticias_com_texto, exigir_api, processar_texto

exigir_api()

st.title("📝 Resumo de Notícias com IA Local")
st.caption("O resumo é gerado por um modelo de linguagem que roda no próprio computador (rota POST /processar_texto da API).")

origem = st.radio("Texto a resumir", ["Notícia coletada da CGU", "Texto livre"], horizontal=True)
resumo_site = None
if origem == "Notícia coletada da CGU":
    noticias = carregar_noticias_com_texto()
    titulo = st.selectbox("Notícia", noticias["titulo"])
    linha = noticias[noticias["titulo"] == titulo].iloc[0]
    texto = linha["texto"]
    resumo_site = linha.get("resumo")
    st.text_area("Texto da notícia", texto, height=220, disabled=True)
else:
    texto = st.text_area("Cole o texto em português (mínimo de 50 caracteres)", height=220)

max_tokens = st.slider("Tamanho máximo do resumo (tokens)", min_value=32, max_value=256, value=128)

if st.button("Gerar resumo", type="primary"):
    with st.spinner("Gerando o resumo no modelo local..."):
        ok, corpo = processar_texto(texto, max_tokens)
    if ok:
        st.subheader("Resumo")
        st.success(corpo["resultado"])
        est = corpo["estatisticas"]
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Palavras do texto", est["palavras_texto"])
        c2.metric("Palavras do resumo", est["palavras_resultado"])
        c3.metric("Tempo", f"{corpo['tempo_ms'] / 1000:.1f} s")
        c4.metric("Compressão", f"{est['taxa_compressao']:.0%}")
        if corpo["aviso"]:
            st.warning(corpo["aviso"])
        if resumo_site:
            with st.expander("Resumo publicado pela CGU (referência)"):
                st.write(resumo_site)
        with st.expander("Resposta completa da API (JSON)"):
            st.json(corpo)
    else:
        st.error(corpo.get("mensagem", "Erro ao processar o texto."))
        for detalhe in corpo.get("detalhes", []):
            st.caption(detalhe)
        if corpo.get("codigo") == "modelo_indisponivel":
            st.info("Confira o estado do modelo em http://127.0.0.1:8000/health e reinicie a API.")
