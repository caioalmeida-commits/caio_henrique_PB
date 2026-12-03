from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from Code.API import llm
from Code.API.modelos_llm import ErroResposta

CODIGOS_HTTP = {400: "requisicao_invalida", 404: "nao_encontrado", 409: "conflito", 405: "metodo_nao_permitido", 422: "entrada_invalida"}
MENSAGENS_PADRAO = {
    "Not Found": "Recurso não encontrado.",
    "Method Not Allowed": "Método não permitido para esta rota.",
    "There was an error parsing the body": "Não foi possível ler o corpo da requisição (envie JSON em UTF-8).",
}


def resposta(status: int, codigo: str, mensagem: str, detalhes: list[str] | None = None) -> JSONResponse:
    return JSONResponse(status_code=status, content=ErroResposta(codigo=codigo, mensagem=mensagem, detalhes=detalhes or []).model_dump())


def descrever(erro: dict) -> str:
    contexto, tipo = erro.get("ctx", {}), erro["type"]
    campo = "corpo" if tipo == "json_invalid" else ".".join(str(p) for p in erro["loc"] if p != "body") or "corpo"
    if tipo == "string_too_short":
        texto = f"deve ter ao menos {contexto.get('min_length')} caracteres"
    elif tipo == "string_too_long":
        texto = f"deve ter no máximo {contexto.get('max_length')} caracteres"
    elif tipo == "missing":
        texto = "campo obrigatório"
    elif tipo == "literal_error":
        texto = f"valor inválido; use {contexto.get('expected')}"
    elif tipo == "greater_than_equal":
        texto = f"deve ser no mínimo {contexto.get('ge')}"
    elif tipo == "less_than_equal":
        texto = f"deve ser no máximo {contexto.get('le')}"
    elif tipo in ("int_parsing", "int_type"):
        texto = "deve ser um número inteiro"
    elif tipo in ("string_type", "string_sub_type"):
        texto = "deve ser um texto"
    elif tipo == "json_invalid":
        texto = "JSON inválido"
    else:
        texto = erro["msg"]
    return f"{campo}: {texto}"


def registrar_tratadores(app: FastAPI) -> None:
    @app.exception_handler(llm.ModeloIndisponivelError)
    async def modelo_indisponivel(request: Request, erro: llm.ModeloIndisponivelError):
        return resposta(503, "modelo_indisponivel", "O modelo de linguagem não está disponível no momento. Tente novamente mais tarde.", [str(erro)])

    @app.exception_handler(llm.TempoEsgotadoError)
    async def tempo_esgotado(request: Request, erro: llm.TempoEsgotadoError):
        return resposta(504, "tempo_esgotado", "O processamento passou do tempo limite. Envie um texto menor ou tente novamente.", [str(erro)])

    @app.exception_handler(llm.FalhaProcessamentoError)
    async def falha_processamento(request: Request, erro: llm.FalhaProcessamentoError):
        return resposta(500, "falha_no_processamento", "Não foi possível processar o texto com o modelo.", [str(erro)])

    @app.exception_handler(RequestValidationError)
    async def entrada_invalida(request: Request, erro: RequestValidationError):
        return resposta(422, "entrada_invalida", "Os dados enviados são inválidos.", [descrever(e) for e in erro.errors()])

    @app.exception_handler(StarletteHTTPException)
    async def erro_http(request: Request, erro: StarletteHTTPException):
        mensagem = str(erro.detail)
        return resposta(erro.status_code, CODIGOS_HTTP.get(erro.status_code, "erro_http"), MENSAGENS_PADRAO.get(mensagem, mensagem))

    @app.exception_handler(Exception)
    async def erro_interno(request: Request, erro: Exception):
        return resposta(500, "erro_interno", "Ocorreu um erro inesperado na API.", [type(erro).__name__])
