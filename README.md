# Radar da Transparência em Contratações Públicas

Projeto de Bloco — **entrega final**
Pilar ESG: **Governança** | **ODS 16** — Paz, Justiça e Instituições Eficazes

Repositório: **https://github.com/caioalmeida-commits/caio_henrique_PB**

Dashboard online: **https://caio-henrique-pb.streamlit.app** (Streamlit Community Cloud; depois de um tempo sem acesso o app hiberna e o primeiro carregamento demora alguns minutos)

## O que a solução faz

- Coleta pela API do PNCP as contratações do Distrito Federal publicadas de 01/08/2026 a 31/10/2026 (6.072 na base) — [`Code/DataAcquisition/coleta_pncp.py`](Code/DataAcquisition/coleta_pncp.py)
- Coleta por web scraping 39 notícias da CGU — [`Code/DataAcquisition/scraping_noticias_cgu.py`](Code/DataAcquisition/scraping_noticias_cgu.py)
- Sinaliza contratações com valor estimado muito acima do padrão da modalidade (163) — [`Code/Modeling/detectar_atipicos.py`](Code/Modeling/detectar_atipicos.py)
- Explica cada sinalizada com um LLM local (Qwen3-0.6B) e conferência por código — [`Code/Modeling/explicar_atipicos.py`](Code/Modeling/explicar_atipicos.py)
- Resume notícias ou texto livre com um LLM local (`ptt5-base-summ`) na rota `POST /processar_texto`
- Dashboard em Streamlit sobre uma API FastAPI

## Problema, impacto e ODS

Os dados de compras públicas são abertos, mas o volume impede a leitura manual. No recorte coletado, 163 de 6.072 contratações (2,7%) são separadas para conferência, cada uma com explicação e link para o PNCP. Isso apoia o controle social do gasto público (pilar Governança, ODS 16, metas 16.6 e 16.10, e ODS 12, meta 12.7). Detalhes no [relatório final](Docs/Project/project_final_report.md).

## Artefatos CRISP-DM e TDSP

- [Project Charter](Docs/Project/project_charter.md)
- [Organização do projeto (CRISP-DM e TDSP)](Docs/Project/organizacao_projeto.md)
- [Data Summary Report](Docs/DataReport/data_summary_report.md)
- [Escolha do modelo de linguagem](Docs/Model/escolha_do_modelo_llm.md), [comparação de prompts](Docs/Model/comparacao_prompts.md) e [preparação para LLM](Docs/Model/preparacao_llm.md)
- [Relatório final](Docs/Project/project_final_report.md)

## Estrutura

```
├── Code/
│   ├── API/                 # API FastAPI (main.py, llm.py, modelos_llm.py, erros.py)
│   ├── DataAcquisition/     # scraping das notícias (BeautifulSoup) e coleta pela API do PNCP
│   ├── DataPrep/            # limpeza das notícias e contratações, corpus para LLM
│   ├── Modeling/            # valores atípicos, explicações e avaliação dos modelos
│   └── Operationalization/  # acesso do app à API (utils.py)
├── Data/                    # raw, interim, processed
├── Docs/                    # Project, DataReport, Model
├── Sample_Data/             # amostra de contratações e exemplo de upload
├── app/                     # app Streamlit (app.py + paginas/)
├── tests/                   # testes da API e da sinalização
├── requirements.txt
└── README.md
```

## Ambiente

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux/macOS
source .venv/bin/activate

