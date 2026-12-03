# Comparação de prompts para as explicações

Modelo `Qwen/Qwen3-0.6B`, geração determinística, 12 objetos diferentes das contratações sinalizadas. Script: [`Code/Modeling/comparar_prompts.py`](../../Code/Modeling/comparar_prompts.py).

| Prompt | Aprovadas na conferência | Cópias literais entre as aprovadas | Palavras (média) | Tempo médio | Motivos de reprovação |
|---|---|---|---|---|---|
| A. Pedido direto | 11/12 | 0 | 30 | 30.6 s | tamanho (1) |
| B. Com papel e restrições (usado no app) | 10/12 | 0 | 23 | 15.1 s | caracteres de outro alfabeto (1), tamanho (1) |
| C. Restrições e um exemplo | 11/12 | 0 | 26 | 16.4 s | tamanho (1) |

## Textos dos prompts

**A. Pedido direto**

> Resuma o objeto da contratação em uma frase.

**B. Com papel e restrições (usado no app)**

> Você explica compras públicas para cidadãos. Leia o objeto da contratação e responda com uma única frase curta, em português simples, dizendo o que está sendo contratado. Use somente o texto recebido. Não cite valores, não dê opinião e não fale em irregularidade.

**C. Restrições e um exemplo**

> Você explica compras públicas para cidadãos. Leia o objeto da contratação e responda com uma única frase curta, em português simples, dizendo o que está sendo contratado. Use somente o texto recebido. Não cite valores, não dê opinião e não fale em irregularidade.

Exemplo enviado antes do objeto: "Objeto: Contratação de empresa especializada para prestação de serviços de limpeza e conservação das unidades do órgão, conforme termo de referência." Resposta: "O órgão está contratando uma empresa para fazer a limpeza e a conservação das suas unidades."

## Saídas

### Objeto 1

Contratação emergencial de empresa(s) especializada(s) para os seguintes serviços: coleta e transporte de resíduos sólidos urbanos, inclusive em áreas de difícil acesso; coleta seletiva; coleta manual de entulhos; coleta mecanizada de entulhos; varrição manual de vias e logradouros públicos; varrição mecanizada de vias e logradouros públicos; operação das unidades de transbordo e serviços compleme

- **A** (aprovada): Objetivo: Contratação de empresas especializadas para realizar serviços de coleta e transporte de resíduos urbanos, coleta seletiva, manual e mecânica de entulhos, varrição de vias públicas, e outras atividades conforme o Termo de Referência.
- **B** (caracteres de outro alfabeto): Contratação emergencial de empresas especializadas para realizar serviços de coleta e transporte de resíduos urbanos, coleta seletiva, coleta manual, coleta mecanizada, varrição de vias públicas, etc., conforme规定.
- **C** (aprovada): O órgão está contratando empresas para coleta e transporte de resíduos urbanos, coleta seletiva, manual e mecânica de entulhos, varrição de vias públicas, etc., conforme o Termo de Referência.

### Objeto 2

Contratação do BANCO DO BRASIL S.A, para a prestação de serviços bancários de processamento e pagamento das folhas de salários, subsídios, proventos ou pensões, por morte e alimentícia, abrangendo os membros e servidores, ativos ou inativos, aposentados e pensionistas, estagiários, residentes e demais pessoas físicas, doravante denominados CREDITADOS, que mantenham vínculo de remuneração com o MIN

- **A** (aprovada): A contratação é de um banco brasileiro para prestação de serviços bancários de processamento e pagamentos de folhas de salários, subsídios, proventos ou pensões, aos CREDITADOS (membros, servidores, etc.) mantendo vínculo de remuneração com o Mínistro Federal.
- **B** (aprovada): Contratação do Banco do Brasil S.A., para prestação de serviços bancários de processamento e pagamento de benefícios aos CREDITADOS.
- **C** (aprovada): O órgão está contratando o Banco do Brasil S.A. para prestação de serviços bancários de processamento e pagamentos de folhas de salários, subsídios, proventos ou pensões, aos CREDITADOS.

### Objeto 3

"(...) credenciamento de pessoas jurídicas prestadoras de serviços de saúde para: I - a prestação de serviços de assistência à saúde no Distrito Federal, no âmbito das especializações da CONTRATADA, como discriminado na proposta apresentada pela CONTRATADA, aos beneficiários inscritos no Sistema Integrado de Saúde do Senado (...)

