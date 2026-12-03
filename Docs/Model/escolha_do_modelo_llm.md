# Escolha do modelo de linguagem local e integração à API

**Autor:** Caio
**Etapa:** TP4
**Data:** novembro/2026

**Modelo escolhido:** [`recogna-nlp/ptt5-base-summ`](https://huggingface.co/recogna-nlp/ptt5-base-summ) (T5 em português ajustado para resumo, licença MIT, 223 milhões de parâmetros, 891,6 MB de pesos).

## 1. Tarefa

O projeto coleta notícias da CGU em português (39 textos em `Data/raw/noticias_cgu.csv`, preparados para LLM no TP3). A tarefa escolhida para o modelo local é o **resumo de texto**: cada notícia tem em média 292 palavras (na amostra de avaliação) e o resumo curto ajuda a ler as operações e os achados sem abrir a notícia inteira. A rota `POST /processar_texto` recebe um texto e devolve o resumo.

## 2. Critérios

| Critério | O que foi observado |
|----------|---------------------|
| **Desempenho** (tarefa, precisão, resposta) | Modelo feito para resumo abstrativo em português; qualidade medida com ROUGE em notícias da CGU; fidelidade ao texto (números e termos que não aparecem na notícia); tempo de resposta por notícia |
| **Custo computacional local** | Memória RAM adicional depois de gerar, tamanho dos pesos, tempo de carga e tempo de geração, em CPU (a máquina não tem GPU) |
| **Acessibilidade local** | Carregável com `transformers` sem serviço externo, com licença que permita o uso |

## 3. Candidatos

| Modelo | Tipo | Licença | Pesos | Por que entrou |
|--------|------|---------|-------|----------------|
| `recogna-nlp/ptt5-base-summ` | Seq2seq (T5) | MIT | 891,6 MB | Ajustado para resumo em português com o RecognaSumm (135.272 notícias de agências e portais, com categorias como política, com 29.909, e Brasil, com 14.131) |
| `recogna-nlp/ptt5-base-summ-xlsum` | Seq2seq (T5) | CC BY-NC-SA 4.0 | 891,6 MB | Mesma base T5, ajustada no XL-Sum (notícias da BBC); mostra o efeito dos dados de ajuste |
| `Qwen/Qwen3-0.6B` | Decodificador (LLM geral) | Apache 2.0 | 1.503,3 MB | Modelo de linguagem de uso geral pequeno que cabe na máquina, guiado por instrução (prompt), sem ajuste para resumo |

As informações de licença, tamanho e dados de ajuste vêm dos cartões dos modelos e do conjunto de dados no Hugging Face (acesso em 05/11/2026).

## 4. Como a comparação foi feita

Script: [`Code/Modeling/avaliar_modelos.py`](../../Code/Modeling/avaliar_modelos.py). Resultados em [`avaliacao_modelos.json`](avaliacao_modelos.json), [`avaliacao_modelos_amostras.md`](avaliacao_modelos_amostras.md) e [`saida_avaliacao_modelos.txt`](saida_avaliacao_modelos.txt).

- **Dados:** 8 notícias das 39, espaçadas de forma uniforme (ids 1, 6, 11, 17, 22, 28, 33 e 39), com 292 palavras em média.
- **Referência:** o resumo publicado pela própria CGU em cada notícia (17 palavras em média).
- **ROUGE-1, ROUGE-2 e ROUGE-L:** implementação própria (F1 de unigramas, de bigramas e da maior subsequência comum), sobre palavras em minúsculas, em média nas 8 notícias.
- **Linha de base:** as primeiras 45 palavras de cada notícia.
- **Fidelidade:** quantidade de números e de termos capitalizados do resumo que não aparecem no texto da notícia.
- **Tempo e memória:** média de 8 gerações depois de uma de aquecimento; RAM adicional do processo depois de gerar (os pesos só entram na memória quando o modelo é usado, por isso a medida é feita depois da geração).
- **Geração:** T5 com busca em feixe (5 feixes, `no_repeat_ngram_size=3`, resumo de 32 a 256 tokens); Qwen3-0.6B com prompt em português pedindo até 3 frases, sem “thinking”, geração determinística de até 160 tokens.
- **Máquina:** CPU com 16 núcleos lógicos (PyTorch com 8 threads), 6,3 GB de RAM, sem GPU, Windows 11, Python 3.12.10, torch 2.15.0, transformers 4.57.6.

## 5. Resultados

| Modelo | ROUGE-1 | ROUGE-2 | ROUGE-L | Palavras do resumo (média) | Latência média (máx.) | RAM adicional | Números / termos sem apoio |
|--------|---------|---------|---------|-----------------------------|------------------------|---------------|-----------------------------|
| Linha de base (45 primeiras palavras) | 0,169 | 0,044 | 0,142 | 45 | — | — | — |
| **`ptt5-base-summ`** | **0,228** | **0,076** | **0,185** | 39 | 14,4 s (18,2 s) | 811 MB | 0 / 0 |
| `ptt5-base-summ-xlsum` | 0,204 | 0,053 | 0,173 | 26 | 10,1 s (12,7 s) | 734 MB | 1 / 4 |
| `Qwen3-0.6B` | 0,222 | 0,060 | 0,174 | 46 | 39,2 s (56,0 s) | 2.213 MB | 0 / 0 |

Tempo de carga medido: 2,8 s para o `ptt5-base-summ` (já no cache); 63,4 s e 113,4 s para os outros dois, que incluem o download feito nessa execução, então esses valores não são comparáveis.

## 6. Decisão

O **`recogna-nlp/ptt5-base-summ`** foi escolhido porque:

- **Desempenho:** teve a melhor pontuação nas três métricas (ROUGE-1 0,228, ROUGE-2 0,076, ROUGE-L 0,185) e superou a linha de base nas três. A vantagem sobre o Qwen no ROUGE-1 é pequena (0,228 contra 0,222), mas no ROUGE-2 e no ROUGE-L é maior. Os resumos não trouxeram número nem termo capitalizado ausente do texto.
- **Custo local:** gera um resumo em cerca de 14 s e usa cerca de 0,8 GB de RAM adicional, cabendo folgado nos 6,3 GB da máquina sem GPU. O Qwen3-0.6B levou 2,7 vezes mais tempo (39 s, até 56 s) e usou 2,2 GB.
- **Acessibilidade:** carrega com `T5Tokenizer` e `AutoModelForSeq2SeqLM` (precisa de `sentencepiece`), roda totalmente local depois do download e tem licença MIT, sem restrição de uso comercial.

Por que os outros não:

- **`ptt5-base-summ-xlsum`:** é mais rápido (10,1 s), mas teve a pior pontuação, produziu mais conteúdo sem apoio no texto (1 número e 4 termos) e tem licença CC BY-NC-SA 4.0, que não permite uso comercial. Nas amostras, atribuiu a operação de CGU e PF ao “Ministério Público Federal” (Amostra 1 de [`avaliacao_modelos_amostras.md`](avaliacao_modelos_amostras.md)).
- **`Qwen3-0.6B`:** o modelo de uso geral ficou perto no ROUGE-1, mas é o mais lento e o mais pesado, e as amostras mostram frases sem sentido (“acordo com uma organização social para a regra de bens públicos, incluindo fundações, hospitais e comunidades”, Amostra 1). Esse tipo de falha não aparece na métrica de fidelidade, que só olha números e termos capitalizados.

## 7. Limitações da avaliação

- Foram só 8 notícias e uma referência por notícia (o resumo do site, bem mais curto que os resumos gerados), então o ROUGE é indicativo: as diferenças entre os modelos são pequenas e não foram testadas estatisticamente.
- O ROUGE mede coincidência de palavras, não se o resumo está correto; a fidelidade foi medida por um critério simples e a leitura das amostras foi feita por mim.
- Tempo e memória valem para esta máquina (CPU, 8 threads); em outra configuração os valores absolutos mudam.
- O T5 lê no máximo 512 tokens. Notícias maiores são truncadas e a API avisa no campo `aviso`. Nos testes, uma notícia de 465 palavras foi truncada e uma de 295 palavras, não.
- O resumo gerado não é revisado: pode omitir informações ou trazer frases mal formadas e deve ser conferido antes de uso oficial.
- No Windows, `sentencepiece` precisa ser importado antes de `pyarrow` (que o `pandas` e o Streamlit carregam); em ordem inversa o Python fecha com violação de acesso. O código já faz isso em `Code/API/main.py`, nos testes e no script de avaliação.

## 8. Integração local

Arquitetura e comportamento, em [`Code/API/`](../../Code/API/):

| Arquivo | Função |
|---------|--------|
| `llm.py` | Classe `Sumarizador`: carrega o modelo uma vez, gera o resumo com tempo limite e levanta `ModeloIndisponivelError`, `TempoEsgotadoError` e `FalhaProcessamentoError` |
| `modelos_llm.py` | Modelos Pydantic: `ProcessarTextoRequest` (validação da entrada), `ProcessarTextoResponse` (resposta estruturada), `ErroResposta` e `Saude` |
| `erros.py` | Tratadores que convertem as exceções em respostas HTTP padronizadas |
| `main.py` | Carga do modelo na partida (`lifespan`), rotas `POST /processar_texto` e `GET /health` |

Fluxo de `POST /processar_texto`:

1. A API valida o corpo: `texto` de 50 a 10.000 caracteres, `tipo_analise` (somente `resumo`) e `max_tokens_resumo` de 32 a 256. Dados inválidos geram `422`.
2. Se o modelo não estiver carregado, responde `503`.
3. A geração roda em outra thread, com `asyncio.wait_for` e `max_time` do `generate`; passando de `TEMPO_LIMITE_S` (60 s por padrão) responde `504`. Uma geração por vez (trava no modelo).
4. Falha do modelo gera `500` (`falha_no_processamento`) e qualquer erro inesperado gera `500` (`erro_interno`) no mesmo formato.
5. Sucesso gera `200` com `tipo_analise`, `modelo`, `texto_original`, `resultado`, `estatisticas`, `aviso` e `tempo_ms`.

Respostas de erro: `{"codigo": "...", "mensagem": "...", "detalhes": ["..."]}`.

Exemplo de resposta de sucesso (notícia 6 da CGU, executada na API local):

```json
{
  "tipo_analise": "resumo",
  "modelo": "recogna-nlp/ptt5-base-summ",
  "texto_original": "...",
  "resultado": "CGU realiza III Seminário QualiREG de Boas Práticas Regulatórias em Brasília. O evento será realizado no auditório da sede da Controladoria-Geral da União e reunirá representantes do governo federal, agências reguladoras, organismos internacionais e instituições parceiras para compartilhar experiências e discutir avanços na agenda de qualidade regulatória no Brasil.",
  "estatisticas": {
    "palavras_texto": 465,
    "palavras_resultado": 49,
    "tokens_entrada": 512,
    "tokens_saida": 72,
    "entrada_truncada": true,
    "taxa_compressao": 0.105
  },
  "aviso": "O texto passou de 512 tokens e foi truncado antes do resumo.",
  "tempo_ms": 19098.9
}
```

(`texto_original` omitido aqui por ser longo.)

## 9. Testes e verificação

- Na etapa de integração do modelo, `pytest` tinha 30 testes: com `RODAR_MODELO_REAL=1` os 30 passavam, incluindo a rota com o modelo carregado.
- Os testes da rota usam um sumarizador de mentira e cobrem: resposta estruturada, truncamento com aviso, remoção de espaços, 7 entradas inválidas (422), JSON malformado, `503` (modelo não carregado, falha de carga e ausência de sumarizador), `504` (na API e no modelo), `500` (falha e erro inesperado), formato único para o `404`, `/health` e falha real de carga de um modelo inexistente.
- Teste manual com a API no ar (uvicorn) e o modelo real: resumo de uma notícia (`200`, 19,1 s na primeira chamada), texto longo com aviso de truncamento (`200`, 12,9 s), e os erros `422` (texto curto, corpo vazio, tipo inválido, tamanho fora do limite, JSON malformado) e `404`.
- Falhas reproduzidas com a API de verdade: `MODELO_RESUMO` apontando para um modelo inexistente deixou a API no ar com `/health` em `degradado` e a rota respondendo `503`; `TEMPO_LIMITE_S=1` fez a rota responder `504`.
- Página "Resumo de Notícias com IA" do Streamlit verificada no navegador: resumo gerado com o modelo local e erro `422` exibido de forma legível.

## 10. Explicação das contratações atípicas (entrega final)

Para as 163 sinalizadas usei o `Qwen/Qwen3-0.6B` (Apache 2.0), gerado em lote no computador local. Os números da explicação são escritos pelo código; o modelo só descreve o objeto em uma frase.

Depois de gerar as explicações, comparei esse prompt (B) com um pedido direto (A) e com o B acrescido de um exemplo (C), em 12 objetos diferentes ([`comparacao_prompts.md`](comparacao_prompts.md)):

| Prompt | Aprovadas | Palavras (média) | Observação na leitura das saídas |
|---|---|---|---|
| A. Pedido direto | 11/12 | 30 | Mais longo; no objeto 6 escreveu “com valor de 4 edições”, que não faz sentido |
| B. Usado no app | 10/12 | 23 | Mais curto; às vezes genérico demais (objeto 11); uma saída com caracteres chineses (objeto 1) |
| C. Com um exemplo | 11/12 | 26 | Copia a abertura do exemplo; no objeto 6 inverteu quem contrata, e a conferência aprovou |

Com diferença de uma aprovação em 12, nenhum prompt se mostrou claramente melhor. Mantive o B, que produz frases mais curtas; a comparação também mostra que a conferência por código não detecta erro de sentido.

Prompt de sistema:

> Você explica compras públicas para cidadãos. Leia o objeto da contratação e responda com uma única frase curta, em português simples, dizendo o que está sendo contratado. Use somente o texto recebido. Não cite valores, não dê opinião e não fale em irregularidade.

A frase é descartada se tiver menos de 5 ou mais de 45 palavras, caracteres de outro alfabeto, final cortado, número que não está no objeto, termo de julgamento ou menos da metade das palavras longas presentes no objeto. Resultado: 156 aceitas e 7 substituídas pelo começo do objeto (3 por tamanho, 2 por assunto diferente, 1 por outro alfabeto e 1 por número).

Limitações: 10 das aceitas são cópia literal de um trecho do objeto; a conferência não pega erro de escrita nem de sentido (há frases como “programa de avaliação seriana triennal” e “conforme displicida”). A explicação ajuda a ler, mas precisa ser conferida no PNCP.

