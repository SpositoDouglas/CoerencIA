# Relatório dos ajustes da banca

## Ambiente
- Sistema operacional: Nobara Linux 44 (base Fedora 44), kernel 7.3.8-201.eac.nobara.fc44.x86_64
- Processador: AMD Ryzen 7 5800XT (8 núcleos), 31 GiB de RAM
- Python: 3.14.10 (ambiente virtual `.venv` do projeto)
- Execução do modelo: CPU. A máquina tem uma GPU AMD Radeon RX 9050/9060 XT, mas o torch instalado (2.12.0+cu130) é a versão para CUDA (NVIDIA), então `torch.cuda.is_available()` retorna `False` e o modelo roda na CPU.
- Data da execução: 14/12/2026
- Lista completa de pacotes: `experimentos/ambiente.txt` (saída de `python --version` e `pip freeze`)

## Etapa 0: preparação
- Situação: concluída
- O que foi feito: criada a branch `ajustes-banca` a partir da `main` (commit base `888116c`); registrado o ambiente; criado este relatório.
- Arquivos alterados: `RELATORIO_AJUSTES_BANCA.md`, `experimentos/ambiente.txt`
- Testes: 18 passaram antes de qualquer mudança (2 avisos de depreciação de bibliotecas de terceiros, `anyio`/pytest e `httpx` no `TestClient`, sem relação com o sistema)
- Observações para o artigo: nenhuma.

## Etapa 1: seção inteira no vetor (opção A)
- Situação: concluída
- O que foi feito: aplicado o patch `opcao-A-blocos-secoes.patch` (`git apply --check` sem erros, depois `git apply`). O vetor de cada seção passou a ser calculado a partir da seção inteira, dividida em blocos. O resultado da análise ganhou o campo `cobertura_secoes`.
- Arquivos alterados: `coerencia_engine.py` (funções novas `_count_tokens`, `_split_into_blocks` e `_section_embeddings`; `analyze_sections` passa a usar `_section_embeddings` e devolve `cobertura_secoes`), `tests/test_blocos_secoes.py` (novo)
- Testes: 22 passaram (18 anteriores e 4 novos em `tests/test_blocos_secoes.py`: limite dos blocos sem perda de texto, frase longa dividida por palavras, vetor ponderado com todos os blocos, campo `cobertura_secoes` na análise)
- Verificação extra com o modelo real (cache local, sem rede): o modelo padrão tem `max_seq_length` = 128, então o limite por bloco é 126 tokens. Um texto de teste (o `README.md`, 2.542 tokens) foi dividido em 23 blocos. A contagem de tokens feita frase a frase coincidiu com a tokenização de cada bloco inteiro (diferença 0), e nenhum bloco passou de 126 tokens. Ou seja, nenhum trecho é cortado pelo modelo.
- Observações para o artigo:

  **Como a divisão em blocos funciona (para a seção 2.2).** O modelo Sentence-BERT usado lê no máximo 128 tokens por texto, e dois deles são reservados para marcadores de início e fim. Antes desta mudança, cada seção era enviada inteira ao modelo, e tudo o que passava dos primeiros 126 tokens era descartado sem aviso. Agora o sistema divide cada seção em blocos de até 126 tokens antes de gerar o vetor. A divisão segue a ordem do texto e junta frases inteiras no mesmo bloco enquanto couberem. Quando a próxima frase não cabe, o bloco é fechado e começa outro. Só uma frase que sozinha passa de 126 tokens é cortada, e nesse caso o corte é feito entre palavras. Cada bloco gera um vetor. O vetor da seção é a média desses vetores, em que cada bloco pesa conforme o seu número de tokens (um bloco com 120 tokens pesa mais que um com 30), e o resultado é normalizado para ter comprimento 1, como os vetores que o modelo produz. Assim, toda a seção entra no cálculo da similaridade. Os trechos críticos continuam a ser localizados comparando frase a frase, sem mudança.

  **Proporção que entrava no cálculo antes da mudança.** Para cada seção preenchida, o resultado traz `cobertura_secoes` com `tokens` (total de tokens da seção), `blocos` (número de blocos) e `proporcao_sem_blocos` = mín(1; 126 / tokens). Este último é a fração da seção que o modelo lia antes desta mudança. Por exemplo, uma seção de 1.260 tokens tem `proporcao_sem_blocos` = 0,10: antes, só 10% dela influenciava a similaridade. Os valores dos TCCs reais estão na Etapa 6h.