- **A** (aprovada): O objeto da contratação é o credenciamento de pessoas jurídicas prestadoras de serviços de saúde para o Distrito Federal, com base na proposta apresentada pela CONTRATADA.
- **B** (aprovada): O objeto da contratação é o credenciamento de pessoas jurídicas prestadoras de serviços de saúde no Distrito Federal.
- **C** (aprovada): O órgão está contratando as pessoas jurídicas prestadoras de serviços de saúde no Distrito Federal, conforme o sistema integrado de saúde do Senado.

### Objeto 4

Credenciamento de prestadores de serviços de assistência à saúde, na Região Integrada de Desenvolvimento do Distrito Federal e Entorno, para atendimento, em caráter complementar, aos beneficiários e dependentes do Sistema de Saúde do Exército (SSEx), conforme condições e exigências estabelecidas neste Edital e seus anexos.

- **A** (aprovada): O objeto da contratação é credenciamento de prestadores de serviços de assistência à saúde no Distrito Federal e Entorno, com atendimento ao SSEx, em caráter complementar.
- **B** (aprovada): O objeto da contratação é o credenciamento de prestadores de serviços de assistência à saúde no Distrito Federal e Entorno, em caráter complementar, aos beneficiários e dependentes do SSEx.
- **C** (aprovada): O órgão está credenciando prestadores de serviços de assistência à saúde na região para atender os beneficiários e dependentes do SSEx.

### Objeto 5

Contratação de serviços de manutenção até 3º nível e revisão geral em componentes de aeronaves da fabricante AIRBUS HELICOPTERS e nas ferramentas e equipamentos especiais utilizados nas anv da AvEx.

- **A** (aprovada): A contratação envolve serviços de manutenção e revisão geral para a fabricante AIRBUS HELICOPTERS e as ferramentas e equipamentos especializados na AvEx.
- **B** (aprovada): Contratação de serviços de manutenção e revisão geral em componentes e ferramentas do Airbus Helicopters e das AvEx.
- **C** (aprovada): O órgão está contratando serviços de manutenção e revisão geral em componentes e equipamentos da fabricante AIRBUS HELICOPTERS e da AvEx.

### Objeto 6

Contratação da empresa Fundação Getúlio Vargas – FGV, valendo-se de dispensa de licitação, nos termos do artigo 75, inciso XV, da Lei nº 14.133, de 2021, para a prestação de serviços técnicos especializados destinados ao planejamento, organização e execução de 4 (quatro) edições do Exame de Suficiência do Conselho Federal de Contabilidade (CFC).

- **A** (aprovada): A contratação é da empresa Fundação Getúlio Vargas – FGV, com valor de 4 edições do Exame de Suficiência do Conselho Federal de Contabilidade (CFC), conforme artigo 75, inciso XV, da Lei nº 14.133, de 2021.
- **B** (aprovada): Contratação da empresa Fundação Getúlio Vargas – FGV, para a prestação de serviços técnicos especializados no planejamento, organização e execução de 4 edições do Exame de Suficiência do Conselho Federal de Contabilidade.
- **C** (aprovada): A Fundação Getúlio Vargas – FGV está contratando uma empresa para realizar os 4 edições do Exame de Suficiência do Conselho Federal de Contabilidade (CFC).

### Objeto 7

O objeto da presente contratação é a prestação, pela CAIXA ECONÔMICA FEDERAL, de serviços bancários de processamento e pagamento das folhas de salários, subsídios, proventos ou pensões, por morte e alimentícia, abrangendo os membros e servidores, ativos ou inativos, aposentados e pensionistas, estagiários, residentes e demais pessoas físicas, doravante denominados CREDITADOS, que mantenham vínculo

- **A** (aprovada): O objeto da contratação é a prestação de serviços bancários para CREDITADOS, incluindo membros e servidores, residentes e demais pessoas físas, sob a direção da CAIXA ECONÔMICA FEDERAL.
- **B** (aprovada): O objeto da presente contratação é a prestação de serviços bancários de processamento e pagamento das folhas de salários, subsídios, proventos ou pensões, pelos CREDITADOS.
- **C** (aprovada): O objeto da presente contratação é a prestação de serviços bancários de processamento e pagamento dos CREDITADOS.

### Objeto 8

Locação de imóvel destinado à instalação de unidades administrativas e estruturas de apoio do Conselho Nacional de Justiça (CNJ)

- **A** (aprovada): A contratação é para locação de um imóvel destinado às unidades administrativas e estruturas do CNJ.
- **B** (aprovada): Locação de imóvel destinada às unidades administrativas e estruturas do CNJ.
- **C** (aprovada): O órgão está locando um imóvel para instalar unidades administrativas e estruturas do CNJ.

### Objeto 9

