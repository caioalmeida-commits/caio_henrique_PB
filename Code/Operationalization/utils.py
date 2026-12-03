"""Acesso do app Streamlit à API FastAPI (com cache)."""

import atexit
import os
import subprocess
import sys
import time
from pathlib import Path

import pandas as pd
import requests
import streamlit as st

BASE_DIR = Path(__file__).resolve().parents[2]
EXEMPLO_UPLOAD_PATH = BASE_DIR / "Sample_Data" / "exemplo_upload_contratacoes.csv"
API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")

COLUNAS_CONTRATACOES = [
    "id_contratacao",
    "data_publicacao",
    "orgao",
    "uf",
    "municipio",
    "modalidade",
    "objeto",
    "valor_estimado",
    "fornecedor",
    "cnpj_fornecedor",
]


def reais_curto(valor: float) -> str:
    for limite, sufixo in ((1e9, " bi"), (1e6, " mi"), (1e3, " mil")):
        if valor >= limite:
            return f"R$ {valor / limite:.1f}".replace(".", ",") + sufixo
    return f"R$ {valor:.2f}".replace(".", ",")


def separar_linhas(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Divide o CSV enviado em linhas prontas para a API e linhas com problema."""
    tratado = df[COLUNAS_CONTRATACOES].apply(lambda c: c.str.strip())
    data = pd.to_datetime(tratado["data_publicacao"], format="ISO8601", errors="coerce")
    valor = pd.to_numeric(tratado["valor_estimado"], errors="coerce")
    ok = tratado.fillna("").ne("").all(axis=1) & data.notna() & valor.gt(0) & tratado["uf"].str.len().eq(2)
    validas = tratado[ok].assign(data_publicacao=data[ok].dt.strftime("%Y-%m-%d"), valor_estimado=valor[ok])
    return validas, df[~ok]


def api_no_ar() -> bool:
    try:
        return requests.get(f"{API_URL}/health", timeout=3).ok
    except requests.RequestException:
        return False


@st.cache_resource(show_spinner="Iniciando a API e carregando o modelo (a primeira vez demora)...")
def iniciar_api_embutida() -> subprocess.Popen:
    """Sobe a API a partir do Streamlit (usado na versão online, que roda um só comando).

    Em processo separado porque o sentencepiece precisa ser importado antes do pyarrow que o Streamlit carrega.
    """
    processo = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "Code.API.main:app", "--host", "127.0.0.1", "--port", "8000"], cwd=BASE_DIR
    )
    atexit.register(processo.terminate)
    for _ in range(900):
        if api_no_ar():
            return processo
        if processo.poll() is not None:
            break
        time.sleep(1)
    processo.terminate()
    raise RuntimeError("a API não respondeu")


def exigir_api() -> None:
    if api_no_ar():
        return
    if os.getenv("API_EMBUTIDA", "1") == "1" and "API_URL" not in os.environ:
        try:
            iniciar_api_embutida()
        except Exception as erro:
            st.caption(f"Não foi possível iniciar a API: {type(erro).__name__}: {erro}")
    if not api_no_ar():
        st.error(
            f"API indisponível em {API_URL}. Inicie com `uvicorn Code.API.main:app` "
            "na raiz do projeto e recarregue a página."
        )
        st.stop()


@st.cache_data(ttl=300, show_spinner=False)
def carregar_contratacoes() -> pd.DataFrame:
    resposta = requests.get(f"{API_URL}/contratacoes", params={"limite": 20000}, timeout=60)
    resposta.raise_for_status()
    df = pd.DataFrame(resposta.json(), columns=COLUNAS_CONTRATACOES)
    df["data_publicacao"] = pd.to_datetime(df["data_publicacao"])
    return df


@st.cache_data(ttl=300, show_spinner=False)
def carregar_atipicas() -> pd.DataFrame:
    resposta = requests.get(f"{API_URL}/contratacoes_atipicas", params={"limite": 5000}, timeout=60)
    resposta.raise_for_status()
    df = pd.DataFrame(resposta.json())
    df["data_publicacao"] = pd.to_datetime(df["data_publicacao"])
    return df


@st.cache_data(ttl=300, show_spinner=False)
def carregar_noticias() -> pd.DataFrame:
    resposta = requests.get(f"{API_URL}/noticias", params={"limite": 1000}, timeout=30)
    resposta.raise_for_status()
    df = pd.DataFrame(resposta.json())
    df["data_publicacao"] = pd.to_datetime(df["data_publicacao"])
    return df


@st.cache_data(ttl=300, show_spinner=False)
def carregar_noticias_com_texto() -> pd.DataFrame:
    resposta = requests.get(f"{API_URL}/noticias", params={"limite": 1000, "incluir_texto": True}, timeout=30)
    resposta.raise_for_status()
    return pd.DataFrame(resposta.json())


def processar_texto(texto: str, max_tokens_resumo: int = 128) -> tuple[bool, dict]:
    try:
        resposta = requests.post(
            f"{API_URL}/processar_texto", json={"texto": texto, "max_tokens_resumo": max_tokens_resumo}, timeout=150
        )
    except requests.RequestException as erro:
        return False, {"codigo": "api_indisponivel", "mensagem": "Não foi possível falar com a API.", "detalhes": [str(erro)]}
    try:
        corpo = resposta.json()
    except ValueError:
        return False, {"codigo": "resposta_invalida", "mensagem": f"A API devolveu uma resposta inesperada (HTTP {resposta.status_code}).", "detalhes": []}
    return resposta.ok, corpo


def enviar_contratacao(contratacao: dict) -> requests.Response:
    resposta = requests.post(f"{API_URL}/contratacoes", json=contratacao, timeout=30)
    if resposta.status_code == 201:
        carregar_contratacoes.clear()
    return resposta
