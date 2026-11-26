# Resposta aos pontos levantados — PGMS

Prezados, bom dia.

Seguem os retornos ponto a ponto. Onde houve correção, ela já está aplicada e testada.
Há **dois pontos que dependem de definição de vocês** — estão marcados como tal e são os
únicos que seguram o fechamento do escopo.

---

## Resumo

| # | Ponto | Situação |
| - | ----- | -------- |
| 1 | Informações da planilha dentro do JSON do Agente 1 | Já contemplado — o download é que estava quebrado, e foi corrigido |
| 2 | Finalidade do Agente 2 | Explicado abaixo |
| 3 | Pacote Docker e implantação na PGMS | **Entregue** — enviado pelo WhatsApp |
| 4 | APTO / NÃO APTO | Removido do processamento |
| 5 | Informações em espanhol | Corrigido |
| 6 | Última movimentação | Podemos retirar — **precisamos de uma definição de vocês** |
| 7 | Processamento em lotes pequenos / 1 processo, acionado pelo SIAP | Já suportado hoje; podemos criar o envio unitário com resposta imediata |

---

## 1. Incluir no JSON do Agente 1 as informações da planilha

**O JSON já traz exatamente os mesmos campos da planilha** — os dois artefatos saem da
mesma passagem pelo PDF, campo a campo. O problema era outro, e mais grave: **o download
do JSON estava falhando**, por um erro no nome do arquivo procurado. Na prática, esse
JSON nunca chegou às mãos de vocês — daí a impressão de que ele era mais pobre que a
planilha.

Corrigido. O arquivo é obtido em:

```http
GET /api/v1/lotes/{lote_id}/arquivos/agente1_json
```

E `GET /api/v1/lotes/{lote_id}/arquivos` lista tudo que o lote deixou disponível, com
tamanho e link de cada item.

O JSON traz, por processo: número do processo, se é execução fiscal (com o grau de
confiança e a classe/assunto do PJe), status e datas de citação (ordem, tentativa e
citação efetiva), resultado da penhora, sinais de extinção / parcelamento / suspensão
pelo art. 40 da LEF, CPF/CNPJ, nome do executado e do exequente, tipo de tributo,
exercício, número da CDA, data de inscrição em dívida ativa, valor original, valor
atualizado, vara, além dos metadados de OCR (quais páginas precisaram de OCR e a
confiança média) e do indicador de sucesso da extração.

Campos não encontrados vêm como `null` — nunca omitidos —, de forma que o consumidor do
JSON pode contar com a estrutura sempre igual.

## 2. Qual é o papel do Agente 2 no fluxo

Em uma frase: **o Agente 2 organiza a fila de trabalho do procurador.**

Ele não lê PDF e **não usa inteligência artificial**. Trabalha sobre o que o Agente 1
extraiu e aplica regras determinísticas — o mesmo processo produz sempre o mesmo
resultado, e cada resultado é auditável. Para cada processo, entrega:

- **prioridade** — ALTA, MEDIA ou BAIXA;
- **ação recomendada** (ex.: "nova tentativa de citação", "penhora online via
  SISBAJUD/RENAJUD", "suspenso pelo art. 40 da LEF — controlar prescrição intercorrente");
- **justificativa** da prioridade atribuída;
- **alerta de prescrição**, com base no art. 174 do CTN;
- **observações** (ex.: CPF/CNPJ não identificado, CDA não extraída).

A prioridade é atribuída assim:

| Prioridade | Critério |
| ---------- | -------- |
| **ALTA** | dívida ≥ R$ 5.000, **ou** risco de prescrição, **ou** 5 anos ou mais sem movimentação |
| **MEDIA** | dívida entre R$ 1.000 e R$ 5.000 |
| **BAIXA** | dívida abaixo de R$ 1.000 |

A prioridade é **operacional** — define a ordem de análise, não critério de ajuizamento.
BAIXA nunca significa "não cobrar".

> **Ponto que depende de vocês:** os valores R$ 5.000 e R$ 1.000 são uma definição
> provisória nossa, feita apenas para ordenar o trabalho. **Não vêm de norma e não são
> critério de ajuizamento.** Assim que a PGMS informar os valores a usar, a troca é de
> configuração — não exige alteração de código nem nova versão do sistema.

O resultado sai em JSON por lote e num Excel acumulado, já ordenado por prioridade e por
valor da dívida: o procurador abre e trabalha de cima para baixo.

## 3. Pacote Docker e implantação na PGMS

**Esse item já está entregue** — o pacote foi enviado a vocês pelo WhatsApp. Não há
pendência técnica nossa, e a solução já pode ser instalada e testada no ambiente da PGMS.
Antes do envio, encontramos e corrigimos dois problemas que impediam a subida (a
instalação exigia uma chave de API da OpenAI que nenhuma parte do sistema usa mais, já
que o Agente 1 passou a ser totalmente determinístico; e apontava para um script que não
existe mais no projeto).

Foram enviados:

- **Guia de Instalação** (PDF e DOCX), com o passo a passo completo;
- **Manual de uso** do painel e da API;
- a **imagem Docker exportada**, para `docker load` — não exige que a PGMS construa nada
  nem tenha acesso ao repositório. Se a política de vocês exigir o código-fonte para
  build local, é só pedir que enviamos.

Requisitos do ambiente, para adiantar a preparação do lado de vocês:

| Item | Valor |
| ---- | ----- |
| Memória do container | **2 GB mínimo** |
| Porta publicada | 3000 (configurável) |
| Volumes persistentes | 4 pastas (PDFs recebidos, JSON, resultados, dados) |
| Disco | dimensionar pelo volume de PDFs — há limpeza automática configurável |
| Acesso externo | nenhum. O sistema **não faz chamadas para fora**, não usa serviço de IA de terceiros e não envia dado algum para a internet |

**Um passo não pode ser pulado:** aumentar o limite de tamanho de requisição no proxy de
entrada (Traefik/Nginx/balanceador). O padrão da maioria dos proxies é bem menor que
100 MB, e é ele quem recusa o arquivo **antes** de a requisição chegar ao sistema — foi
essa a causa da falha relatada com arquivos grandes. Está documentado no guia como passo
obrigatório.

Se for do interesse de vocês, acompanhamos a primeira subida em conjunto — costuma
resolver em uma sessão o que por mensagem levaria uma semana. E se algum dos arquivos não
tiver chegado completo (o WhatsApp às vezes falha com arquivo grande), avisem que
reenviamos por outro canal.

## 4. APTO / NÃO APTO

**Já removido do processamento.** O Agente 1 hoje é 100% determinístico: extrai o que
está no processo e não emite juízo de viabilidade. Nenhum processo é mais reprovado, e
todos seguem para o Agente 2.

Ressalva, para não haver surpresa: ainda restam **menções residuais ao rótulo na
documentação da API (Swagger) e na tela de consulta por número de processo** — texto
antigo, sem efeito algum sobre o resultado. Estamos limpando essas ocorrências na próxima
revisão.

## 5. Informações em espanhol

As colunas do Excel do Agente 1 **já estavam em português**, e o JSON do Agente 1 sai
integralmente em português — dá para conferir na estrutura descrita no item 1. Havia
espanhol em três pontos que chegavam a vocês, e todos foram traduzidos:

- **todo o log do Agente 2** — o que aparece ao vivo no painel e no acompanhamento da API;
- **chaves do JSON** — `generado_em`, `total_procesados`, `es_execucao_fiscal` e
  `version_agente2` hoje são `gerado_em`, `total_processados`, `e_execucao_fiscal` e
  `versao_agente2`;
- o marcador `SIN_NP_None`, que aparecia dentro do Excel quando o número do processo não
  era localizado — hoje sai em português.

Se aparecer qualquer outro termo em espanhol em algum arquivo que vocês recebam, é só
apontar que corrigimos.

## 6. Retirar a última movimentação do processamento

**Podemos retirar, sim** — e concordamos que o dado do MNI é mais confiável que o
extraído do PDF. Antes de executar, precisamos que vocês escolham entre duas saídas,
porque há um efeito colateral:

A última movimentação alimenta **uma regra de priorização**: *5 anos ou mais sem
movimentação → prioridade ALTA*. Ela **não** afeta o alerta de prescrição do art. 174 —
esse é calculado a partir do exercício fiscal e do status da citação, e continua
funcionando de qualquer forma.

| Opção | O que acontece |
| ----- | -------------- |
| **(a) Remover** | O Agente 1 deixa de extrair a data e a regra dos 5 anos deixa de existir. A priorização passa a ser por valor + prescrição. Mais simples e mais rápido. |
| **(b) Receber do MNI** *(nossa recomendação)* | O SIAP envia a data junto com o processo e a regra continua valendo — com dado mais confiável do que o extraído do PDF. |

Se a escolha for **(b)**, precisamos apenas de duas informações: em que formato a data
viria e a partir de quando. A implementação é pequena de qualquer lado.

Nos digam qual das duas e executamos.

## 7. Forma de processamento — lotes pequenos, ou um processo por vez pelo SIAP

**O cenário que vocês descrevem já funciona hoje**, sem alteração de arquitetura: o lote
aceita de 1 a N PDFs e **não há quantidade mínima**. Um lote de um único processo é um
caso normal de uso.

O fluxo atual, do ponto de vista do SIAP, tem duas etapas:

```http
1. POST /api/v1/lotes            (1 PDF)   → 202 {"lote_id": "...", "status": "na_fila"}
2. GET  /api/v1/lotes/{lote_id}/resultado  → priorização em JSON
```

**Se a expectativa é que a própria resposta do envio já traga o resultado**, sem essa
segunda consulta, dá para fazer: criamos um **endpoint dedicado ao envio de um processo
só**, que devolve a priorização na mesma chamada. Não é complexo, mas **leva um pouco
mais de tempo** que os demais ajustes, porque exige tratar o caso do processo muito
grande: nele, o OCR pode ultrapassar o tempo que uma requisição HTTP consegue ficar
aberta, e a chamada precisa cair automaticamente no modelo atual (identificador +
consulta), sem quebrar a integração do lado do SIAP. É só confirmarem que essa é a
expectativa que encaixamos no cronograma.

A fila é serial — um lote por vez, na ordem de chegada —, então acionamentos simultâneos
de vários usuários do SIAP entram na fila e são atendidos em sequência, sem risco de
concorrência.

Sobre o tempo: o custo é dominado pelo OCR das páginas digitalizadas (≈0,73 s por página
a 200 dpi). Para dimensionar: um processo de **105 MB e 415 páginas** — o maior que
recebemos de vocês — foi concluído em **61 segundos**. Um processo comum, de poucas
dezenas de páginas, sai em segundos.

Outros dois ajustes que recomendamos para esse modelo de uso:

1. **Excel acumulado regerado sob demanda.** Hoje o Agente 2 regera a planilha acumulada
   a cada lote, a partir do histórico inteiro. Com um lote grande isso é irrelevante; com
   chamadas unitárias frequentes, vira trabalho repetido. Sugerimos que a chamada
   unitária devolva só o JSON e que o Excel seja gerado sob demanda ou em horário fixo.
2. **Consulta por número de processo em JSON.** Já existe o endpoint
   `GET /api/v1/processos?numero=...`, mas ele devolve texto formatado, pensado para
   leitura humana. Para o SIAP consumir, entregamos a mesma informação em JSON.

Nenhum deles é impeditivo para começarem os testes — todos podem ser feitos com o sistema
já instalado no ambiente de vocês.

## Em andamento do nosso lado

Independentemente dos pontos acima, já estamos trabalhando em melhorias de desempenho. A
principal é um **banco de extrações de OCR**: as páginas já reconhecidas ficam
armazenadas, de forma que um arquivo reenviado — ou um processo que volte para nova
análise — não paga de novo o custo do reconhecimento. É justamente o que mais pesa no
tempo de resposta, e o ganho aparece direto no cenário de acionamento unitário pelo SIAP
descrito no item 7.

---

## Sobre o relatório de medição e a nota fiscal

Dos sete pontos, **cinco estão concluídos** (1, 2, 3, 4 e 5) — incluindo a entrega do
pacote Docker, do guia e do manual — e **dois dependem apenas de uma definição de
vocês**:

- **item 6** — remover a última movimentação, ou recebê-la do MNI;
- **item 2** — os valores de corte da priorização (R$ 5.000 / R$ 1.000 são provisórios
  nossos).

Ambos são ajustes de configuração e não bloqueiam a instalação nem os testes. Como a
solução já está nas mãos de vocês para instalação e testes, entendemos a Etapa 1 como
cumprida; assim que confirmarem essas duas definições, seguimos com o relatório de
medição e a nota fiscal correspondente.

Ficamos à disposição.