## Etapa 2: versões exatas (item a)
- Situação: concluída
- Decisão do Douglas: fixar a revisão `e8f8c211226b894fcb81acc59f3b34ba3efd5f42` em `_load_model`, apenas para o modelo padrão. O "Modelo Customizado" continua sem revisão fixa.
- O que foi feito: no `requirements.txt`, cada `>=` foi trocado pela versão exata instalada (`==`), conforme o `pip freeze` de `experimentos/ambiente.txt`. Só as dependências diretas já listadas foram fixadas; o extra `uvicorn[standard]` foi mantido. `pip install --dry-run -r requirements.txt` confirmou que o ambiente atual já atende todas as versões. A revisão do modelo no cache local do Hugging Face (`refs/main`) é `e8f8c211226b894fcb81acc59f3b34ba3efd5f42`, a mesma citada no artigo (`e8f8c211`). Essa revisão foi fixada no código: as constantes `DEFAULT_MODEL` e `DEFAULT_MODEL_REVISION` foram criadas em `coerencia_engine.py`, e `_load_model` passa `revision=DEFAULT_MODEL_REVISION` a `SentenceTransformer` quando o modelo é o padrão. O carregamento real, sem rede e a partir do cache, funcionou com a revisão fixa.
- Arquivos alterados: `requirements.txt`, `coerencia_engine.py`, `tests/test_revisao_modelo.py` (novo)
- Testes: 24 passaram (2 novos em `tests/test_revisao_modelo.py`: o modelo padrão recebe a revisão fixa; o modelo customizado não recebe revisão)
- Observações para o artigo: a revisão do modelo agora está fixa no código, então o artigo pode dizer que a demonstração usa sempre a revisão e8f8c211. Tabela para o Quadro 1. As versões de transformers e torch não estão no `requirements.txt` (são dependências indiretas do sentence-transformers), mas foram as usadas na demonstração.

| Biblioteca | Versão |
|---|---|
| Python | 3.14.10 |
| sentence-transformers | 5.5.1 |
| transformers | 5.10.2 |
| torch | 2.12.0 (build CUDA 13.0, executado na CPU) |
| numpy | 2.4.6 |
| docling | 2.100.0 |
| fastapi | 0.136.3 |
| uvicorn | 0.49.0 |
| google-genai | 2.8.0 |
| python-dotenv | 1.2.2 |
| python-multipart | 0.0.32 |
| Modelo | sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2, revisão e8f8c211226b894fcb81acc59f3b34ba3efd5f42 |

## Etapa 3: aviso sobre o envio ao Gemini (item b)
- Situação: concluída
- Decisão do Douglas: texto aprovado sem a frase sobre revisores humanos.
- O que foi feito: a opção "Sim, usar IA" (SBERT + Gemini) da tela inicial passou a mostrar, dentro do próprio cartão da opção e com o estilo visual de aviso que a interface já usa (`.partial-notice`), o texto:

  > Ao ativar esta opção, trechos do documento, incluindo o título e o nome dos autores, são enviados ao Google pela API do Gemini. Se a chave de API for da cota gratuita, o Google pode usar esse conteúdo para aprimorar seus produtos. Para trabalhos inéditos ou confidenciais, use a opção apenas SBERT.

  Quando não há chave de API no servidor, a opção fica desabilitada e o aviso não aparece, porque nada é enviado.
- Outros pontos em que a IA pode ser ativada: na interface, nenhum. A aplicação sempre começa nessa tela (`phase: 'ai-decision'`, `useAI: null`), e `state.useAI` só muda pelos dois botões dela. Todas as chamadas que usam o Gemini dependem desse valor: identificação de elementos da Introdução (`use_gemini`), upload com proposta de mapeamento (`propose_mapping`), análise manual (`/api/analyze/full`) e análise do upload (`use_gemini`). A única forma de acionar o Gemini sem ver o aviso é chamar a API HTTP diretamente (por exemplo, com `curl`), sem a interface.
- Arquivos alterados: `static/app.js`, `tests/test_aviso_gemini.py` (novo)
- Testes: 25 passaram (1 novo: o texto do aviso está dentro da opção com IA, com a classe `partial-notice`)
- Print da tela: `experimentos/resultados/aviso_gemini.png` (1280×900, capturado com o Firefox em modo headless e o servidor rodando localmente). Pode substituir a Figura 3a do artigo.
- Observações para o artigo: a interface agora informa o envio ao Google no momento da escolha, coerente com o que o artigo já descreve sobre os termos da API do Gemini.

