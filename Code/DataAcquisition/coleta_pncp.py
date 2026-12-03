"""
Coleta as contratações publicadas no PNCP (API pública de consulta).

Uso (na raiz do projeto):
    python Code/DataAcquisition/coleta_pncp.py --inicio 20260801 --fim 20261031 --uf DF

Cada página baixada fica em Data/raw/pncp/, então a coleta pode ser interrompida e retomada.
"""

import argparse
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

import requests

BASE_URL = "https://pncp.gov.br/api/consulta/v1/contratacoes/publicacao"
RAW_DIR = Path(__file__).resolve().parents[2] / "Data" / "raw" / "pncp"
MODALIDADES = {4: "Concorrência - Eletrônica", 6: "Pregão - Eletrônico", 8: "Dispensa", 9: "Inexigibilidade"}
TENTATIVAS = 6


def consultar_pagina(inicio: str, fim: str, uf: str, modalidade: int, pagina: int) -> dict:
    destino = RAW_DIR / f"{uf}_{inicio}_{fim}_m{modalidade}_p{pagina:04d}.json"
    if destino.exists():
        return json.loads(destino.read_text(encoding="utf-8"))
    params = {
        "dataInicial": inicio,
        "dataFinal": fim,
        "codigoModalidadeContratacao": modalidade,
        "uf": uf,
        "pagina": pagina,
        "tamanhoPagina": 50,
    }
    for tentativa in range(1, TENTATIVAS + 1):
        try:
            resposta = requests.get(BASE_URL, params=params, timeout=120)
            if resposta.status_code == 204:
                dados = {"data": [], "totalRegistros": 0, "totalPaginas": 0}
            else:
                resposta.raise_for_status()
                dados = resposta.json()
            destino.write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
            return dados
        except (requests.RequestException, ValueError):
            if tentativa == TENTATIVAS:
                raise
            time.sleep(10 * tentativa)


def coletar(inicio: str, fim: str, uf: str, paralelas: int = 4) -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    pendentes, resumo = [], {}
    for modalidade, nome in MODALIDADES.items():
        primeira = consultar_pagina(inicio, fim, uf, modalidade, 1)
        resumo[nome] = primeira.get("totalRegistros", 0)
        print(f"{nome}: {resumo[nome]} registros em {primeira.get('totalPaginas', 0)} páginas", flush=True)
        pendentes += [(modalidade, p) for p in range(2, primeira.get("totalPaginas", 0) + 1)]
    falhas = []
    with ThreadPoolExecutor(max_workers=paralelas) as executor:
        tarefas = {executor.submit(consultar_pagina, inicio, fim, uf, m, p): (m, p) for m, p in pendentes}
        for n, tarefa in enumerate(as_completed(tarefas), 1):
            if tarefa.exception():
                falhas.append(tarefas[tarefa])
            if n % 10 == 0 or n == len(tarefas):
                print(f"{n}/{len(tarefas)} páginas, {len(falhas)} falhas", flush=True)
    registro = {"uf": uf, "inicio": inicio, "fim": fim, "coletado_em": datetime.now().isoformat(timespec="seconds"),
                "total_informado_pela_api": resumo, "paginas_com_falha": falhas}
    (RAW_DIR / "coleta.json").write_text(json.dumps(registro, ensure_ascii=False, indent=2), encoding="utf-8")
    if falhas:
        raise SystemExit(f"{len(falhas)} páginas falharam. Rode o mesmo comando de novo para completar.")
    print("Coleta completa.")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--inicio", default="20260801", help="AAAAMMDD")
    parser.add_argument("--fim", default="20261031", help="AAAAMMDD")
    parser.add_argument("--uf", default="DF")
    parser.add_argument("--paralelas", type=int, default=4)
    args = parser.parse_args()
    coletar(args.inicio, args.fim, args.uf, args.paralelas)


if __name__ == "__main__":
    main()
