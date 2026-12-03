# Organização do Projeto — CRISP-DM e TDSP

## 1. Por que os dois métodos

O CRISP-DM organiza **o que precisa ser feito** em cada fase analítica do projeto.
O TDSP organiza **como o time trabalha**: quais papéis existem, quais artefatos cada
estágio precisa entregar e como o código e os dados ficam versionados. Neste projeto
uso o CRISP-DM para guiar o raciocínio analítico e o TDSP para a estrutura de pastas,
artefatos e ciclo de vida. Como o projeto é individual, acumulo os quatro papéis do
TDSP (Project Lead, Data Scientist, Project Manager e Solution Architect).

## 2. Ciclo de vida TDSP aplicado ao projeto (entrega final)

| Estágio TDSP | O que fiz | Artefatos | Status |
|--------------|-----------|-----------|--------|
| **Business Understanding** | Problema de transparência em contratações, metas, ODS 16 e público | `Docs/Project/project_charter.md` | Concluído |
| **Data Acquisition & Understanding** | Coleta pela API do PNCP (DF, ago–out/2026) e scraping das notícias da CGU; exploração e qualidade | `Code/DataAcquisition`, `Code/DataPrep`, `Data/`, `Docs/DataReport` | Concluído para uma fonte de contratações; Portal da Transparência e Compras.gov.br não integrados |
| **Modeling** | Valores atípicos por z-score modificado; explicação com Qwen3-0.6B; comparação de sumarizadores | `Code/Modeling`, `Docs/Model` | Concluído, sem base rotulada para medir a sinalização |
| **Deployment** | API FastAPI e dashboard Streamlit, publicado no Streamlit Community Cloud | `Code/API`, `Code/Operationalization`, `app/`, `README.md` | Concluído: <https://caio-henrique-pb.streamlit.app> |
| **Acceptance** | Conferência de evidências e limites | `Docs/Project/project_final_report.md` | Concluído |

Os papéis do diagrama TDSP, neste projeto individual, ficam assim:
- **Project Lead:** cria o repositório a partir do template e faz os checkpoints de cada entrega.
- **Project Manager:** mantém o Project Charter e a documentação final.
- **Data Scientist:** coleta, explora, faz feature engineering e o modelo/regra de detecção.
- **Solution Architect:** define a arquitetura (coleta → tratamento → API → app) e o pipeline de dados.

## 3. Correspondência com o CRISP-DM (entrega final)

| CRISP-DM | Estágio TDSP | Situação |
|----------|--------------|----------|
| Business Understanding | Business Understanding | Concluído |
| Data Understanding | Data Acquisition & Understanding | Data Summary Report atualizado com a base do PNCP |
| Data Preparation | Data Acquisition & Understanding | `preparar_contratacoes.py` e `preparar_noticias.py` |
| Modeling | Modeling | Valores atípicos, explicações e resumo de texto |
| Evaluation | Modeling / Acceptance | ROUGE em 8 notícias; taxa de sinalização em 3 cortes; comparação de 3 prompts; conferência por código das explicações; testes automatizados |
| Deployment | Deployment | API e dashboard |

## 4. Ambiente de desenvolvimento

- Controle de versão com **Git** e repositório público no GitHub (link no `README.md`).
- `.gitignore` cobre ambiente virtual, cache do Python e os subdiretórios de `Data/` que
  não devem ser versionados por completo (apenas a amostra, as notícias coletadas e os
  arquivos processados delas ficam versionados como evidência da coleta; as contratações
  enviadas por POST ficam fora).
- `requirements.txt` fixa as versões das bibliotecas usadas (Streamlit, pandas, requests,
  BeautifulSoup, WordCloud, matplotlib, Altair, FastAPI, Uvicorn, pytest, PyTorch,
  Transformers, SentencePiece, psutil).

## 5. Estrutura de diretórios

```
caio_henrique_PB/
├── Code/
│   ├── API/                 # API FastAPI (dados, LLM local e tratamento de erros)
│   ├── DataAcquisition/     # coleta pela API do PNCP e web scraping das notícias
│   ├── DataPrep/            # limpeza das contratações e notícias; corpus para LLM
│   ├── Modeling/            # valores atípicos, explicações, comparação de modelos e prompts
│   └── Operationalization/  # acesso do app à API (cache de carregamento)
├── Data/                    # raw, interim, processed
├── Docs/                    # Project, DataReport, Model
├── Sample_Data/             # amostra de contratações e exemplo de upload
├── app/                     # aplicação Streamlit (app.py + paginas/)
├── tests/                   # testes automatizados
├── requirements.txt
└── README.md
```
