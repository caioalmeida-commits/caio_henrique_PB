"""
API do Radar da Transparência (FastAPI).

Uso (na raiz do projeto):
    uvicorn Code.API.main:app --reload

Documentação interativa: http://127.0.0.1:8000/docs
"""

import sentencepiece  # noqa: F401  (antes do pandas: no Windows, o pyarrow carregado primeiro derruba o sentencepiece)

import asyncio
import os
import time
from contextlib import asynccontextmanager
from datetime import date
from pathlib import Path

import pandas as pd
from fastapi import FastAPI, HTTPException, Query, Request
from pydantic import BaseModel, Field, field_validator

from Code.API import llm
from Code.API.erros import registrar_tratadores
from Code.API.modelos_llm import ErroResposta, EstadoModelo, Estatisticas, ProcessarTextoRequest, ProcessarTextoResponse, Saude

BASE_DIR = Path(__file__).resolve().parents[2]
CONTRATACOES_AMOSTRA = BASE_DIR / "Sample_Data" / "amostra_contratacoes.csv"
CONTRATACOES_PNCP = BASE_DIR / "Data" / "processed" / "contratacoes_pncp.csv"
ATIPICAS = BASE_DIR / "Data" / "processed" / "contratacoes_atipicas.csv"
CONTRATACOES_ENVIADAS = BASE_DIR / "Data" / "processed" / "contratacoes_enviadas.csv"
NOTICIAS = BASE_DIR / "Data" / "processed" / "noticias_limpas.csv"


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.sumarizador = llm.Sumarizador()
    if os.getenv("CARREGAR_MODELO", "1") == "1":
        await asyncio.get_running_loop().run_in_executor(None, app.state.sumarizador.carregar)
    yield


app = FastAPI(
    title="API do Radar da Transparência",
    description="Consulta e envio de contratações públicas, consulta das notícias da CGU coletadas e processamento de texto com um modelo de linguagem local.",
    version="2.0.0",
    lifespan=lifespan,
)
registrar_tratadores(app)


class Contratacao(BaseModel):
    id_contratacao: str = Field(min_length=1, examples=["PNCP-2025-000301"])
    data_publicacao: date
    orgao: str = Field(min_length=1)
    uf: str = Field(min_length=2, max_length=2, examples=["DF"])
    municipio: str = Field(min_length=1)
    modalidade: str = Field(min_length=1, examples=["Pregão Eletrônico"])
    objeto: str = Field(min_length=1)
    valor_estimado: float = Field(gt=0)
    fornecedor: str = Field(min_length=1)
    cnpj_fornecedor: str = Field(min_length=1, examples=["11.111.111/0001-11"])

    @field_validator("uf")
    @classmethod
    def uf_maiuscula(cls, valor: str) -> str:
        return valor.upper()


class ContratacaoAtipica(BaseModel):
    id_contratacao: str
    data_publicacao: date
    orgao: str
    municipio: str
    modalidade: str
    objeto: str
    valor_estimado: float
    mediana_modalidade: float
    vezes_a_mediana: float
    z_modificado: float
    explicacao: str
    origem_frase: str
    url: str


class Noticia(BaseModel):
    id: int
    titulo: str
    titulo_limpo: str | None = None
    data_publicacao: date
    categoria: str
    resumo: str | None = None
    url: str
    texto: str | None = None


def carregar_contratacoes() -> pd.DataFrame:
    partes = [pd.read_csv(CONTRATACOES_PNCP if CONTRATACOES_PNCP.exists() else CONTRATACOES_AMOSTRA)]
    if CONTRATACOES_ENVIADAS.exists():
        partes.append(pd.read_csv(CONTRATACOES_ENVIADAS))
    return pd.concat(partes, ignore_index=True)


def como_registros(df: pd.DataFrame) -> list[dict]:
    return df.astype(object).where(df.notna(), None).to_dict("records")


@app.get(
    "/contratacoes",
    response_model=list[Contratacao],
    summary="Consulta contratações",
    tags=["Contratações"],
    responses={422: {"model": ErroResposta, "description": "Filtro inválido"}},
    description="Retorna as contratações coletadas do PNCP mais as enviadas via POST, com filtros opcionais.",
)
def listar_contratacoes(
    modalidade: str | None = Query(None, description="Modalidade (sem diferenciar maiúsculas)"),
    uf: str | None = Query(None, min_length=2, max_length=2, description="Sigla da UF"),
    valor_min: float | None = Query(None, ge=0, description="Valor estimado mínimo (R$)"),
    valor_max: float | None = Query(None, ge=0, description="Valor estimado máximo (R$)"),
    limite: int = Query(100, ge=1, le=20000, description="Máximo de registros retornados"),
):
    if valor_min is not None and valor_max is not None and valor_min > valor_max:
        raise HTTPException(status_code=422, detail="valor_min não pode ser maior que valor_max")
    df = carregar_contratacoes()
    if modalidade:
        df = df[df["modalidade"].str.lower() == modalidade.lower()]
    if uf:
        df = df[df["uf"].str.upper() == uf.upper()]
    if valor_min is not None:
        df = df[df["valor_estimado"] >= valor_min]
    if valor_max is not None:
        df = df[df["valor_estimado"] <= valor_max]
    return como_registros(df.head(limite))


