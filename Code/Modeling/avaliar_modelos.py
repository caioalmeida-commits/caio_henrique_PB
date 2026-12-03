"""
Compara modelos locais de sumarização nas notícias da CGU (etapa de modelagem do TP4).

Uso:
    python Code/Modeling/avaliar_modelos.py

Saída:
    Docs/Model/avaliacao_modelos.json
    Docs/Model/avaliacao_modelos_amostras.md
"""

import sentencepiece  # noqa: F401  (antes do pandas: no Windows, o pyarrow carregado primeiro derruba o sentencepiece)

import gc
import json
import re
import statistics
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import psutil
import torch
from transformers import AutoModelForCausalLM, AutoModelForSeq2SeqLM, AutoTokenizer, T5Tokenizer

BASE_DIR = Path(__file__).resolve().parents[2]
NOTICIAS = BASE_DIR / "Data" / "processed" / "noticias_limpas.csv"
SAIDA = BASE_DIR / "Docs" / "Model"
AMOSTRA = 8

CANDIDATOS = [
    {"id": "recogna-nlp/ptt5-base-summ", "tipo": "seq2seq", "licenca": "MIT", "pesos_mb": 891.6},
    {"id": "recogna-nlp/ptt5-base-summ-xlsum", "tipo": "seq2seq", "licenca": "CC BY-NC-SA 4.0", "pesos_mb": 891.6},
    {"id": "Qwen/Qwen3-0.6B", "tipo": "causal", "licenca": "Apache 2.0", "pesos_mb": 1503.3},
]

sys.stdout.reconfigure(encoding="utf-8")
processo = psutil.Process()


def palavras(texto):
    return re.findall(r"\w+", texto.lower())


def rouge_n(candidato, referencia, n):
    def ngramas(tokens):
        return [tuple(tokens[i : i + n]) for i in range(len(tokens) - n + 1)]

    c, r = ngramas(palavras(candidato)), ngramas(palavras(referencia))
    if not c or not r:
        return 0.0
    comuns = sum(min(c.count(g), r.count(g)) for g in set(c))
    if comuns == 0:
        return 0.0
    precisao, revocacao = comuns / len(c), comuns / len(r)
    return 2 * precisao * revocacao / (precisao + revocacao)


def rouge_l(candidato, referencia):
    a, b = palavras(candidato), palavras(referencia)
    if not a or not b:
        return 0.0
    tabela = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i, x in enumerate(a, 1):
        for j, y in enumerate(b, 1):
            tabela[i][j] = tabela[i - 1][j - 1] + 1 if x == y else max(tabela[i - 1][j], tabela[i][j - 1])
    lcs = tabela[-1][-1]
    if lcs == 0:
        return 0.0
    precisao, revocacao = lcs / len(a), lcs / len(b)
    return 2 * precisao * revocacao / (precisao + revocacao)


def sem_apoio(resumo, texto):
    base = texto.lower()
    numeros = [n for n in re.findall(r"\d+", resumo) if n not in texto]
    nomes = [p for p in re.findall(r"(?<![.!?]\s)(?<!^)\b[A-ZÁÉÍÓÚÂÊÔÃÕÇ][\wáéíóúâêôãõç]{3,}", resumo) if p.lower() not in base]
    return len(numeros), len(nomes)


def carregar(candidato):
    if candidato["tipo"] == "seq2seq":
        return T5Tokenizer.from_pretrained(candidato["id"]), AutoModelForSeq2SeqLM.from_pretrained(candidato["id"])
    return AutoTokenizer.from_pretrained(candidato["id"]), AutoModelForCausalLM.from_pretrained(candidato["id"], torch_dtype=torch.float32)


def resumir(candidato, tokenizer, modelo, texto):
    if candidato["tipo"] == "seq2seq":
        entrada = tokenizer.encode(texto, max_length=512, truncation=True, return_tensors="pt")
        saida = modelo.generate(entrada, max_length=256, min_length=32, num_beams=5, no_repeat_ngram_size=3, early_stopping=True)
        return tokenizer.decode(saida[0], skip_special_tokens=True).strip()
    mensagens = [{"role": "user", "content": f"Resuma o texto a seguir em português, em até 3 frases, sem inventar informações.\n\nTexto:\n{texto}"}]
    prompt = tokenizer.apply_chat_template(mensagens, tokenize=False, add_generation_prompt=True, enable_thinking=False)
    entrada = tokenizer(prompt, return_tensors="pt", truncation=True, max_length=1500)
    saida = modelo.generate(**entrada, max_new_tokens=160, do_sample=False)
    return tokenizer.decode(saida[0][entrada["input_ids"].shape[1] :], skip_special_tokens=True).strip()


def lead(texto, limite=45):
    return " ".join(texto.split()[:limite])


