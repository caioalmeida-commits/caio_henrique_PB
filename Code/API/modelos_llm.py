from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

EXEMPLO_TEXTO = (
    "A Controladoria-Geral da União e a Polícia Federal realizam, nesta quarta-feira, uma operação para apurar "
    "suspeitas de desvio de recursos públicos destinados à saúde em um município do interior. Os investigadores "
    "analisaram contratos de compra de medicamentos e identificaram indícios de sobrepreço."
)


class ProcessarTextoRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    texto: str = Field(min_length=50, max_length=10000, description="Texto em português a ser processado", examples=[EXEMPLO_TEXTO])
    tipo_analise: Literal["resumo"] = Field(default="resumo", description="Tipo de processamento; por enquanto, só 'resumo'")
    max_tokens_resumo: int = Field(default=128, ge=32, le=256, description="Tamanho máximo do resumo, em tokens")


class Estatisticas(BaseModel):
    palavras_texto: int
    palavras_resultado: int
    tokens_entrada: int
    tokens_saida: int
    entrada_truncada: bool
    taxa_compressao: float = Field(description="Palavras do resultado divididas pelas palavras do texto")


class ProcessarTextoResponse(BaseModel):
    tipo_analise: Literal["resumo"]
    modelo: str
    texto_original: str
    resultado: str
    estatisticas: Estatisticas
    aviso: str | None = None
    tempo_ms: float


class ErroResposta(BaseModel):
    codigo: str = Field(examples=["modelo_indisponivel"])
    mensagem: str
    detalhes: list[str] = Field(default_factory=list)


class EstadoModelo(BaseModel):
    id: str
    pronto: bool
    erro: str | None = None


class Saude(BaseModel):
    status: Literal["ok", "degradado"]
    modelo: EstadoModelo
