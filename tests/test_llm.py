import os
import time

import pytest
from fastapi.testclient import TestClient

from Code.API import llm, main
from Code.API.llm import FalhaProcessamentoError, ResultadoResumo, Sumarizador, TempoEsgotadoError

TEXTO = (
    "A Controladoria-Geral da União e a Polícia Federal realizam, nesta quarta-feira, uma operação para apurar suspeitas "
    "de desvio de recursos públicos destinados à saúde. Os investigadores analisaram contratos e identificaram indícios de sobrepreço."
)


class SumarizadorFalso:
    modelo_id = "modelo-falso"
    erro_carga = None
    pronto = True

    def __init__(self, comportamento=None):
        self.comportamento = comportamento

    def resumir(self, texto, max_tokens_resumo=128, tempo_limite_s=60):
        if self.comportamento:
            return self.comportamento()
        return ResultadoResumo("Operação investiga desvio de recursos da saúde.", 60, 12, False)


@pytest.fixture
def client():
    yield TestClient(main.app)
    main.app.state.sumarizador = None


def usar(sumarizador):
    main.app.state.sumarizador = sumarizador


def processar(client, **corpo):
    return client.post("/processar_texto", json={"texto": TEXTO, **corpo})


def test_resposta_estruturada(client):
    usar(SumarizadorFalso())
    resposta = processar(client)
    corpo = resposta.json()
    assert resposta.status_code == 200
    assert corpo["tipo_analise"] == "resumo"
    assert corpo["modelo"] == "modelo-falso"
    assert corpo["texto_original"] == TEXTO
    assert corpo["resultado"] == "Operação investiga desvio de recursos da saúde."
    assert corpo["aviso"] is None
    assert corpo["tempo_ms"] >= 0
    assert corpo["estatisticas"] == {
        "palavras_texto": len(TEXTO.split()),
        "palavras_resultado": 7,
        "tokens_entrada": 60,
        "tokens_saida": 12,
        "entrada_truncada": False,
        "taxa_compressao": round(7 / len(TEXTO.split()), 3),
    }


def test_aviso_quando_o_texto_foi_truncado(client):
    usar(SumarizadorFalso(lambda: ResultadoResumo("Resumo.", 512, 5, True)))
    corpo = processar(client).json()
    assert corpo["estatisticas"]["entrada_truncada"] is True
    assert "512" in corpo["aviso"]


def test_texto_e_limpo_de_espacos_nas_pontas(client):
    usar(SumarizadorFalso())
    assert processar(client, texto="   " + TEXTO + "   ").json()["texto_original"] == TEXTO


@pytest.mark.parametrize(
    "corpo,trecho",
    [
        ({}, "texto: campo obrigatório"),
        ({"texto": "curto demais"}, "texto: deve ter ao menos 50 caracteres"),
        ({"texto": "x" * 10001}, "texto: deve ter no máximo 10000 caracteres"),
        ({"texto": " " * 80}, "texto: deve ter ao menos 50 caracteres"),
        ({"texto": TEXTO, "tipo_analise": "sentimento"}, "tipo_analise"),
        ({"texto": TEXTO, "max_tokens_resumo": 10}, "max_tokens_resumo: deve ser no mínimo 32"),
        ({"texto": TEXTO, "max_tokens_resumo": 500}, "max_tokens_resumo: deve ser no máximo 256"),
        ({"texto": TEXTO, "max_tokens_resumo": "muito"}, "max_tokens_resumo: deve ser um número inteiro"),
    ],
)
def test_entradas_invalidas_devolvem_422_padronizado(client, corpo, trecho):
    usar(SumarizadorFalso())
    resposta = client.post("/processar_texto", json=corpo)
    erro = resposta.json()
    assert resposta.status_code == 422
    assert erro["codigo"] == "entrada_invalida"
    assert any(trecho in d for d in erro["detalhes"])


def test_json_invalido_devolve_422(client):
    usar(SumarizadorFalso())
    resposta = client.post("/processar_texto", content="{isso nao e json", headers={"Content-Type": "application/json"})
    assert resposta.status_code == 422 and resposta.json()["codigo"] == "entrada_invalida"