## Etapa 4: faixas do IGC conforme o rigor (item d)
- Situação: concluída
- Decisão do Douglas: opção 1, classificar o IGC com os mesmos limiares do nível de rigor escolhido.
- O que foi feito:
  - `_igc_classification` passou a receber o nível de rigor. IGC ≥ `forte` resulta em "Boa coerência estrutural", IGC ≥ `moderada` em "Coerência moderada", e abaixo disso em "Incoerência significativa". Os limiares são os de `RIGOR_THRESHOLDS`, sem alteração de valores.
  - O `painel_geral` ganhou o campo `limiares` (`forte` e `moderada` do rigor usado). A cor do número e da barra do IGC na interface passou a usar esses limites, sem valores fixos no JavaScript.
  - O IGC é arredondado para 4 casas antes de ser classificado, para que o valor exibido, a classificação e a cor usem o mesmo número.
  - Corrigida uma inconsistência que existia antes: um IGC de exatamente 0,70 era classificado como "Coerência moderada" no backend (`<= 0.70`), mas pintado de verde na interface (`>= 0.70`).
  - A interface não tinha legenda com as faixas fixas. A tabela fixa estava só no `README.md`, que foi atualizado.
- Arquivos alterados: `coerencia_engine.py`, `static/app.js`, `README.md`, `tests/test_igc_rigor.py` (novo)
- Testes: 50 passaram (25 novos em `tests/test_igc_rigor.py`: classificação nos limites exatos de cada faixa nos três níveis de rigor; o mesmo IGC de 0,70 é "Boa" no rigor Médio e "Moderada" no Alto; cor do painel gerada pelo JavaScript real, via Node.js, nos mesmos limites)
- Observações para o artigo: as faixas do IGC agora são as mesmas dos pares, conforme o rigor:

| Classificação do IGC | Baixo | Médio | Alto |
|---|---|---|---|
| Boa coerência estrutural | ≥ 0,62 | ≥ 0,68 | ≥ 0,74 |
| Coerência moderada | ≥ 0,44 | ≥ 0,50 | ≥ 0,56 |
| Incoerência significativa | < 0,44 | < 0,50 | < 0,56 |

  Antes eram fixas: < 0,50; de 0,50 a 0,70; > 0,70. No rigor Médio, usado nos experimentos, a única mudança é o limite de "Boa coerência estrutural", que passa de "maior que 0,70" para "maior ou igual a 0,68". Se o artigo cita a classificação do IGC da demonstração atual, ela deve ser conferida com os números novos da Etapa 6h.

## Etapa 5: Objetivos extraídos da Introdução (item e)
- Situação: concluída
- Decisão do Douglas: opção 1, o par continua visível na matriz, marcado como fora do IGC, e não entra na média.
- O que foi feito:
  - Em `analyze_sections`, quando uma das seções do par foi montada com trechos da Introdução (`origem_secoes[...] == "introducao"`) e a outra é a própria Introdução, a linha do par recebe `"fora_do_igc": true` e o campo `aviso_igc`: "A seção Objetivos foi montada com trechos da própria Introdução, então este par compara a Introdução com um pedaço dela mesma. A similaridade fica inflada e o par não entra no IGC." Todas as linhas da matriz agora têm `fora_do_igc` (`false` nos pares normais).
  - O IGC é a média só dos pares que não estão fora do IGC. `pares_avaliados` passou a contar os pares que entram no IGC, e o `painel_geral` ganhou `pares_fora_do_igc`.
  - Se o único par com as duas seções for o que está fora do IGC, o IGC fica nulo com a classificação "Avaliação impossível: nenhum par pode entrar no IGC", e o Gemini não é chamado ("Nenhum par pôde entrar no IGC; não há resultado para interpretar."). Sem nenhum par com as duas seções, a mensagem anterior continua: "Avaliação impossível: nenhum par possui as duas seções".
  - Interface: o par mostra a etiqueta "fora do IGC" e, logo abaixo, o aviso com o motivo. O aviso do painel passou a dizer "N de 5 pares estratégicos entram no IGC" e explica cada motivo só quando ele ocorre (seção ausente ou par fora do IGC).
  - Relatório do Gemini (`main.py`): a linha do par no prompt recebe "FORA DO IGC: <aviso>", e o prompt pede que o diagnóstico explique o motivo e não use essa similaridade como evidência de coerência.
  - Problema extraído da Introdução: não afeta nenhum par. O Problema só participa de Problema ↔ Conclusão, que não compara com a Introdução, então esse par continua no IGC (há teste para isso).
