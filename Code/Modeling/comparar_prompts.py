"""
Compara três prompts para a explicação das contratações atípicas, com o mesmo modelo e a mesma conferência.

Uso (na raiz do projeto):
    python Code/Modeling/comparar_prompts.py   # -> Docs/Model/comparacao_prompts.md
"""

import sys
import time
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BASE_DIR))

from Code.Modeling.explicar_atipicos import ARQUIVO, INSTRUCAO, carregar_modelo, conferir

SAIDA = BASE_DIR / "Docs" / "Model" / "comparacao_prompts.md"
AMOSTRA = 12
EXEMPLO = [
    {"role": "user", "content": "Objeto: Contratação de empresa especializada para prestação de serviços de limpeza e conservação das unidades do órgão, conforme termo de referência."},
    {"role": "assistant", "content": "O órgão está contratando uma empresa para fazer a limpeza e a conservação das suas unidades."},
]
PROMPTS = {
    "A. Pedido direto": ("Resuma o objeto da contratação em uma frase.", []),
    "B. Com papel e restrições (usado no app)": (INSTRUCAO, []),
    "C. Restrições e um exemplo": (INSTRUCAO, EXEMPLO),
}


def main() -> None:
    df = pd.read_csv(ARQUIVO).drop_duplicates("objeto").reset_index(drop=True)
    objetos = df["objeto"].iloc[:: len(df) // AMOSTRA].head(AMOSTRA).tolist()
    linhas, amostras = [], []
    for nome, (instrucao, exemplos) in PROMPTS.items():
        gerar = carregar_modelo(instrucao, exemplos)
        frases, tempos = [], []
        for objeto in objetos:
            inicio = time.perf_counter()
            frases.append(gerar(objeto))
            tempos.append(time.perf_counter() - inicio)
            print(nome, len(frases), flush=True)
        motivos = [conferir(f, o) for f, o in zip(frases, objetos)]
        copias = sum(m is None and f.rstrip(".") in o for f, o, m in zip(frases, objetos, motivos))
        reprovadas = pd.Series([m for m in motivos if m]).value_counts()
        linhas.append(
            f"| {nome} | {motivos.count(None)}/{len(objetos)} | {copias} | "
            f"{sum(len(f.split()) for f in frases) / len(frases):.0f} | {sum(tempos) / len(tempos):.1f} s | "
            f"{', '.join(f'{m} ({n})' for m, n in reprovadas.items()) or '-'} |"
        )
        amostras.append((nome, frases, motivos))

    texto = [
        "# Comparação de prompts para as explicações",
        "",
        f"Modelo `Qwen/Qwen3-0.6B`, geração determinística, {len(objetos)} objetos diferentes das contratações sinalizadas. "
        "Script: [`Code/Modeling/comparar_prompts.py`](../../Code/Modeling/comparar_prompts.py).",
        "",
        "| Prompt | Aprovadas na conferência | Cópias literais entre as aprovadas | Palavras (média) | Tempo médio | Motivos de reprovação |",
        "|---|---|---|---|---|---|",
        *linhas,
        "",
        "## Textos dos prompts",
        "",
    ]
    for nome, (instrucao, exemplos) in PROMPTS.items():
        texto += [f"**{nome}**", "", f"> {instrucao}", ""]
        if exemplos:
            texto += [f"Exemplo enviado antes do objeto: \"{exemplos[0]['content']}\" Resposta: \"{exemplos[1]['content']}\"", ""]
    texto += ["## Saídas", ""]
    for i, objeto in enumerate(objetos):
        texto += [f"### Objeto {i + 1}", "", f"{objeto[:400]}", ""]
        for nome, frases, motivos in amostras:
            texto.append(f"- **{nome[0]}** ({motivos[i] or 'aprovada'}): {frases[i]}")
        texto.append("")
    SAIDA.write_text("\n".join(texto), encoding="utf-8", newline="\n")
    print("\n".join(linhas))


if __name__ == "__main__":
    main()
