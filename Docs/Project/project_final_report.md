# Relatório final do projeto de bloco

**Radar da Transparência em Contratações Públicas**
**Autor:** Caio Henrique Almeida

## Problema e alinhamento

Os dados de compras públicas são abertos, mas são muitos registros com campos técnicos, e quem quer fiscalizar não consegue olhar tudo. O projeto reúne esses dados, destaca contratações com valor fora do padrão e explica cada uma em linguagem simples. O pilar ESG é **Governança**, alinhado ao **ODS 16** (e de forma secundária ao ODS 12). O público são cidadãos, jornalistas de dados, organizações de controle social e equipes de auditoria.

## Como a solução resolve o problema

| Dificuldade de quem fiscaliza | O que a solução faz |
|---|---|
| Milhares de registros com campos técnicos | Reúne as contratações em uma base única, com filtros por órgão, período, modalidade, UF e valor |
| Não saber por onde começar | Separa 163 de 6.072 (2,7%) com valor muito acima do padrão da modalidade |
| Objetos longos e difíceis de ler | Explica cada sinalizada em linguagem simples, com o link do PNCP para conferir |
| Falta de contexto | Mostra notícias da CGU sobre fiscalização, com resumo gerado localmente |

No pilar de Governança, o ganho é de transparência e controle social (ODS 16, metas 16.6 e 16.10) e de visão sobre o perfil das compras (ODS 12, meta 12.7). O impacto sobre a redução de irregularidades não foi medido.

## Achados nos dados

- Dispensa e inexigibilidade são 75,0% das contratações e 58,9% do valor estimado.
- 10 dos 224 órgãos somam 83,2% do valor; o 1% de maior valor soma 50,1%.
- A mediana (R$ 32,1 mil) é muito menor que a média (R$ 10,1 mi): poucas contratações dominam o total.
- As sinalizadas são todas dispensas e inexigibilidades, o que orienta onde começar a conferência.

## Ciclo de Ciência de Dados

| Etapa | O que implementei |
|---|---|
| Entendimento do negócio | Problema, público, objetivos, ODS, escopo e riscos no Project Charter |
| Aquisição | API do PNCP (6.439 registros do DF, 01/08 a 31/10/2026) e web scraping de 39 notícias da CGU |
| Preparação | Base com 6.072 contratações; limpeza e corpus das notícias |
| Modelagem | Valores atípicos por z-score modificado; explicação com Qwen3-0.6B; resumo com `ptt5-base-summ` |
| Avaliação | Taxa de sinalização, comparação de 3 prompts, conferência por código das explicações, ROUGE e testes automatizados |
| Disponibilização | API FastAPI e dashboard Streamlit com 6 páginas, publicado online |

## Resultados

- 163 contratações sinalizadas (2,68% da base): 112 inexigibilidades e 51 dispensas, somando 56,9% do valor estimado total de R$ 61,53 bi.
- 163 explicações geradas: 156 com frase do modelo e 7 com o começo do objeto.
- Resumo de notícias: ROUGE-1 0,228, ROUGE-2 0,076 e ROUGE-L 0,185 em 8 notícias, acima da linha de base.
- 35 testes automatizados passaram, incluindo o que usa o modelo de resumo real.

## Limites

- A sinalização compara objetos diferentes dentro da mesma modalidade e usa o valor estimado. Não indica irregularidade, e não há base rotulada para medir acertos.
- Muitas sinalizadas são credenciamentos de saúde repetidos.
- Só uma fonte de contratações, só o DF e três meses. A consulta não traz fornecedor, então não há análise de concentração por fornecedor.
- 94,3% dos registros baixados têm os campos-chave, abaixo da meta de 95%.
- As explicações podem copiar o objeto ou ter erros de escrita; os resumos podem omitir ou distorcer.

## Próximos passos

Comparar itens semelhantes (pelo catálogo do Compras.gov.br), ampliar período e UFs, incluir fornecedores pelos contratos do PNCP e testar um modelo maior para as explicações.

## Links

- Repositório: <https://github.com/caioalmeida-commits/caio_henrique_PB>
- Dashboard online: <https://caio-henrique-pb.streamlit.app>
- API do PNCP: <https://pncp.gov.br/api/consulta/v1/contratacoes/publicacao>
- Notícias da CGU: <https://www.gov.br/cgu/pt-br/assuntos/noticias/2026/defeso-eleitoral>

## Uso de IA

Claude Sonnet 5.5 (Anthropic), via Claude Code, para código, testes, execução e documentação; ChatGPT (OpenAI) na redação do relatório do TP5.