@app.post(
    "/contratacoes",
    response_model=Contratacao,
    status_code=201,
    summary="Envia uma nova contratação",
    tags=["Contratações"],
    responses={
        409: {"model": ErroResposta, "description": "id_contratacao já cadastrado"},
        422: {"model": ErroResposta, "description": "Dados de entrada inválidos"},
    },
    description="Adiciona uma contratação à base. Retorna 409 se o id_contratacao já existir.",
)
def criar_contratacao(contratacao: Contratacao):
    if contratacao.id_contratacao in set(carregar_contratacoes()["id_contratacao"]):
        raise HTTPException(status_code=409, detail="id_contratacao já cadastrado")
    CONTRATACOES_ENVIADAS.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame([contratacao.model_dump(mode="json")]).to_csv(
        CONTRATACOES_ENVIADAS, mode="a", header=not CONTRATACOES_ENVIADAS.exists(), index=False
    )
    return contratacao


@app.get(
    "/contratacoes_atipicas",
    response_model=list[ContratacaoAtipica],
    summary="Consulta contratações atípicas",
    tags=["Contratações"],
    responses={
        404: {"model": ErroResposta, "description": "Detecção ainda não executada"},
        422: {"model": ErroResposta, "description": "Filtro inválido"},
    },
    description="Contratações do PNCP com valor estimado muito acima do padrão da modalidade, com a explicação gerada. "
    "Sinalização não significa irregularidade.",
)
def listar_atipicas(
    modalidade: str | None = Query(None, description="Modalidade (sem diferenciar maiúsculas)"),
    limite: int = Query(1000, ge=1, le=5000, description="Máximo de registros retornados"),
):
    if not ATIPICAS.exists():
        raise HTTPException(status_code=404, detail="Detecção ainda não executada")
    df = pd.read_csv(ATIPICAS)
    if modalidade:
        df = df[df["modalidade"].str.lower() == modalidade.lower()]
    return como_registros(df.head(limite))


@app.get(
    "/noticias",
    response_model=list[Noticia],
    response_model_exclude_none=True,
    summary="Consulta notícias da CGU",
    tags=["Notícias"],
    responses={
        404: {"model": ErroResposta, "description": "Notícias ainda não coletadas"},
        422: {"model": ErroResposta, "description": "Filtro inválido"},
    },
    description="Retorna as notícias coletadas por web scraping, com filtro por categoria. "
    "O texto completo só vem com incluir_texto=true.",
)
def listar_noticias(
    categoria: str | None = Query(None, description="Categoria (sem diferenciar maiúsculas)"),
    incluir_texto: bool = Query(False, description="Inclui o texto completo de cada notícia"),
    limite: int = Query(100, ge=1, le=1000, description="Máximo de registros retornados"),
):
    if not NOTICIAS.exists():
        raise HTTPException(status_code=404, detail="Notícias ainda não coletadas")
    df = pd.read_csv(NOTICIAS)
    if categoria:
        df = df[df["categoria"].str.lower() == categoria.lower()]
    if not incluir_texto:
        df = df.drop(columns=["texto"])
    return como_registros(df.head(limite))


@app.get("/health", response_model=Saude, tags=["Sistema"], summary="Estado da API e do modelo de linguagem")
def health(request: Request):
    sumarizador = getattr(request.app.state, "sumarizador", None)
    pronto = bool(sumarizador and sumarizador.pronto)
    return Saude(
        status="ok" if pronto else "degradado",
        modelo=EstadoModelo(id=sumarizador.modelo_id if sumarizador else llm.MODELO_PADRAO, pronto=pronto, erro=getattr(sumarizador, "erro_carga", None)),
    )


@app.post(
    "/processar_texto",
    response_model=ProcessarTextoResponse,
    tags=["LLM"],
    summary="Resume um texto com o modelo de linguagem local",
    description="Recebe um texto em português e devolve o resumo gerado pelo modelo local, com estatísticas do processamento.",
    responses={
        422: {"model": ErroResposta, "description": "Dados de entrada inválidos"},
        500: {"model": ErroResposta, "description": "Falha ao processar o texto"},
        503: {"model": ErroResposta, "description": "Modelo indisponível"},
        504: {"model": ErroResposta, "description": "Tempo limite excedido"},
    },
)
async def processar_texto(dados: ProcessarTextoRequest, request: Request):
    sumarizador = getattr(request.app.state, "sumarizador", None)
    if sumarizador is None or not sumarizador.pronto:
        raise llm.ModeloIndisponivelError(getattr(sumarizador, "erro_carga", None) or "o modelo não foi carregado")
    inicio = time.perf_counter()
    try:
        resumo = await asyncio.wait_for(
            asyncio.get_running_loop().run_in_executor(None, sumarizador.resumir, dados.texto, dados.max_tokens_resumo, llm.TEMPO_LIMITE_S),
            timeout=llm.TEMPO_LIMITE_S + llm.MARGEM_S,
        )
    except asyncio.TimeoutError:
        raise llm.TempoEsgotadoError(f"sem resposta em {llm.TEMPO_LIMITE_S + llm.MARGEM_S:.0f} s")
    palavras_texto, palavras_resultado = len(dados.texto.split()), len(resumo.texto.split())
    return ProcessarTextoResponse(
        tipo_analise=dados.tipo_analise,
        modelo=sumarizador.modelo_id,
        texto_original=dados.texto,
        resultado=resumo.texto,
        estatisticas=Estatisticas(
            palavras_texto=palavras_texto,
            palavras_resultado=palavras_resultado,
            tokens_entrada=resumo.tokens_entrada,
            tokens_saida=resumo.tokens_saida,
            entrada_truncada=resumo.entrada_truncada,
            taxa_compressao=round(palavras_resultado / palavras_texto, 3),
        ),
        aviso=f"O texto passou de {llm.MAX_TOKENS_ENTRADA} tokens e foi truncado antes do resumo." if resumo.entrada_truncada else None,
        tempo_ms=round((time.perf_counter() - inicio) * 1000, 1),
    )
