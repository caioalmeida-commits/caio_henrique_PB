# Data Summary Report

**Projeto:** Radar da Transparência em Contratações Públicas
**Situação:** entrega final, com contratações do PNCP e notícias da CGU servidas por uma API FastAPI.

## 1. Fontes de dados

| # | Fonte | Forma de acesso | Tipo de dado | Objetivo de uso no projeto | Status |
|---|-------|-----------------|--------------|----------------------------|--------|
| F1 | PNCP — Portal Nacional de Contratações Públicas (`pncp.gov.br/api/consulta`) | API REST pública, JSON, sem autenticação | Estruturado: contratações por data de publicação (órgão, modalidade, objeto, valor estimado, situação) | Base principal do dashboard: volume, valores e modalidades das contratações | **Coletada na entrega final**: 6.439 registros do DF, agosto a outubro de 2026 |
| F2 | Portal da Transparência do Governo Federal (`api.portaldatransparencia.gov.br`) | API REST, JSON, requer chave de API gratuita | Estruturado: contratos, licitações, fornecedores, órgãos | Complementar F1 com dados de execução e de fornecedor (CNPJ, situação) | Não integrada |
| F3 | Dados Abertos Compras.gov.br (`dadosabertos.compras.gov.br`) | API REST, JSON | Estruturado: itens de contratação, catálogo de materiais/serviços | Padronizar o objeto contratado para comparar preços entre contratos semelhantes | Não integrada |
| F4 | **CGU — Notícias** (`gov.br/cgu/pt-br/assuntos/noticias/2026/defeso-eleitoral`) | Web scraping (BeautifulSoup + requests), com paginação e leitura de cada notícia | Semiestruturado: HTML → título, data, categoria, resumo, URL e texto completo | Contexto qualitativo (nuvem de palavras, contagem por categoria, tabela no app) e corpus para as tarefas de LLM | **Recoletado no TP3** — 39 notícias em `Data/raw/noticias_cgu.csv` e `Data/raw/noticias_cgu.txt` |
| F5 | IBGE — Localidades (`servicodados.ibge.gov.br/api/v1/localidades`) | API REST, JSON | Estruturado: municípios, UFs, códigos | Enriquecer os registros com UF/região para os filtros geográficos | Não integrada |
| F6 | Envios do usuário (formulário e CSV) | `POST /contratacoes` da API FastAPI, a partir da página Upload e Download | Estruturado: mesmo esquema da amostra de contratações | Permitir que o usuário complemente a base com dados próprios | **Implementado no TP3** — gravados em `Data/processed/contratacoes_enviadas.csv` |
| F7 | Modelos de linguagem locais (Hugging Face) | Execução local com `transformers` | Texto gerado | Resumo de notícias e explicação das contratações atípicas | `ptt5-base-summ` e `Qwen3-0.6B` em uso |

### 1.1 Avaliação de scraping dinâmico (Selenium)

Testei com requests (HTML estático) e com Selenium (Chrome headless, HTML renderizado) as
páginas que o projeto usa ou poderia usar:

| Página | HTML estático | HTML renderizado (Selenium) | Conclusão |
|--------|---------------|-----------------------------|-----------|
| Listagem de notícias da CGU (`/assuntos/noticias/2026/defeso-eleitoral`) | 30 links de notícia; paginação por `?b_start:int=30` no HTML | 30 links de notícia; mesma paginação | Conteúdo estático: Selenium não é necessário |
| Notícia da CGU (página individual) | Texto completo em `#parent-fieldname-text` | — | Conteúdo estático |
| PNCP (`/api/consulta/v1/contratacoes/publicacao`) | API JSON, HTTP 200 | — | Coleta por API |
| Portal da Transparência (`/sancoes/ceis`) | Requisição direta retornou HTTP 405 e a página referencia captcha | — | Não usada |

Como nenhuma fonte exige interação com elementos dinâmicos, mantive BeautifulSoup e APIs,
conforme a observação do enunciado.