def test_modelo_nao_carregado_devolve_503(client):
    usar(Sumarizador("modelo/que-nao-foi-carregado"))
    resposta = processar(client)
    assert resposta.status_code == 503
    assert resposta.json()["codigo"] == "modelo_indisponivel"
    assert "não está disponível" in resposta.json()["mensagem"]


def test_503_informa_o_motivo_da_falha_de_carga(client):
    sumarizador = Sumarizador("modelo/inexistente")
    sumarizador.erro_carga = "OSError: modelo não encontrado"
    usar(sumarizador)
    assert processar(client).json()["detalhes"] == ["OSError: modelo não encontrado"]


def test_sem_sumarizador_no_estado_devolve_503(client):
    usar(None)
    assert processar(client).status_code == 503


def test_tempo_esgotado_na_api_devolve_504(client, monkeypatch):
    monkeypatch.setattr(llm, "TEMPO_LIMITE_S", 0.05)
    monkeypatch.setattr(llm, "MARGEM_S", 0.05)
    usar(SumarizadorFalso(lambda: time.sleep(0.5)))
    resposta = processar(client)
    assert resposta.status_code == 504 and resposta.json()["codigo"] == "tempo_esgotado"


def test_tempo_esgotado_no_modelo_devolve_504(client):
    def estourar():
        raise TempoEsgotadoError("a geração passou de 60 s")

    usar(SumarizadorFalso(estourar))
    assert processar(client).status_code == 504


def test_falha_no_processamento_devolve_500(client):
    def falhar():
        raise FalhaProcessamentoError("RuntimeError: sem memória")

    usar(SumarizadorFalso(falhar))
    resposta = processar(client)
    assert resposta.status_code == 500
    assert resposta.json() == {"codigo": "falha_no_processamento", "mensagem": "Não foi possível processar o texto com o modelo.", "detalhes": ["RuntimeError: sem memória"]}


def test_erro_inesperado_devolve_500_padronizado():
    def quebrar():
        raise ZeroDivisionError

    usar(SumarizadorFalso(quebrar))
    resposta = TestClient(main.app, raise_server_exceptions=False).post("/processar_texto", json={"texto": TEXTO})
    main.app.state.sumarizador = None
    assert resposta.status_code == 500 and resposta.json()["codigo"] == "erro_interno"


def test_erros_http_comuns_usam_o_mesmo_formato(client):
    resposta = client.get("/rota-que-nao-existe")
    assert resposta.status_code == 404
    assert set(resposta.json()) == {"codigo", "mensagem", "detalhes"} and resposta.json()["codigo"] == "nao_encontrado"
    assert resposta.json()["mensagem"] == "Recurso não encontrado."


def test_health_degradado_e_ok(client):
    usar(Sumarizador("modelo/x"))
    assert client.get("/health").json() == {"status": "degradado", "modelo": {"id": "modelo/x", "pronto": False, "erro": None}}
    usar(SumarizadorFalso())
    assert client.get("/health").json()["status"] == "ok"


def test_falha_ao_carregar_registra_o_erro_sem_derrubar():
    sumarizador = Sumarizador("modelo/que-nao-existe-no-hub-xyz")
    sumarizador.carregar()
    assert sumarizador.pronto is False and sumarizador.erro_carga


@pytest.mark.skipif(os.getenv("RODAR_MODELO_REAL") != "1", reason="define RODAR_MODELO_REAL=1 para usar o modelo de verdade")
def test_modelo_real():
    with TestClient(main.app) as cliente:
        resposta = cliente.post("/processar_texto", json={"texto": TEXTO * 3, "max_tokens_resumo": 96})
        saude = cliente.get("/health").json()
    corpo = resposta.json()
    assert resposta.status_code == 200 and saude["status"] == "ok"
    assert 0 < len(corpo["resultado"].split()) < len(corpo["texto_original"].split())
    assert corpo["estatisticas"]["tokens_saida"] > 0