df = pd.read_csv(NOTICIAS)
df = df[df["texto"].notna() & df["resumo"].notna()].sort_values("id").reset_index(drop=True)
amostra = df.iloc[np.linspace(0, len(df) - 1, AMOSTRA).astype(int)].reset_index(drop=True)
print(f"{len(df)} notícias com texto e resumo; amostra de {len(amostra)} (ids {amostra['id'].tolist()})")
print(f"Palavras do texto na amostra: média {statistics.mean(len(t.split()) for t in amostra['texto']):.0f}; referência (resumo do site): média {statistics.mean(len(t.split()) for t in amostra['resumo']):.0f}\n")

resultados, amostras_md = [], []
base_lead = {"modelo": "Baseline: primeiras 45 palavras do texto"}
for k, nome in (("rouge1", 1), ("rouge2", 2)):
    base_lead[k] = statistics.mean(rouge_n(lead(t), r, nome) for t, r in zip(amostra["texto"], amostra["resumo"]))
base_lead["rougeL"] = statistics.mean(rouge_l(lead(t), r) for t, r in zip(amostra["texto"], amostra["resumo"]))
resultados.append(base_lead)

for candidato in CANDIDATOS:
    gc.collect()
    ram_antes = processo.memory_info().rss
    inicio = time.perf_counter()
    tokenizer, modelo = carregar(candidato)
    modelo.eval()
    carga = time.perf_counter() - inicio
    parametros = sum(p.numel() for p in modelo.parameters())
    with torch.no_grad():
        resumir(candidato, tokenizer, modelo, amostra["texto"][0])
    ram_max = processo.memory_info().rss
    tempos, resumos = [], []
    for texto in amostra["texto"]:
        inicio = time.perf_counter()
        with torch.no_grad():
            resumos.append(resumir(candidato, tokenizer, modelo, texto))
        tempos.append(time.perf_counter() - inicio)
        ram_max = max(ram_max, processo.memory_info().rss)
    ram = (ram_max - ram_antes) / 1e6
    print(f"=== {candidato['id']} | {parametros / 1e6:.0f} M parâmetros | carga {carga:.1f} s | RAM +{ram:.0f} MB (após gerar)")
    r1 = statistics.mean(rouge_n(s, r, 1) for s, r in zip(resumos, amostra["resumo"]))
    r2 = statistics.mean(rouge_n(s, r, 2) for s, r in zip(resumos, amostra["resumo"]))
    rl = statistics.mean(rouge_l(s, r) for s, r in zip(resumos, amostra["resumo"]))
    apoio = [sem_apoio(s, t) for s, t in zip(resumos, amostra["texto"])]
    resultados.append({
        "modelo": candidato["id"], "tipo": candidato["tipo"], "licenca": candidato["licenca"], "pesos_mb": candidato["pesos_mb"],
        "parametros_milhoes": round(parametros / 1e6), "carga_s": round(carga, 1), "ram_adicional_mb": round(ram),
        "latencia_media_s": round(statistics.mean(tempos), 1), "latencia_mediana_s": round(statistics.median(tempos), 1), "latencia_max_s": round(max(tempos), 1),
        "palavras_resumo_media": round(statistics.mean(len(s.split()) for s in resumos)), "rouge1": r1, "rouge2": r2, "rougeL": rl,
        "numeros_sem_apoio": sum(a[0] for a in apoio), "termos_capitalizados_sem_apoio": sum(a[1] for a in apoio),
    })
    amostras_md.append(f"## {candidato['id']}\n" + "".join(f"\n**Amostra {i + 1}.** {amostra['titulo'][i]}\n\n> {resumos[i]}\n" for i in (0, 3, 6)))
    print(f"  latência média {statistics.mean(tempos):.1f} s | ROUGE-1 {r1:.3f} ROUGE-2 {r2:.3f} ROUGE-L {rl:.3f} | números sem apoio {sum(a[0] for a in apoio)} | termos sem apoio {sum(a[1] for a in apoio)}")
    del modelo, tokenizer
    gc.collect()

SAIDA.mkdir(parents=True, exist_ok=True)
(SAIDA / "avaliacao_modelos.json").write_text(json.dumps({"amostra_ids": amostra["id"].tolist(), "resultados": resultados}, ensure_ascii=False, indent=2), encoding="utf-8")
referencia = "\n".join(f"**Amostra {i + 1}.** {amostra['titulo'][i]}\n\n> Resumo do site: {amostra['resumo'][i]}\n" for i in (0, 3, 6))
(SAIDA / "avaliacao_modelos_amostras.md").write_text("# Amostras de resumos gerados\n\n## Referência (resumo publicado no site da CGU)\n\n" + referencia + "\n" + "\n".join(amostras_md), encoding="utf-8")
print("\nResultados salvos em", SAIDA)
