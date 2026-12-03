"""
Transforma as páginas do PNCP (Data/raw/pncp/) na base de contratações usada pela API.

Uso (na raiz do projeto):
    python Code/DataPrep/preparar_contratacoes.py
"""

import json
import re
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[2]
RAW_DIR = BASE_DIR / "Data" / "raw" / "pncp"
SAIDA = BASE_DIR / "Data" / "processed" / "contratacoes_pncp.csv"
QUALIDADE = BASE_DIR / "Data" / "processed" / "qualidade_contratacoes.json"
CAMPOS_CHAVE = ["orgao", "modalidade", "valor_estimado", "data_publicacao", "objeto"]
CPF = re.compile(r"(?<!\d)\d{3}\.?\d{3}\.?\d{3}-?\d{2}(?!\d)")


def limpar(texto: str | None) -> str:
    return CPF.sub("[CPF]", " ".join(str(texto or "").split()))


def registro(item: dict) -> dict:
    orgao = item.get("orgaoEntidade") or {}
    unidade = item.get("unidadeOrgao") or {}
    cnpj, ano, sequencial = orgao.get("cnpj"), item.get("anoCompra"), item.get("sequencialCompra")
    return {
        "id_contratacao": item.get("numeroControlePNCP"),
        "data_publicacao": str(item.get("dataPublicacaoPncp") or "")[:10],
        "orgao": limpar(orgao.get("razaoSocial")),
        "uf": unidade.get("ufSigla"),
        "municipio": limpar(unidade.get("municipioNome")),
        "modalidade": item.get("modalidadeNome"),
        "objeto": limpar(item.get("objetoCompra")),
        "valor_estimado": item.get("valorTotalEstimado"),
        "fornecedor": "Não informado",
        "cnpj_fornecedor": "Não informado",
        "url": f"https://pncp.gov.br/app/editais/{cnpj}/{ano}/{sequencial}",
    }


def preparar() -> tuple[pd.DataFrame, dict]:
    itens = []
    for arquivo in sorted(RAW_DIR.glob("*_p*.json")):
        itens += json.loads(arquivo.read_text(encoding="utf-8")).get("data", [])
    bruto = pd.DataFrame([registro(i) for i in itens])
    sem_repetidos = bruto.drop_duplicates("id_contratacao")
    preenchido = sem_repetidos[CAMPOS_CHAVE].replace("", pd.NA).notna()
    valor_ok = sem_repetidos["valor_estimado"].fillna(0) > 0
    completos = preenchido.all(axis=1) & valor_ok
    base = sem_repetidos[completos].sort_values(["data_publicacao", "id_contratacao"])
    qualidade = {
        "coleta": json.loads((RAW_DIR / "coleta.json").read_text(encoding="utf-8")),
        "registros_baixados": len(bruto),
        "repetidos_removidos": len(bruto) - len(sem_repetidos),
        "sem_valor_estimado_ou_zero": int((~valor_ok).sum()),
        "sem_outro_campo_chave": int((~preenchido.drop(columns="valor_estimado").all(axis=1)).sum()),
        "registros_na_base": len(base),
        "percentual_com_campos_chave": round(100 * completos.mean(), 2),
    }
    return base, qualidade


def main() -> None:
    base, qualidade = preparar()
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    base.to_csv(SAIDA, index=False)
    QUALIDADE.write_text(json.dumps(qualidade, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in qualidade.items() if k != "coleta"}, ensure_ascii=False, indent=2))
    print(base["modalidade"].value_counts().to_string())


if __name__ == "__main__":
    main()