pip install -r requirements.txt
```

Use Python 3.12. Na primeira execução a API baixa o modelo do Hugging Face (cerca de 0,9 GB) para o cache local; depois disso roda sem internet. A versão do `transformers` está fixada em `<5` porque a v5 removeu o pipeline de resumo usado na avaliação.

## Implantação e problemas conhecidos

A versão online roda no Streamlit Community Cloud com repositório `caioalmeida-commits/caio_henrique_PB`, branch `main`, arquivo `app/app.py` e Python 3.12 (escolhido em *Advanced settings*). Não há chaves nem segredos para configurar. Como só um comando é executado, o app inicia a API em um processo separado.

| Problema | Causa | Solução adotada |
|---|---|---|
| Python fecha com violação de acesso no Windows | `pyarrow` carregado antes do `sentencepiece` | `sentencepiece` é importado primeiro na API e nos testes; no app online a API roda em outro processo |
| Instalação baixa o PyTorch com GPU no Linux | índice padrão do pip | `requirements.txt` aponta para o índice de CPU do PyTorch |
| Resumo para de funcionar com `transformers` 5 | pipeline removido | versão fixada abaixo de 5 |
| `API indisponível` no app | API fora do ar ou porta 8000 ocupada | iniciar `uvicorn Code.API.main:app` ou liberar a porta; `API_URL` aponta para outro endereço |
| `/health` em `degradado` | modelo não baixou (rede ou disco) | conferir o campo `erro`, liberar cerca de 1 GB e reiniciar a API |
| App online demora a abrir | hibernação e novo download do modelo | abrir o link alguns minutos antes |
| Contratações enviadas somem na versão online | o disco do serviço é temporário | para guardar envios, rodar localmente |

Hardware usado: CPU com 16 núcleos lógicos, 6,3 GB de RAM, sem GPU, Windows 11. Reserve cerca de 3 GB de disco para as bibliotecas e o modelo de resumo.

## Executar

Em dois terminais, na raiz do projeto (se só o app for iniciado, ele mesmo sobe a API):

```bash
uvicorn Code.API.main:app
```

```bash
streamlit run app/app.py
```

- App: http://localhost:8501
- Documentação interativa da API (Swagger): http://127.0.0.1:8000/docs
- Estado do modelo: http://127.0.0.1:8000/health

Os filtros e as marcações ficam no estado de sessão e continuam ao trocar de página; as consultas à API são guardadas em cache por 5 minutos e o cache das contratações é limpo a cada envio.

O modelo é carregado na inicialização da API. Se a carga falhar, a API continua no ar e `/processar_texto` responde `503` até o problema ser resolvido.

Variáveis de ambiente (opcionais):

| Variável | Padrão | Função |
|----------|--------|--------|
| `MODELO_RESUMO` | `recogna-nlp/ptt5-base-summ` | Modelo do Hugging Face usado no resumo |
| `TEMPO_LIMITE_S` | `60` | Tempo máximo de geração de cada resumo, em segundos |
| `CARREGAR_MODELO` | `1` | `0` sobe a API sem carregar o modelo |
| `API_URL` | `http://127.0.0.1:8000` | Endereço da API usado pelo app |

Páginas do app (menu lateral):

| Página | Função |
|--------|--------|
| Contratações | Tabela com filtros por órgão, período, modalidade, UF e valor, marcação para revisão e download |
| Estatísticas e Gráficos | Indicadores, barras, série temporal, distribuição por faixa de valor e boxplot em escala logarítmica (Altair) |
| Contratações Atípicas | Contratos sinalizados, gráfico, explicação de cada um e link para o PNCP |
| Notícias e Nuvem de Palavras | Notícias da CGU, filtros, gráfico por categoria e nuvem de palavras |
| Resumo de Notícias com IA | Resumo de uma notícia coletada ou de texto livre, gerado pelo modelo local |
| Upload e Download | Envio de contratação por formulário ou CSV (POST), com validação linha a linha (até 500 linhas), e download da base |

## API

| Método | Rota | Função |
|--------|------|--------|
| GET | `/contratacoes` | Lista contratações (PNCP + enviadas). Filtros opcionais: `modalidade`, `uf`, `valor_min`, `valor_max`, `limite` (padrão 100, máximo 20000) |
| GET | `/contratacoes_atipicas` | Contratações sinalizadas, com a explicação. Filtros opcionais: `modalidade`, `limite` |
| POST | `/contratacoes` | Adiciona uma contratação. Retorna `201` com o registro, `409` se o `id_contratacao` já existir e `422` se os dados forem inválidos |
| GET | `/noticias` | Lista as notícias da CGU coletadas. Filtros opcionais: `categoria`, `limite`; `incluir_texto=true` inclui o texto completo |
| POST | `/processar_texto` | Resume um texto com o modelo local |
| GET | `/health` | Estado da API e do modelo (`ok` ou `degradado`) |

### POST /processar_texto

Entrada:

| Campo | Tipo | Regra |
|-------|------|-------|
| `texto` | string | obrigatório, de 50 a 10000 caracteres (espaços nas pontas são removidos) |
| `tipo_analise` | string | opcional, somente `"resumo"` |
| `max_tokens_resumo` | inteiro | opcional, de 32 a 256 (padrão 128) |

