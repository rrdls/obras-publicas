# Metodologia de catalogação de contratações e anexos do PNCP

## 1. Objetivo

Este procedimento constrói um catálogo de metadados de contratações públicas e dos documentos vinculados a elas no Portal Nacional de Contratações Públicas (PNCP). O objetivo desta etapa não é baixar nem analisar o conteúdo dos anexos, mas produzir uma base estruturada que permita selecionar posteriormente quais documentos merecem exame detalhado.

A unidade de observação da base resultante é o **anexo**. Assim, uma contratação com cinco documentos gera cinco linhas no CSV, repetindo-se em cada linha os metadados da contratação. Esse formato facilita filtros por órgão, localidade, modalidade, objeto, tipo de documento e nome do arquivo.

## 2. Fonte dos dados

Os dados são obtidos diretamente das APIs públicas do PNCP, sistema oficial instituído pela Lei nº 14.133/2021 para centralizar a divulgação de atos relacionados a licitações e contratos administrativos. O portal é administrado pelo Comitê Gestor da Rede Nacional de Contratações Públicas, enquanto o envio e a correção das informações são de responsabilidade dos órgãos e entidades contratantes.

O PNCP constitui, portanto, uma **fonte administrativa primária** para esta coleta. Isso não significa que cada registro tenha sido verificado de forma independente: a qualidade, a completude e a atualização dos dados dependem das informações transmitidas pelos entes públicos e pelas plataformas integradas ao portal.

As APIs de consulta são abertas e podem ser acessadas sem cadastro ou autenticação. A documentação técnica consultada foi:

- [Portal institucional do PNCP](https://www.gov.br/pncp/)
- [PNCP em Dados Abertos](https://www.gov.br/pncp/pt-br/acesso-a-informacao/dados-abertos)
- [Swagger da API de Consulta](https://pncp.gov.br/api/consulta/swagger-ui/index.html)
- [Swagger da API de Integração](https://pncp.gov.br/api/pncp/swagger-ui/index.html)
- [Manual de Integração do PNCP, versão 2.5](https://www.gov.br/pncp/pt-br/pncp/manuais/manual-de-integracao-pncp/%40%40display-file/file)
- [Lei nº 14.133/2021](https://planalto.gov.br/ccivil_03/_ato2019-2022/2021/lei/l14133.htm)

Referências e contratos de API verificados em **9 de julho de 2026**. Como o PNCP é atualizado continuamente, a data de acesso deve sempre ser informada em publicações que utilizem esses dados.

## 3. Recorte da coleta

### 3.1 Período

O período pode ser definido por um ano completo, por um intervalo de anos ou por datas inicial e final. Ao informar apenas o ano, a coleta considera o intervalo entre 1º de janeiro e 31 de dezembro daquele ano. Em um intervalo de anos, considera-se 1º de janeiro do ano inicial até 31 de dezembro do ano final. Em intervalos personalizados, as duas datas são obrigatórias e a data final é inclusiva.

No exemplo adotado neste projeto, o recorte corresponde às contratações publicadas no PNCP entre:

- data inicial: **1º de janeiro de 2025**;
- data final: **31 de dezembro de 2025**.

O período se refere à data de publicação no PNCP, e não necessariamente à data de abertura do processo, assinatura do contrato, início ou conclusão da obra.

### 3.2 Abrangência geográfica

A API permite restringir a consulta pela sigla da unidade federativa, por exemplo `AL` para Alagoas. Sem esse parâmetro, a consulta possui abrangência nacional.

O filtro `uf` corresponde à localização da **unidade administrativa contratante**, conforme os dados de `unidadeOrgao`. Ele não deve ser interpretado automaticamente como o local físico de execução da obra. Um órgão sediado em uma unidade federativa pode contratar uma intervenção executada em outra localidade. Quando a localização da obra for relevante, ela deverá ser confirmada pelo objeto, pelos documentos técnicos ou por outra fonte administrativa.

### 3.3 Modalidades consideradas

O endpoint de consulta exige uma modalidade por requisição. Para ampliar a sensibilidade da busca a obras, reformas, manutenção e serviços de engenharia, são consultadas separadamente as seguintes modalidades:

| Código PNCP | Modalidade |
|---:|---|
| 2 | Diálogo Competitivo |
| 4 | Concorrência - Eletrônica |
| 5 | Concorrência - Presencial |
| 6 | Pregão - Eletrônico |
| 7 | Pregão - Presencial |
| 8 | Dispensa |
| 9 | Inexigibilidade |

A concorrência é a modalidade mais diretamente associada à contratação de obras. As demais foram mantidas para não excluir, nesta fase exploratória, serviços comuns de engenharia, contratações diretas e objetos complexos potencialmente relacionados a intervenções físicas.

Esse conjunto de modalidades é uma estratégia de recuperação inicial, não uma classificação definitiva. A presença de uma contratação nessas modalidades não prova que seu objeto seja uma obra pública. Da mesma forma, filtrar apenas por modalidade pode produzir falsos positivos e falsos negativos. A classificação substantiva deve ocorrer em etapa posterior.

Os sete códigos acima constituem o conjunto padrão. Uma execução pode selecionar apenas um subconjunto, informando explicitamente os códigos desejados; nesse caso, a decisão deve ser registrada na descrição metodológica da coleta.

A tabela oficial de modalidades pode ser consultada em:

```text
GET https://pncp.gov.br/api/pncp/v1/modalidades?statusAtivo=true
```

Esse endpoint serve para conferir os códigos de domínio, mas não é necessário em cada execução quando o recorte de modalidades já foi fixado e documentado.

### 3.4 Limite de páginas

Na configuração atual, são processadas no máximo **10 páginas por modalidade**. Esse limite funciona como salvaguarda durante a fase piloto e significa que a coleta atual não deve ser descrita como um censo completo quando uma modalidade possuir mais de dez páginas.

Para uma coleta exaustiva, o limite deve ser removido ou ajustado para permitir o processamento de todas as páginas informadas pela API. O número efetivamente processado por modalidade deve ser registrado junto aos resultados.

## 4. Endpoints empregados

### 4.1 Consulta de contratações por data de publicação

```text
GET https://pncp.gov.br/api/consulta/v1/contratacoes/publicacao
```

Finalidade: recuperar contratações publicadas em determinado período, uma modalidade e uma página por requisição.

Parâmetros relevantes:

| Parâmetro | Obrigatório | Uso na coleta |
|---|:---:|---|
| `dataInicial` | Sim | Início do período, no formato `AAAAMMDD` |
| `dataFinal` | Sim | Fim do período, no formato `AAAAMMDD` |
| `codigoModalidadeContratacao` | Sim | Código da modalidade consultada |
| `pagina` | Sim | Página da resposta, iniciando em 1 |
| `uf` | Não | Sigla da UF da unidade contratante |
| `codigoMunicipioIbge` | Não | Alternativa para restrição municipal |
| `tamanhoPagina` | Não | Quantidade de registros por página; a API admite de 10 a 50 |

A resposta de sucesso contém a lista de contratações e os metadados de paginação. Uma resposta HTTP `204` indica ausência de conteúdo para a combinação de filtros consultada.

### 4.2 Consulta dos documentos de uma contratação

```text
GET https://pncp.gov.br/pncp-api/v1/orgaos/{cnpj}/compras/{ano}/{sequencial}/arquivos
```

Finalidade: recuperar a lista de documentos vinculados a uma contratação específica.

Os parâmetros de caminho são obtidos na resposta do endpoint anterior:

| Parâmetro | Significado |
|---|---|
| `{cnpj}` | CNPJ do órgão originário da contratação |
| `{ano}` | Ano da contratação no PNCP |
| `{sequencial}` | Número sequencial atribuído à contratação no PNCP |

Entre os metadados retornados para cada documento estão o número sequencial, o título, o tipo de documento, a data de publicação e a URL associada ao arquivo.

### 4.3 Endpoint de download, apenas catalogado

```text
GET https://pncp.gov.br/pncp-api/v1/orgaos/{cnpj}/compras/{ano}/{sequencial}/arquivos/{sequencialDocumento}
```

Esse serviço retorna o conteúdo de um documento específico. **Ele não é chamado nesta etapa.** A URL é registrada como metadado para possibilitar uma eventual coleta seletiva posterior.

Essa separação é metodologicamente importante: a construção do catálogo não implica download, armazenamento ou análise dos arquivos binários.

## 5. Fluxo de coleta

O procedimento segue a sequência abaixo:

1. Define-se o período de publicação, a UF opcional e o conjunto de modalidades.
2. Para cada modalidade, consulta-se a primeira página de contratações.
3. A paginação continua até o total informado pela API ou até o limite local configurado.
4. De cada contratação são extraídos os identificadores do órgão e da compra, além dos metadados descritivos.
5. O CNPJ, o ano e o sequencial da contratação são usados para consultar a lista de documentos vinculados.
6. Contratações sem documentos são descartadas do catálogo.
7. Para cada documento encontrado é criada uma linha no CSV, combinando os metadados da contratação e do anexo.
8. Nenhum arquivo é baixado e nenhum filtro textual é aplicado ao objeto, ao título ou ao tipo do documento.

Em termos relacionais, a consulta produz uma associação de **um para muitos**:

```text
contratação 1 ---- N documentos
```

Por isso, contagens de contratações não podem ser obtidas diretamente pelo número de linhas do CSV. Para contar contratações, deve-se deduplicar a base por `numero_controle_pncp` ou pela combinação de CNPJ, ano e sequencial da compra.

## 6. Critérios de inclusão e exclusão

### Inclusão

Uma contratação entra na base quando:

- pertence ao período, à modalidade e à UF definidos para a execução;
- possui CNPJ do órgão, ano e sequencial de compra utilizáveis;
- possui pelo menos um documento retornado pela API.

### Exclusão

Uma contratação não gera linhas quando:

- a API informa que não há documentos vinculados;
- faltam identificadores necessários para consultar os documentos;
- a consulta dos documentos não é concluída após as tentativas previstas naquela execução.

Falhas de comunicação devem ser registradas e a coleta deve ser repetida. Caso contrário, indisponibilidades temporárias do PNCP podem ser confundidas com ausência de anexos.

## 7. Estrutura da base resultante

| Campo | Descrição | Origem |
|---|---|---|
| `cnpj_orgao` | CNPJ do órgão ou entidade | Contratação: `orgaoEntidade` |
| `razao_social_orgao` | Razão social do órgão ou entidade | Contratação: `orgaoEntidade` |
| `uf_orgao` | Sigla da UF da unidade contratante | Contratação: `unidadeOrgao.ufSigla` |
| `municipio_orgao` | Município da unidade contratante | Contratação: `unidadeOrgao.municipioNome` |
| `codigo_municipio_ibge` | Código IBGE do município da unidade | Contratação: `unidadeOrgao.codigoIbge` |
| `ano_compra` | Ano da contratação no PNCP | Contratação |
| `sequencial_compra` | Sequencial da contratação no PNCP | Contratação |
| `modalidade` | Nome da modalidade de contratação | Contratação |
| `objeto` | Descrição do objeto da contratação | Contratação |
| `valor_estimado` | Valor total estimado informado | Contratação |
| `data_publicacao` | Data de publicação no PNCP | Contratação |
| `numero_controle_pncp` | Identificador de controle do PNCP | Contratação |
| `quantidade_anexos` | Número de documentos encontrados | Derivado da lista de documentos |
| `sequencial_arquivo` | Sequencial do documento no PNCP | Documento |
| `nome_arquivo` | Título ou nome descritivo do documento | Documento |
| `tipo_documento` | Tipo documental informado pelo PNCP | Documento |
| `url_lista_arquivos` | Endpoint da lista de documentos | Derivado dos identificadores |
| `url_download_arquivo` | Endpoint do documento específico | Derivado dos identificadores |
| `url_pagina_pncp` | Referência auxiliar à contratação no portal | Derivada do controle PNCP |

Os valores ausentes permanecem vazios. Não se realiza imputação, correção ortográfica ou normalização substantiva nessa etapa.

## 8. Tratamento de comunicação com a API

O PNCP pode apresentar elevada latência. Para reduzir perdas causadas por instabilidade temporária, a coleta utiliza:

- limite de 60 segundos por requisição;
- até cinco tentativas em caso de timeout, erro de conexão ou resposta HTTP transitória (`500`, `502`, `503` ou `504`);
- espera progressiva de 2, 4, 6 e 8 segundos entre as tentativas, salvo quando o servidor informa outro intervalo em `Retry-After`;
- interpretação de HTTP `204` como ausência de resultados, e não como erro.

Essas medidas melhoram a robustez operacional, mas não garantem completude. Uma execução científica deve preservar o log de falhas e informar quantas requisições não puderam ser concluídas.

## 9. Limitações metodológicas

1. **Localização administrativa:** UF e município identificam a unidade contratante, não necessariamente o local da obra.
2. **Modalidade como aproximação:** o conjunto de modalidades amplia a recuperação, mas não substitui a classificação do objeto.
3. **Dependência da fonte:** erros, omissões e atrasos de publicação dos órgãos de origem são refletidos no catálogo.
4. **Atualização contínua:** um mesmo período pode produzir resultados diferentes quando consultado em datas distintas, devido a retificações e inclusões posteriores.
5. **Apenas contratações com anexos:** registros sem documentos vinculados não aparecem na base final.
6. **Ausência de análise documental:** a existência de uma URL não confirma o conteúdo, a legibilidade ou a pertinência do arquivo.
7. **Uma linha por anexo:** estatísticas no nível da contratação exigem deduplicação.
8. **Limite de páginas:** o máximo atual de dez páginas por modalidade pode truncar resultados.
9. **Duplicação entre execuções:** a base é incremental e não elimina automaticamente linhas já existentes. Cada coleta reproduzível deve usar um arquivo novo ou deduplicar por `numero_controle_pncp` e `sequencial_arquivo`.
10. **Instabilidade do serviço:** timeouts podem introduzir perdas se as falhas não forem auditadas e reprocessadas.

## 10. Informações que devem acompanhar uma publicação

Para permitir reprodução e auditoria, recomenda-se registrar:

- data e horário de início e término da coleta;
- período de publicação consultado;
- UF ou ausência de filtro geográfico;
- códigos e nomes das modalidades;
- limite de páginas e número efetivamente processado por modalidade;
- versão ou identificador do código utilizado;
- versão do Manual de Integração consultada;
- número de respostas bem-sucedidas, vazias e com falha;
- quantidade de contratações recuperadas;
- quantidade de contratações com ao menos um anexo;
- quantidade final de linhas e de anexos únicos;
- procedimento de deduplicação, quando aplicado;
- hash criptográfico do CSV final, por exemplo SHA-256.

Também é recomendável preservar uma cópia imutável do CSV utilizado na análise, pois consultas futuras ao PNCP podem refletir retificações posteriores.

Os arquivos gerados identificam período, abrangência geográfica e modalidades no nome. Uma coleta anual de Alagoas com as modalidades 4 e 5, por exemplo, produz `catalogo_pncp_2025_AL_mod-4-5.csv`; um intervalo entre 2023 e 2025 produz o componente `2023_2025`. Sem filtro de UF, utiliza-se o sufixo `BR`. Intervalos menores registram as datas inicial e final no nome.

## 11. Formulação resumida para a seção de métodos

> Foram consultados dados administrativos públicos do Portal Nacional de Contratações Públicas (PNCP) por meio de suas APIs oficiais. A busca recuperou contratações por data de publicação, modalidade e unidade federativa da unidade contratante. Para cada contratação, uma segunda consulta recuperou apenas os metadados dos documentos vinculados. Foram mantidas contratações com pelo menos um documento, e a base foi estruturada com uma linha por anexo. Nenhum arquivo foi baixado nesta etapa e não foram aplicados filtros textuais ao objeto ou ao nome dos documentos. A data da coleta, os parâmetros utilizados, os limites de paginação e as falhas de comunicação foram considerados elementos necessários à avaliação da completude e da reprodutibilidade.

O texto acima deve ser complementado no artigo com os valores efetivamente usados na execução analisada, especialmente UF, período, total de páginas, data da coleta e contagens finais.
