"""
Sinaliza contratações com valor estimado muito acima do padrão da mesma modalidade.

Regra: z-score modificado (mediana e desvio absoluto mediano) do log10 do valor, calculado
dentro de cada modalidade. Sinaliza quando o z-score passa de 3,5 (corte de Iglewicz e Hoaglin).

Uso (na raiz do projeto):
    python Code/Modeling/detectar_atipicos.py
"""

from pathlib import Path

import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[2]
ENTRADA = BASE_DIR / "Data" / "processed" / "contratacoes_pncp.csv"
SAIDA = BASE_DIR / "Data" / "processed" / "contratacoes_atipicas.csv"
LIMIAR = 3.5


def sinalizar(base: pd.DataFrame, limiar: float = LIMIAR) -> pd.DataFrame:
    df = base.copy()
    log = np.log10(df["valor_estimado"])
    grupo = log.groupby(df["modalidade"])
    mediana = grupo.transform("median")
    mad = (log - mediana).abs().groupby(df["modalidade"]).transform("median")
    df["z_modificado"] = (0.6745 * (log - mediana) / mad.replace(0, np.nan)).round(2)
    df["mediana_modalidade"] = df.groupby("modalidade")["valor_estimado"].transform("median").round(2)
    df["vezes_a_mediana"] = (df["valor_estimado"] / df["mediana_modalidade"]).round(1)
    return df[df["z_modificado"] > limiar].sort_values("z_modificado", ascending=False)


def main() -> None:
    base = pd.read_csv(ENTRADA)
    atipicas = sinalizar(base)
    atipicas.to_csv(SAIDA, index=False)
    print(f"{len(atipicas)} de {len(base)} contratações sinalizadas ({len(atipicas) / len(base):.2%})")
    print(atipicas["modalidade"].value_counts().to_string())
    for limiar in (3.0, 3.5, 4.0):
        print(f"limiar {limiar}: {len(sinalizar(base, limiar)) / len(base):.2%}")


if __name__ == "__main__":
    main()