```bash
curl -X POST http://127.0.0.1:8000/processar_texto -H "Content-Type: application/json" -d '{"texto":"A Controladoria-Geral da União e a Polícia Federal realizam, nesta quarta-feira, uma operação para apurar suspeitas de desvio de recursos públicos destinados à saúde. Os investigadores analisaram contratos e identificaram indícios de sobrepreço.","max_tokens_resumo":96}'
```

Resposta `200`:

```json
{
  "tipo_analise": "resumo",
  "modelo": "recogna-nlp/ptt5-base-summ",
  "texto_original": "...",
  "resultado": "...",
  "estatisticas": {
    "palavras_texto": 0,
    "palavras_resultado": 0,
    "tokens_entrada": 0,
    "tokens_saida": 0,
    "entrada_truncada": false,
    "taxa_compressao": 0.0
  },
  "aviso": null,
  "tempo_ms": 0
}
```

Erros (todos no formato `{"codigo": "...", "mensagem": "...", "detalhes": [...]}`):

| Status | `codigo` | Quando |
|--------|----------|--------|
| 422 | `entrada_invalida` | Campo ausente, texto curto ou longo demais, `tipo_analise` ou `max_tokens_resumo` inválidos, JSON malformado |
| 503 | `modelo_indisponivel` | Modelo não carregado ou com falha na carga |
| 504 | `tempo_esgotado` | A geração passou de `TEMPO_LIMITE_S` |
| 500 | `falha_no_processamento` | O modelo falhou ao gerar o resumo |
| 500 | `erro_interno` | Erro inesperado na API |

As demais rotas também devolvem os erros 404, 405 e 409 nesse formato.

Exemplos das rotas anteriores:

```bash
curl "http://127.0.0.1:8000/contratacoes?uf=DF&modalidade=Dispensa&valor_min=500000"
```

```bash
curl "http://127.0.0.1:8000/noticias?categoria=INVESTIGA%C3%87%C3%83O&incluir_texto=true&limite=3"
```

As contratações enviadas por POST são gravadas em `Data/processed/contratacoes_enviadas.csv` (fora do versionamento).

## Coleta e preparação dos dados

A base e as explicações já estão no repositório; não é preciso rodar estes passos para usar o app. Para refazer, nesta ordem:

```bash
python Code/DataAcquisition/coleta_pncp.py --inicio 20260801 --fim 20261031 --uf DF   # demora mais de 20 minutos
python Code/DataPrep/preparar_contratacoes.py
python Code/Modeling/detectar_atipicos.py
python Code/Modeling/explicar_atipicos.py     # baixa o Qwen3-0.6B (cerca de 1,5 GB); demora em CPU
python Code/DataAcquisition/scraping_noticias_cgu.py
python Code/DataPrep/preparar_noticias.py
```

## Ética na coleta

O `robots.txt` do gov.br (consultado em 03/12/2026) não bloqueia as páginas de notícias da CGU para agentes genéricos. O scraper lê só páginas públicas, sem login, identifica-se no `User-Agent` e espera 1 segundo entre requisições. A API do PNCP é pública; cada página baixada fica em cache local para não ser pedida de novo, com no máximo 4 requisições paralelas por padrão. CPFs que apareçam no texto das contratações são mascarados na preparação.

## Avaliação dos modelos

```bash
python Code/Modeling/avaliar_modelos.py   # -> Docs/Model/avaliacao_modelos.json e avaliacao_modelos_amostras.md
python Code/Modeling/comparar_prompts.py   # -> Docs/Model/comparacao_prompts.md
```

## Testes

```bash
pytest
```

Os testes da rota usam um sumarizador de mentira, então rodam sem baixar o modelo. Para incluir o teste com o modelo de verdade:

```bash
# Windows (PowerShell)
$env:RODAR_MODELO_REAL = "1"; pytest
# Linux/macOS
RODAR_MODELO_REAL=1 pytest
```

## Uso de IA

Ferramenta: Claude (Anthropic), modelo Claude Sonnet 5.5, via Claude Code. Foi usado na escrita do código, dos testes e da documentação, na execução da coleta e das avaliações e na verificação das informações dos modelos. Na redação do relatório do TP5 também foi usado o ChatGPT (OpenAI).