- Arquivos alterados: `coerencia_engine.py`, `main.py`, `static/app.js`, `tests/test_objetivos_da_introducao.py` (novo)
- Testes: 56 passaram (6 novos: Objetivos de seção própria entram no IGC; Objetivos vindos da Introdução ficam visíveis e fora do IGC, com o IGC calculado pelos outros 4 pares; Problema vindo da Introdução não tira nenhum par do IGC; par fora do IGC sozinho deixa o IGC nulo e não chama o Gemini; o prompt do Gemini marca o par; a interface mostra a etiqueta e o aviso)
- Observações para o artigo: quando o TCC não tem seção de Objetivos e eles são identificados na Introdução, o par Introdução ↔ Objetivos é exibido, mas não compõe o IGC, porque compararia a Introdução com um trecho dela mesma. Nesse caso, o IGC é a média de até 4 pares. A expressão "pares avaliados" no painel e no artigo passa a significar "pares que entram no IGC".

## Etapa 6: experimentos
- Situação: em andamento (preparação concluída; aguardando os PDFs e o critério de escolha dos TCCs)
- Critério de escolha dos TCCs: (pendente)
- O que foi feito: criadas as pastas `experimentos/tccs/` (fora do git, pelo `.gitignore`), `experimentos/scripts/` e `experimentos/resultados/`. Os scripts reutilizam as funções do sistema, sem reimplementar a lógica: `convert_document_to_markdown`, `_clean_docling_markdown`, `detect_document_segments`, `propose_section_mapping_with_ai`, `analyze_intro_elements`, `assemble_sections_from_mapping`, `analyze_sections`, `_section_embeddings` e `main._attach_gemini_report`. Todas as análises usam o rigor Médio.
  - `preparar.py`: converte cada PDF e gera `mapeamento_<tcc>_sugerido.json` (sugestão automática, não é editada), `mapeamento_<tcc>.json` (para o Douglas conferir e marcar `"confirmado": true`) e `segmentacao_<tcc>.csv` (6k). O texto extraído fica em `experimentos/tccs/<tcc>.segmentos.json`, fora do git.
  - `analisar.py`: 6h (modo local e, com chave de API, com o Gemini) e 6i (`--troca ALVO DOADOR`).
  - `linha_base.py`: 6j. `acerto_segmentacao.py`: 6k.
  - Os scripts foram testados de ponta a ponta com dois documentos fictícios, sem chave de API. Os arquivos desse teste foram apagados e nenhum número dele entra neste relatório.
- Tempos: o sistema não registra tempos. Os tempos de conversão (Docling), de análise SBERT e do Gemini são medidos pelo `analisar.py` e pelo `preparar.py` com `time.perf_counter`, e o modelo é carregado antes da medição. Ficam no campo `tempos_experimento_s` de cada JSON.
- Observação sobre o modo com IA: com o mesmo mapeamento confirmado, o IGC e as similaridades são iguais nos dois modos, porque o Gemini não participa do cálculo SBERT. A diferença entre as execuções é o relatório interpretativo do Gemini. A IA também influencia a sugestão de mapeamento e a identificação dos elementos da Introdução, e isso é medido na 6k. Quando o Gemini não classifica um trecho, a sugestão "com IA" mantém a sugestão das regras locais, como no sistema.

## Resultados dos experimentos

## Pendências e problemas
