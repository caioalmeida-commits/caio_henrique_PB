import sentencepiece  # noqa: F401  (antes do pandas, no Windows)
import pandas as pd
from fastapi.testclient import TestClient

from Code.API import main
from Code.Modeling.detectar_atipicos import sinalizar
from Code.Modeling.explicar_atipicos import conferir

OBJETO = "Aquisição de medicamentos para o hospital regional, conforme 12 itens do edital."


def test_sinaliza_so_o_valor_fora_do_padrao():
    valores = [100, 110, 120, 90, 105, 95, 115, 1_000_000]
    base = pd.DataFrame({"modalidade": ["Dispensa"] * len(valores), "valor_estimado": valores})
    assert list(sinalizar(base)["valor_estimado"]) == [1_000_000]


def test_conferencia_da_frase():
    assert conferir("Compra de medicamentos para o hospital regional.", OBJETO) is None
    assert conferir("Compra de 500 medicamentos para o hospital.", OBJETO) == "número fora do objeto"
    assert conferir("Compra suspeita de medicamentos para o hospital.", OBJETO) == "julgamento"
    assert conferir("Reforma completa da quadra esportiva escolar.", OBJETO) == "assunto diferente do objeto"
    assert conferir("Ok.", OBJETO) == "tamanho"
    assert conferir("Compra de medicamentos para o hospital 规定.", OBJETO) == "caracteres de outro alfabeto"
    assert conferir("Compra de medicamentos para o hospital", OBJETO) == "frase cortada"


def test_rota_atipicas(tmp_path, monkeypatch):
    arquivo = tmp_path / "atipicas.csv"
    pd.DataFrame([{"id_contratacao": "x", "data_publicacao": "2026-08-01", "orgao": "o", "municipio": "m",
                   "modalidade": "Dispensa", "objeto": "obj", "valor_estimado": 10.0, "mediana_modalidade": 1.0,
                   "vezes_a_mediana": 10.0, "z_modificado": 4.0, "explicacao": "e", "origem_frase": "regra",
                   "url": "http://x"}]).to_csv(arquivo, index=False)
    monkeypatch.setattr(main, "ATIPICAS", arquivo)
    cliente = TestClient(main.app)
    assert len(cliente.get("/contratacoes_atipicas").json()) == 1
    assert cliente.get("/contratacoes_atipicas", params={"modalidade": "pregão"}).json() == []
    monkeypatch.setattr(main, "ATIPICAS", tmp_path / "nada.csv")
    assert cliente.get("/contratacoes_atipicas").status_code == 404
