"""
Radar da Transparência em Contratações Públicas — app Streamlit (Projeto de Bloco).

Rodar (com a API no ar):  streamlit run app/app.py
"""

import sys
from pathlib import Path

import streamlit as st

BASE_DIR = Path(__file__).resolve().parents[1]
UTILS_DIR = str(BASE_DIR / "Code" / "Operationalization")
if UTILS_DIR not in sys.path:
    sys.path.append(UTILS_DIR)

st.set_page_config(
    page_title="Radar da Transparência em Contratações Públicas",
    layout="wide",
)

st.session_state.setdefault("sinalizados", set())
# regravar as chaves evita que o Streamlit descarte os filtros ao trocar de página
for chave in [c for c in st.session_state if c.startswith("filtro_")]:
    st.session_state[chave] = st.session_state[chave]

menu = st.navigation(
    [
        st.Page("paginas/contratacoes.py", title="Contratações", default=True),
        st.Page("paginas/estatisticas.py", title="Estatísticas e Gráficos"),
        st.Page("paginas/atipicas.py", title="Contratações Atípicas"),
        st.Page("paginas/noticias.py", title="Notícias e Nuvem de Palavras"),
        st.Page("paginas/resumo.py", title="Resumo de Notícias com IA"),
        st.Page("paginas/upload_download.py", title="Upload e Download"),
    ]
)
st.sidebar.caption("Projeto de Bloco | Pilar ESG: Governança | ODS 16")
menu.run()
