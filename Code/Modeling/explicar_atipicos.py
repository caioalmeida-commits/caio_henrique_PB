"""
Gera a explicação em linguagem simples de cada contratação sinalizada.

Os números da explicação são escritos pelo código. O LLM local (Qwen3-0.6B) só descreve o objeto,
e a frase é conferida: se tiver número que não está no objeto, termo de julgamento, assunto
diferente ou tamanho errado, entra no lugar o começo do próprio objeto.

Uso (na raiz do projeto):
    python Code/Modeling/explicar_atipicos.py
"""

import re
import unicodedata
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[2]
ARQUIVO = BASE_DIR / "Data" / "processed" / "contratacoes_atipicas.csv"
MODELO = "Qwen/Qwen3-0.6B"
INSTRUCAO = (
    "Você explica compras públicas para cidadãos. Leia o objeto da contratação e responda com uma única frase "
    "curta, em português simples, dizendo o que está sendo contratado. Use somente o texto recebido. "
    "Não cite valores, não dê opinião e não fale em irregularidade."
)
JULGAMENTOS = re.compile(r"fraud|irregular|corrup|superfatur|sobrepre|suspeit|ilegal|desvi", re.I)


def radicais(texto: str) -> set[str]:
    sem_acento = unicodedata.normalize("NFKD", texto.lower()).encode("ascii", "ignore").decode()
    return {p[:5] for p in re.findall(r"[a-z]{5,}", sem_acento)}


def conferir(frase: str, objeto: str) -> str | None:
    if not 5 <= len(frase.split()) <= 45:
        return "tamanho"
    if any(c.isalpha() and not unicodedata.name(c, "").startswith(("LATIN", "FEMININE", "MASCULINE")) and c not in objeto for c in frase):
        return "caracteres de outro alfabeto"
    if not frase.rstrip(' "”)').endswith((".", "!", "?")):
        return "frase cortada"
    if set(re.findall(r"\d+", frase)) - set(re.findall(r"\d+", objeto)):
        return "número fora do objeto"
    if JULGAMENTOS.search(frase) and not JULGAMENTOS.search(objeto):
        return "julgamento"
    palavras = radicais(frase)
    if not palavras or len(palavras & radicais(objeto)) / len(palavras) < 0.5:
        return "assunto diferente do objeto"
    return None


def trecho(objeto: str, limite: int = 30) -> str:
    palavras = objeto.split()
    return " ".join(palavras[:limite]) + ("..." if len(palavras) > limite else "")


def reais(valor: float) -> str:
    return "R$ " + f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def montar(linha: pd.Series, frase: str) -> str:
    vezes = f"{linha['vezes_a_mediana']:.1f}".replace(".", ",")
    return (
        f"Valor estimado de {reais(linha['valor_estimado'])}, {vezes} vezes a mediana de "
        f"{reais(linha['mediana_modalidade'])} da modalidade {linha['modalidade']}. "
        f"O que está sendo contratado: {frase}"
    )


def carregar_modelo(instrucao: str = INSTRUCAO, exemplos: list[dict] | None = None):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(MODELO)
    modelo = AutoModelForCausalLM.from_pretrained(MODELO).eval()

    def gerar(objeto: str) -> str:
        mensagens = [{"role": "system", "content": instrucao}, *(exemplos or []), {"role": "user", "content": f"Objeto: {objeto[:900]}"}]
        entrada = tokenizer.apply_chat_template(
            mensagens, add_generation_prompt=True, enable_thinking=False, return_tensors="pt", return_dict=True
        )
        with torch.no_grad():
            saida = modelo.generate(**entrada, max_new_tokens=90, do_sample=False, repetition_penalty=1.1)
        return " ".join(tokenizer.decode(saida[0][entrada["input_ids"].shape[1]:], skip_special_tokens=True).split())

    return gerar


def main() -> None:
    df = pd.read_csv(ARQUIVO)
    for coluna in ("explicacao", "origem_frase", "frase_do_modelo", "motivo_descarte"):
        if coluna not in df:
            df[coluna] = ""
        df[coluna] = df[coluna].fillna("").astype(str)
    pendentes = df.index[df["frase_do_modelo"] == ""]
    gerar = carregar_modelo() if len(pendentes) else None
    for n, i in enumerate(pendentes, 1):
        df.at[i, "frase_do_modelo"] = gerar(df.at[i, "objeto"])
        df.to_csv(ARQUIVO, index=False)
        print(f"{n}/{len(pendentes)}", flush=True)
    for i, linha in df.iterrows():
        motivo = conferir(linha["frase_do_modelo"], linha["objeto"])
        df.at[i, "motivo_descarte"] = motivo or ""
        df.at[i, "origem_frase"] = "regra" if motivo else "modelo"
        df.at[i, "explicacao"] = montar(linha, trecho(linha["objeto"]) if motivo else linha["frase_do_modelo"])
    df.to_csv(ARQUIVO, index=False)
    print(df["origem_frase"].value_counts().to_string())


if __name__ == "__main__":
    main()