Contratação emergencial de empresa para prestação de serviços técnicos especializados de atendimento multicanal aos usuários internos e externos do Banco Central do Brasil, na Sede, em Brasília – DF, e nas suas Representações Regionais, com foco em suporte técnico de Níveis 1, 2 e 3, assegurando o atendimento às demandas internas e externas da Autarquia, de forma segura, eficiente e transparente.

- **A** (aprovada): Objeto: Contratação emergencial de empresa para prestação de serviços técnicos especializados de atendimento multicanal ao Banco Central do Brasil.
- **B** (aprovada): Contratação emergencial de empresa para prestação de serviços técnicos especializados de atendimento multicanal ao Banco Central do Brasil.
- **C** (aprovada): O Banco Central está contratando uma empresa técnica para atender os usuários internos e externos no seu local de operação e representações regionais, com foco em suporte técnico de nível 1, 2 e 3.

### Objeto 10

Contratação de serviços contínuos de apoio administrativo, a serem executados com regime de dedicação exclusiva de mão de obra, contemplando os cargos de Recepcionista, Apoio Administrativo Nível I, Almoxarife, Carregador e Encarregado, por meio de dispensa eletrônica com disputa, nos termos do art. 4º, inciso III, da IN SEGES/ME nº 67, de 8 de julho de 2021, e com fundamento no art. 75, inciso VI

- **A** (aprovada): O objeto da contratação é a execução de serviços contínuos de apoio administrativo, com regime de dedicação exclusiva de mão de obra, sob as cargas mencionadas, mediante dispensa eletrônica com disputa, conforme os artigos citados.
- **B** (aprovada): Contratação de serviços contínuos de apoio administrativo, conforme estabelecido na legislação mencionada.
- **C** (aprovada): O órgão está contratando um serviço contínuo com regime de dedicação exclusiva de mão de obra, conforme os cargos mencionados.

### Objeto 11

Prestação de serviços técnicos especializados, na forma de assinaturas para acesso a bases de conhecimentos, interações e consultas a analistas e suporte executivo aos gestores designados pelo Banco do Brasil, contendo pesquisas primárias, prognósticos e aconselhamentos operacionais, táticos e estratégicos sobre negócios e tecnologias, e serviços especializados.

- **A** (aprovada): O objeto da contratação é a prestação de serviços técnicos especializados, com assinaturas para acesso a bases de conhecimento, interações e consultas a analistas e suporte executivo dos gestores do Banco do Brasil.
- **B** (aprovada): O objeto da contratação é a prestação de serviços técnicos especializados.
- **C** (aprovada): O órgão está contratando uma empresa para realizar pesquisas primárias, prognósticos e aconselhamentos operacionais, táticos e estratégicos sobre negócios e tecnologias, além de serviços especializados.

### Objeto 12

PRESTAÇÃO DE SERVIÇOS DE CONSULTORIA EM TRANSAÇÕES PARA A ESTRUTURAÇÃO DE ATÉ 6 (SEIS) PROJETOS DE CONCESSÃO DOS SERVIÇOS PÚBLICOS DE MANEJO DE RESÍDUOS SÓLIDOS URBANOS NOS 200 MUNICÍPIOS DA PORÇÃO MINEIRA DA BACIA HIDROGRÁFICA DO RIO DOCE, COM RECURSOS DO ACORDO JUDICIAL PARA REPARAÇÃO INTEGRAL E DEFINITIVA RELATIVA AO ROMPIMENTO DA BARRAGEM DE FUNDÃO EM MARIANA/MG.

- **A** (tamanho): Objetivo: Prestar serviços de consultoria em transações para a estruturação de até 6 projetos de concessão dos serviços públicos de managemento de resíduos sólidos urbanos nos 200 municípios da porção mineira da bacia hidrárgica do rio Dorce, com recursos do acordo judicial para reparação integral e definitiva relativa ao rompimento da barr
- **B** (tamanho): Objeto: Contratação de prestação de serviços de consultoria em transações para a estruturação de até 6 projetos de concessão dos serviços de manutenção de resíduos sólidos urbanos nos 200 municípios da porção mineira da bacia hidrárgica do rio Dorce, com recursos do acordo judicial para reparação integral e definitiva relativa ao rompimento
- **C** (tamanho): O órgão está contratando uma empresa para prestação de serviços de consultoria em transações relacionadas à estruturação de até seis projetos de concessão dos serviços de manutenção de resíduos sólidos urbanos nos 200 municípios da porção mineira da bacia hidrárgica do rio Dorce, com recursos do acordo judicial para reparação integral e definitiva relativa ao rom
