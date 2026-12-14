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
- Testes: 18 passaram antes de qualquer mudança (2 avisos de depreciação do `httpx` no `TestClient`, sem relação com o sistema)
- Observações para o artigo: nenhuma.

## Etapa 1: seção inteira no vetor (opção A)
- Situação: concluída
- O que foi feito: aplicado o patch `opcao-A-blocos-secoes.patch` (`git apply --check` sem erros, depois `git apply`). O vetor de cada seção passou a ser calculado a partir da seção inteira, dividida em blocos. O resultado da análise ganhou o campo `cobertura_secoes`.
- Arquivos alterados: `coerencia_engine.py` (funções novas `_count_tokens`, `_split_into_blocks` e `_section_embeddings`; `analyze_sections` passa a usar `_section_embeddings` e devolve `cobertura_secoes`), `tests/test_blocos_secoes.py` (novo)
- Testes: 22 passaram (18 anteriores e 4 novos em `tests/test_blocos_secoes.py`: limite dos blocos sem perda de texto, frase longa dividida por palavras, vetor ponderado com todos os blocos, campo `cobertura_secoes` na análise)
- Verificação extra com o modelo real (cache local, sem rede): o modelo padrão tem `max_seq_length` = 128, então o limite por bloco é 126 tokens. Um texto de teste (o `README.md`, 2.542 tokens) foi dividido em 23 blocos. A contagem de tokens feita frase a frase coincidiu com a tokenização de cada bloco inteiro (diferença 0), e nenhum bloco passou de 126 tokens. Ou seja, nenhum trecho é cortado pelo modelo.
- Observações para o artigo:

  **Como a divisão em blocos funciona (para a seção 2.2).** O modelo Sentence-BERT usado lê no máximo 128 tokens por texto, e dois deles são reservados para marcadores de início e fim. Antes desta mudança, cada seção era enviada inteira ao modelo, e tudo o que passava dos primeiros 126 tokens era descartado sem aviso. Agora o sistema divide cada seção em blocos de até 126 tokens antes de gerar o vetor. A divisão segue a ordem do texto e junta frases inteiras no mesmo bloco enquanto couberem. Quando a próxima frase não cabe, o bloco é fechado e começa outro. Só uma frase que sozinha passa de 126 tokens é cortada, e nesse caso o corte é feito entre palavras. Cada bloco gera um vetor. O vetor da seção é a média desses vetores, em que cada bloco pesa conforme o seu número de tokens (um bloco com 120 tokens pesa mais que um com 30), e o resultado é normalizado para ter comprimento 1, como os vetores que o modelo produz. Assim, toda a seção entra no cálculo da similaridade. Os trechos críticos continuam a ser localizados comparando frase a frase, sem mudança.

  **Proporção que entrava no cálculo antes da mudança.** Para cada seção preenchida, o resultado traz `cobertura_secoes` com `tokens` (total de tokens da seção), `blocos` (número de blocos) e `proporcao_sem_blocos` = mín(1; 126 / tokens). Este último é a fração da seção que o modelo lia antes desta mudança. Por exemplo, uma seção de 1.260 tokens tem `proporcao_sem_blocos` = 0,10: antes, só 10% dela influenciava a similaridade. Os valores dos TCCs reais estão na Etapa 7h.

## Resultados dos experimentos

## Pendências e problemas