Outra constatação da avaliação: a listagem usada no TP2 (`/assuntos/noticias`) passou a
redirecionar (HTTP 302) para uma tela de login, e as notícias passaram a ficar em
`/assuntos/noticias/2026/defeso-eleitoral`, com outra estrutura HTML. O scraper foi
atualizado para essa estrutura.

### 1.2 Cuidados éticos na coleta

O `robots.txt` do gov.br (consultado em 03/12/2026) não bloqueia as páginas de notícias da CGU para agentes genéricos. O scraper acessa só páginas públicas, identifica-se no `User-Agent` e pausa 1 segundo entre requisições. A coleta do PNCP guarda cada página em cache para não repetir pedidos. CPFs no texto das contratações são mascarados.

## 2. Campos-chave

**Contratações (`Data/processed/contratacoes_pncp.csv`)**

| Campo | Tipo | Uso |
|-------|------|-----|
| `id_contratacao` | texto | Chave do registro (a API rejeita repetidos com HTTP 409) |
| `data_publicacao` | data | Série temporal e filtro de período |
| `orgao` | texto | Filtro e agregação por órgão |
| `uf` / `municipio` | texto | Filtro e agregação geográfica |
| `modalidade` | categórico | Comparação entre modalidades e base da regra de atipicidade |
| `objeto` | texto | Descrição do que é contratado, insumo da explicação |
| `valor_estimado` | numérico | Indicadores e detecção de valores atípicos |
| `fornecedor` / `cnpj_fornecedor` | texto | "Não informado" na coleta do PNCP; preenchidos nos envios do usuário |
| `url` | texto (link) | Página da contratação no PNCP |

**Notícias (F4 — `Data/raw/noticias_cgu.csv` → `Data/processed/noticias_limpas.csv`)**

| Campo | Tipo | Uso |
|-------|------|-----|
| `id` | inteiro | Identificador gerado em `Code/DataPrep/preparar_noticias.py` (ordem da data mais recente para a mais antiga) |
| `titulo` | texto | Exibição na tabela |
| `titulo_limpo` | texto | Título sem stopwords/pontuação, usado na nuvem de palavras |
| `data_publicacao` | data | Filtro de período |
| `categoria` | categórico | "Chapéu" exibido acima do título; em muitas notícias é o nome da operação (ex.: OPERAÇÃO RES PUBLICA). Valores ausentes viram "Sem categoria" |
| `resumo` | texto | Linha de apoio exibida na listagem |
| `url` | texto (link) | Acesso à notícia original e citação de fonte |
| `texto` | texto | Texto completo da notícia, insumo das tarefas de LLM |

## 3. Qualidade dos dados

**Contratações do PNCP.** Coleta de 03/12/2026 na rota `/v1/contratacoes/publicacao`, UF = DF, publicações de 01/08/2026 a 31/10/2026, modalidades Concorrência Eletrônica, Pregão Eletrônico, Dispensa e Inexigibilidade. Todas as páginas foram baixadas.

| Qualidade | Valor |
|---|---|
| Registros baixados (igual ao total informado pela API) | 6.439 |
| Repetidos | 0 |
| Sem valor estimado ou com valor zero (removidos) | 367 |
| Registros na base | 6.072 |
| Registros baixados com os campos-chave preenchidos | 94,3% (meta do charter: 95%) |
| Órgãos distintos | 224 |

Pontos de atenção: há valores simbólicos (mínimo de R$ 0,01); o valor é o estimado, não o pago; a consulta não traz fornecedor; credenciamentos repetem o mesmo objeto com valores altos.

**Notícias CGU** (`Data/raw/noticias_cgu.csv`, 39 registros, coleta real via scraping em
16/10/2026):

- 0% de nulos em `titulo`, `data_publicacao`, `resumo`, `url` e `texto`; 1 nulo em
  `categoria` (2,6%), tratado como "Sem categoria".
- Período coberto: 08/07/2026 a 14/10/2026 (99 dias), com 9 notícias em julho, 9 em
  agosto, 12 em setembro e 9 em outubro.
