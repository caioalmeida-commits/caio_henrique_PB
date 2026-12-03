import os
import threading
import time
from dataclasses import dataclass

MODELO_PADRAO = os.getenv("MODELO_RESUMO", "recogna-nlp/ptt5-base-summ")
TEMPO_LIMITE_S = float(os.getenv("TEMPO_LIMITE_S", "60"))
MARGEM_S = 5.0
MAX_TOKENS_ENTRADA = 512


class ModeloIndisponivelError(Exception):
    pass


class TempoEsgotadoError(Exception):
    pass


class FalhaProcessamentoError(Exception):
    pass


@dataclass
class ResultadoResumo:
    texto: str
    tokens_entrada: int
    tokens_saida: int
    entrada_truncada: bool


class Sumarizador:
    def __init__(self, modelo_id: str = MODELO_PADRAO):
        self.modelo_id = modelo_id
        self.tokenizer = None
        self.modelo = None
        self.erro_carga: str | None = None
        self._trava = threading.Lock()

    @property
    def pronto(self) -> bool:
        return self.modelo is not None

    def carregar(self) -> None:
        try:
            from transformers import AutoModelForSeq2SeqLM, T5Tokenizer

            tokenizer = T5Tokenizer.from_pretrained(self.modelo_id)
            modelo = AutoModelForSeq2SeqLM.from_pretrained(self.modelo_id).eval()
        except Exception as erro:
            self.tokenizer = self.modelo = None
            self.erro_carga = f"{type(erro).__name__}: {(str(erro).splitlines() or [''])[0]}"
            return
        self.tokenizer, self.modelo, self.erro_carga = tokenizer, modelo, None

    def resumir(self, texto: str, max_tokens_resumo: int = 128, tempo_limite_s: float = TEMPO_LIMITE_S) -> ResultadoResumo:
        if not self.pronto:
            raise ModeloIndisponivelError(self.erro_carga or "o modelo ainda não foi carregado")
        try:
            import torch

            total_tokens = len(self.tokenizer.encode(texto))
            entrada = self.tokenizer.encode(texto, max_length=MAX_TOKENS_ENTRADA, truncation=True, return_tensors="pt")
            inicio = time.perf_counter()
            with self._trava, torch.no_grad():
                saida = self.modelo.generate(
                    entrada,
                    max_length=max_tokens_resumo,
                    min_length=min(32, max_tokens_resumo),
                    num_beams=5,
                    no_repeat_ngram_size=3,
                    early_stopping=True,
                    max_time=tempo_limite_s,
                )
            duracao = time.perf_counter() - inicio
        except Exception as erro:
            raise FalhaProcessamentoError(f"{type(erro).__name__}: {erro}") from erro
        if duracao >= tempo_limite_s:
            raise TempoEsgotadoError(f"a geração passou de {tempo_limite_s:.0f} s")
        resumo = self.tokenizer.decode(saida[0], skip_special_tokens=True).strip()
        if not resumo:
            raise FalhaProcessamentoError("o modelo devolveu um resumo vazio")
        return ResultadoResumo(resumo, entrada.shape[1], saida.shape[1], total_tokens > MAX_TOKENS_ENTRADA)