- A coleta cobre toda a listagem disponível no momento (2 páginas: 30 + 9 notícias).
- 32 categorias distintas no dado bruto (33 no processado, com "Sem categoria"), sem
  concentração forte: a mais frequente é INVESTIGAÇÃO, com 6 notícias.
- Nenhuma URL duplicada.
- Limitação: `categoria` é o chapéu da notícia, e não uma classificação temática; por isso
  há muitas categorias com uma única notícia.

Antes do PNCP, o projeto usou uma amostra fictícia de 20 contratações (`Sample_Data/amostra_contratacoes.csv`). Hoje ela serve aos testes e como reserva se a base do PNCP não existir.

## 4. Estatísticas descritivas e achados

**Contratações**

| Modalidade | Registros | Parte da quantidade | Valor total estimado | Parte do valor | Mediana |
|---|---|---|---|---|---|
| Inexigibilidade | 2.647 | 43,6% | R$ 33,06 bi | 53,7% | R$ 12.000,00 |
| Dispensa | 1.905 | 31,4% | R$ 3,19 bi | 5,2% | R$ 16.653,46 |
| Pregão Eletrônico | 1.379 | 22,7% | R$ 18,94 bi | 30,8% | R$ 773.560,00 |
| Concorrência Eletrônica | 141 | 2,3% | R$ 6,34 bi | 10,3% | R$ 8.688.473,07 |

Total estimado: R$ 61,53 bi; mediana geral: R$ 32.097,14. Por mês: 1.899 (agosto), 2.099 (setembro) e 2.074 (outubro).

- Dispensa e inexigibilidade, que não têm disputa aberta como regra, são 75,0% das contratações e 58,9% do valor.
- O valor é concentrado: 10 dos 224 órgãos somam 83,2% (Comando do Exército 24,4%, Senado Federal 21,0%) e o 1% de contratações de maior valor soma 50,1%.
- A média (R$ 10,1 mi) é muito maior que a mediana (R$ 32,1 mil), por isso os gráficos e a regra de atipicidade usam escala logarítmica.

**Notícias CGU**

| Métrica | Valor |
|---|---|
| Registros | 39 |
| Categorias distintas (processado) | 33 |
| Categoria mais frequente | INVESTIGAÇÃO (6 de 39 notícias) |
| Texto das notícias | 10.873 palavras no total; média de 278 palavras (1.854 caracteres) por notícia; mínimo de 1.083 e máximo de 3.202 caracteres |
| Palavras mais frequentes nos títulos (top 7, sem stopwords) | apuram (17), recursos (15), públicos (13), suspeitas (11), investigam (10), fraudes (10), desvio (10) |

A contagem de notícias por categoria está em `Data/processed/estatisticas_noticias.csv`.

## 5. Valores atípicos

Regra: z-score modificado do log10 do valor, por modalidade, acima de 3,5. Sinalizadas: 163 (2,68%), sendo 112 inexigibilidades e 51 dispensas; nenhum pregão ou concorrência. Com corte 3,0 seriam 3,77% e com 4,0, 1,99%. As sinalizadas somam 56,9% do valor total. São 94 objetos diferentes: boa parte são credenciamentos de serviços de saúde repetidos. Órgãos com mais sinalizações: Comando do Exército (49), Senado Federal (31) e Banco do Brasil (16).

## 6. Pipeline de dados

```
coleta_pncp.py             -> Data/raw/pncp/ (cache local)
preparar_contratacoes.py   -> Data/processed/contratacoes_pncp.csv
detectar_atipicos.py       -> Data/processed/contratacoes_atipicas.csv
explicar_atipicos.py       -> explicações no mesmo arquivo
scraping_noticias_cgu.py   -> Data/raw/noticias_cgu.csv e .txt
preparar_noticias.py       -> Data/processed/noticias_limpas.csv, estatisticas_noticias.csv, corpus_llm.jsonl

Data/processed/  ->  Code/API/main.py (FastAPI)  ->  app/ (Streamlit)
                            ^
                  POST /contratacoes (formulário e CSV do app)
```

Os scripts de coleta e preparação rodam fora do Streamlit. O app não lê os arquivos de dados: consulta e envia pela API.
