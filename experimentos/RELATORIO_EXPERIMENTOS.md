# Relatório dos experimentos

Todos os números abaixo foram copiados dos arquivos de `experimentos/resultados/`, gerados pelos scripts de `experimentos/scripts/`. O arquivo de origem aparece entre parênteses em cada seção. Os TCCs são identificados apenas pelos códigos TCC A a TCC E, sorteados.

## Ambiente
- Python 3.14.10, sentence-transformers 5.5.1, transformers 5.10.2, torch 2.12.0 (execução na CPU). A lista completa de pacotes e o commit da preparação (`9f11836`) estão em `ambiente_experimentos.txt`.
- Código usado nas medições: branch `ajustes-banca` no commit `d8fedb0`, mais a correção da extração de título e autores descrita em "Problemas encontrados" (item 2). Essa correção não altera nenhuma medição: todas as medições foram refeitas depois dela, e os 9 arquivos CSV ficaram idênticos byte a byte aos da execução anterior.
- Modelo: `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`, revisão `e8f8c211226b894fcb81acc59f3b34ba3efd5f42` (fixa no código), carregado do cache local com `HF_HUB_OFFLINE=1`. Limite de 128 tokens por texto, ou seja, blocos de até 126 tokens.
- Execução sem IA confirmada:
  - Todos os scripts rodaram com `env -u GOOGLE_API_KEY -u GEMINI_API_KEY`. Como o `main.py` chama `load_dotenv()` na importação, os scripts removem as duas variáveis depois de importá-lo e verificam que `_get_api_key()` retorna `None`.
  - `genai.Client` foi substituído por uma função que interrompe o experimento se for chamada, e ela nunca foi acionada.
  - A extração usou `propose_mapping=False` e a análise usou `use_gemini=False`. Nenhuma resposta da análise trouxe `gemini_report` nem `gemini_erro`, o que o script verifica.
- Rigor Médio em todas as medições, exceto na comparação entre níveis de rigor.

## TCCs usados
(`tccs.csv`, `segmentacao.csv`)

| Código | Área | Ano | Motivo da escolha | Seção própria de Problema | Seção própria de Objetivos |
|---|---|---|---|---|---|
| TCC A | Computação | não informado | não informado | não | não |
| TCC B | Computação | não informado | não informado | não | não |
| TCC C | Computação | não informado | não informado | não | não |
| TCC D | Computação | não informado | não informado | não | não |
| TCC E | Computação | não informado | não informado | não | não |

Os cinco são artigos de TCC da mesma instituição. Por decisão do autor, o ano e o motivo da escolha de cada um não foram registrados, para preservar o anonimato. Em nenhum dos cinco o Problema e os Objetivos aparecem em seção própria: os dois foram identificados dentro da Introdução.

## Segmentação (Etapa 2)
(`segmentacao.csv`, `resumo_relatorio.json`)

| Código | Segmentos | Sugestões mantidas | Corrigidas: categoria | Corrigidas: ignorar | Elementos da Introdução encontrados | Usados |
|---|---|---|---|---|---|---|
| TCC A | 8 | 8 | 0 | 0 | 8 | 2 |
| TCC B | 7 | 7 | 0 | 0 | 5 | 2 |
| TCC C | 7 | 7 | 0 | 0 | 4 | 1 |
| TCC D | 8 | 8 | 0 | 0 | 4 | 1 |
| TCC E | 8 | 8 | 0 | 0 | 11 | 3 |

Taxa de acerto geral das sugestões de segmento: 38 de 38 (100%).

- As sugestões vêm só das regras locais (sem IA) e foram conferidas pelo autor, que não corrigiu nenhuma. Um segmento sem sugestão (o cabeçalho com título e autores) conta como "ignorar", porque o sistema não usa esse segmento na análise.
- Dos 32 elementos da Introdução encontrados, 9 foram marcados para uso. As regras locais marcam automaticamente só os elementos de confiança "média" (4 dos 9 usados). Os outros 5 usados tinham confiança "baixa" e foram marcados pelo autor: os objetivos gerais de A, B e E.
- O Problema foi encontrado só em B e E. Por isso, o par Problema ↔ Conclusão não foi avaliado em A, C e D.

## Resultados por TCC (Etapa 3, rigor médio, sem IA)
(`igc_pares.csv`)

| Código | IGC | Classificação | Intro↔Obj | Obj↔Met | Obj↔Res | Prob↔Conc | Res↔Conc | Pares no IGC |
|---|---|---|---|---|---|---|---|---|
| TCC A | 0,7671 | Boa coerência estrutural | 0,8807 forte* | 0,6960 forte | 0,7151 forte | não avaliado | 0,8902 forte | 3 |
| TCC B | 0,6435 | Coerência moderada | 0,6777 moderada* | 0,6466 moderada | 0,5491 moderada | 0,6646 moderada | 0,7137 forte | 4 |
| TCC C | 0,7301 | Boa coerência estrutural | 0,7494 forte* | 0,6826 forte | 0,6442 moderada | não avaliado | 0,8634 forte | 3 |
| TCC D | 0,6680 | Coerência moderada | 0,7233 forte* | 0,6576 moderada | 0,5635 moderada | não avaliado | 0,7830 forte | 3 |
| TCC E | 0,7545 | Boa coerência estrutural | 0,7576 forte* | 0,7293 forte | 0,7379 forte | 0,6637 moderada | 0,8872 forte | 4 |

\* Par fora do IGC: os Objetivos foram montados com trechos da própria Introdução, então o par compara a Introdução com um pedaço dela mesma. Isso aconteceu nos cinco TCCs.

Nenhum par ficou abaixo do limiar crítico do rigor Médio (0,50). Nenhuma das cinco análises gerou trechos críticos.

## Classificação por nível de rigor
(`igc_rigor.csv`)

| Código | IGC | Baixo | Médio | Alto |
|---|---|---|---|---|
| TCC A | 0,7671 | Boa coerência estrutural | Boa coerência estrutural | Boa coerência estrutural |
| TCC B | 0,6435 | Boa coerência estrutural | Coerência moderada | Coerência moderada |
| TCC C | 0,7301 | Boa coerência estrutural | Boa coerência estrutural | Coerência moderada |
| TCC D | 0,6680 | Boa coerência estrutural | Coerência moderada | Coerência moderada |
| TCC E | 0,7545 | Boa coerência estrutural | Boa coerência estrutural | Boa coerência estrutural |

O teste com os três níveis confirmou que as similaridades de todos os pares e o IGC são idênticos nos três níveis, nos cinco TCCs. Só a classificação muda.

## Cobertura das seções
(`cobertura.csv`, `resumo_relatorio.json`)

Proporção de cada seção que a versão anterior do sistema lia (`proporcao_sem_blocos`, ou seja, os primeiros 126 tokens divididos pelo total de tokens da seção). Com a divisão em blocos, a versão atual usa 100% de todas as seções.

| Seção | TCCs | Média | Mínimo | Máximo |
|---|---|---|---|---|
| Introdução | 5 | 0,1734 | 0,1290 | 0,2437 |
| Metodologia | 5 | 0,1013 | 0,0496 | 0,1810 |
| Resultados | 5 | 0,0542 | 0,0377 | 0,0916 |
| Conclusão | 5 | 0,2710 | 0,1780 | 0,4421 |
| Objetivos | 5 | 1,0000 | 1,0000 | 1,0000 |
| Problema | 2 | 1,0000 | 1,0000 | 1,0000 |

Objetivos e Problema, montados com frases da Introdução, têm de 23 a 87 tokens e cabiam inteiros no limite. Nas seções longas, a versão anterior lia em média de 5% (Resultados) a 27% (Conclusão) do texto.

## Trechos críticos
(`trechos_criticos.csv`)

Nenhum trecho crítico nas análises originais dos cinco TCCs, porque nenhum par ficou abaixo de 0,50. O arquivo tem só o cabeçalho. Trechos críticos apareceram apenas na troca da Conclusão (seção seguinte). O texto deles fica fora do repositório.

## Troca da Conclusão (Etapa 4)
(`troca_conclusao.csv`, `resumo_relatorio.json`)

IGC de cada TCC (linha) com a Conclusão de outro TCC (coluna), no rigor Médio:

| X \ Conclusão de | Original | TCC A | TCC B | TCC C | TCC D | TCC E |
|---|---|---|---|---|---|---|
| TCC A | 0,7671 | | 0,6866 | 0,7117 | 0,7433 | 0,7285 |
| TCC B | 0,6435 | 0,4796 | | 0,5785 | 0,5164 | 0,5376 |
| TCC C | 0,7301 | 0,5998 | 0,6382 | | 0,6178 | 0,6444 |
| TCC D | 0,6680 | 0,6799 | 0,6208 | 0,6417 | | 0,6560 |
| TCC E | 0,7545 | 0,6809 | 0,5994 | 0,5981 | 0,6636 | |

- 20 combinações. IGC médio de 0,7126 no original e de 0,6311 com a troca, uma queda média de 0,0815.
- O IGC caiu em 19 das 20 trocas. A exceção foi o TCC D com a Conclusão do TCC A: o IGC subiu de 0,6680 para 0,6799, e Resultados ↔ Conclusão subiu de 0,7830 para 0,8187.
- A classificação mudou em 8 das 20 trocas.
- Queda média de Problema ↔ Conclusão: 0,2710 (8 trocas, só em B e E, que têm Problema).
- Queda média de Resultados ↔ Conclusão: 0,1830 (20 trocas).
- Trechos críticos apareceram em 8 das 20 trocas. Nas análises originais não havia nenhum.

## Linha de base entre TCCs diferentes (Etapa 5)
(`linha_de_base.csv`, `linha_de_base_resumo.csv`)

| Par | Média entre TCCs diferentes | Mín. | Máx. | Média dentro do mesmo TCC |
|---|---|---|---|---|
| Introdução ↔ Objetivos | 0,4810 (n = 20) | 0,1677 | 0,8261 | 0,7577 (n = 5) |
| Objetivos ↔ Metodologia | 0,4792 (n = 20) | 0,2008 | 0,7606 | 0,6824 (n = 5) |
| Objetivos ↔ Resultados | 0,4531 (n = 20) | 0,2281 | 0,7189 | 0,6420 (n = 5) |
| Problema ↔ Conclusão | 0,3932 (n = 8) | 0,2295 | 0,5352 | 0,6642 (n = 2) |
| Resultados ↔ Conclusão | 0,6445 (n = 20) | 0,3984 | 0,8188 | 0,8275 (n = 5) |

- Em todos os pares, a média dentro do mesmo TCC ficou acima da média entre TCCs diferentes. A diferença foi de 0,18 a 0,28, conforme o par.
- O par Resultados ↔ Conclusão é alto mesmo entre trabalhos sem relação: média de 0,6445, perto do limite de "forte" no rigor Médio (0,68). O máximo (0,8188) passa desse limite.
- Os máximos de Introdução ↔ Objetivos (0,8261) e Objetivos ↔ Metodologia (0,7606) entre TCCs diferentes também passam de 0,68. As médias, porém, ficam abaixo de 0,50.
- O desvio padrão por par está em `linha_de_base_resumo.csv`.

## Capturas (Etapa 6)
- TCC escolhido: TCC B, o único com os cinco pares preenchidos e IGC "Coerência moderada". Nenhum TCC tinha par abaixo do limiar crítico, então as capturas não mostram trechos críticos.
- Sem IA: não há tela de diagnóstico do Gemini.
- Como as telas foram geradas: com a própria interface (`static/app.js`) num navegador sem janela (Firefox headless), preenchida com as respostas reais das rotas `/api/extract-segments` e `/api/analyze-mapped` para o TCC B e com o mapeamento confirmado na Etapa 2. A tela de resultados mostra os mesmos valores da Etapa 3 (IGC 0,64, 4 de 5 pares no IGC).
- Arquivos em `experimentos/resultados/capturas/`:
  - `resultado_TCC_B.png`: painel de resultados, com IGC, abrangência, origem dos elementos e matriz de similaridade.
  - `revisao_TCC_B.png`: revisão do mapeamento inteira, e as mesmas regiões divididas em três partes para caber no artigo:
    - `revisao_TCC_B_1_metadados_elementos.png`: metadados e elementos da Introdução;
    - `revisao_TCC_B_2_secoes.png`: seções detectadas, primeira parte;
    - `revisao_TCC_B_3_secoes.png`: seções detectadas, segunda parte.
- Regiões cobertas com retângulos sólidos. A posição de cada região foi lida dos próprios elementos da página.
  - Resultado: o bloco com título e autores.
  - Revisão: os campos Título e Autores, o texto citado dos 5 elementos da Introdução, o título e a prévia do primeiro segmento (cabeçalho do artigo), a prévia de texto dos 7 segmentos e as 5 etiquetas de subseção do Referencial.
  - Ficaram visíveis: tipos de elemento, confiança, caixas marcadas, títulos genéricos das seções, sugestões, categorias escolhidas, valores, faixas e cores.

### Trechos críticos: TCC B com a Conclusão do TCC A
- Caso capturado: o TCC B analisado com a Conclusão do TCC A, sem IA e com rigor Médio. É um desalinhamento conhecido: o IGC cai de 0,6435 (original) para 0,4796, com a classificação "Incoerência significativa", e há trechos críticos em dois pares.
- Como as telas foram geradas: pelo mesmo método das capturas anteriores, com o script `experimentos/scripts/capturar_troca.py`. Ele monta os segmentos do TCC B com o conteúdo do segmento mapeado como Conclusão trocado pelo do segmento mapeado como Conclusão no TCC A, chama a rota `/api/analyze-mapped` com o mapeamento e os elementos da Introdução confirmados do TCC B e preenche a interface com a resposta. O processo da captura rodou sem as variáveis da chave do Gemini, e a chave continuou ausente depois de importar o `main.py`. O servidor usado só entregou a página: o navegador não chamou nenhuma rota de análise.
- Conferência dos valores: as seções montadas pela rota são iguais às do `trocar_conclusao.py` para o par (B, A). A matriz, o painel e os trechos críticos da rota são idênticos aos do cálculo direto do motor. O IGC (0,4796), a classificação, as similaridades de Problema ↔ Conclusão (0,3242) e Resultados ↔ Conclusão (0,3984) e os dois pares com trecho crítico batem com a linha "TCC B, TCC A" do `troca_conclusao.csv`. A tela mostra esses valores com duas casas: IGC 0.48, abrangência 4/5 e matriz 0.68 (fora do IGC), 0.65, 0.55, 0.32 e 0.40.
- Arquivos novos em `experimentos/resultados/capturas/`:
  - `resultado_TCC_B_conclusao_A.png`: painel de resultados, com IGC, classificação, abrangência, origem dos elementos e matriz de similaridade;
  - `trechos_criticos_TCC_B_conclusao_A.png`: os alertas críticos dos pares Problema ↔ Conclusão (score 0.32) e Resultados ↔ Conclusão (score 0.40), com os trechos e a sugestão.
- Regiões cobertas com retângulos sólidos, com a posição lida dos próprios elementos da página:
  - Resultado: o bloco com título e autores.
  - Trechos críticos: o texto citado dos 4 trechos (o trecho do TCC B e o da Conclusão do TCC A, nos dois cartões) e os termos que a sugestão insere depois de "não cobre com clareza".
  - Ficaram visíveis: nomes dos pares, valores, faixas, cores, a classificação do IGC, os rótulos "Trecho A" e "Trecho B", os cabeçalhos dos cartões e a parte fixa da sugestão.
- A similaridade de cada trecho não aparece na tela, porque o cartão de alerta mostra só a similaridade do par. Pela resposta da rota, ela é 0,3611 no trecho de Problema ↔ Conclusão e 0,1599 no de Resultados ↔ Conclusão. A interface não foi alterada.

## Verificação do anonimato
- Termos procurados: 72 no total, que são as palavras de 4 letras ou mais dos nomes dos autores e orientadores e dos títulos listados em `experimentos/privado/mapa.csv` (sem palavras funcionais), mais os nomes dos cursos de Computação e o nome, a sigla e a cidade da instituição. A busca ignorou maiúsculas e acentos e considerou só palavras inteiras.
- Onde: os 18 arquivos de texto de `experimentos/resultados/` e `experimentos/scripts/`, este relatório, o `RELATORIO_AJUSTES_BANCA.md` e as mensagens de todos os commits da branch `ajustes-banca`.
- Resultado: nenhum nome de pessoa, de curso ou de instituição. Oito palavras genéricas que também aparecem nos títulos foram encontradas em outro sentido: "análise", "aplicação", "caso", "dados", "data", "identificação", "real" e "sistema". Exemplos: comentários sobre a análise, o parâmetro `dados` de uma função, o argumento `data=` de uma requisição e "Data da execução". Nenhuma foi corrigida, porque não identificam os trabalhos.
- Imagens: as capturas foram conferidas visualmente depois da cobertura.
- Capturas dos trechos críticos: a mesma busca, com os mesmos 72 termos, foi refeita no script `capturar_troca.py`, neste relatório e na mensagem do commit novo. No script apareceu só "data", no campo `img["data"]` da resposta do navegador. No relatório apareceram as mesmas 8 palavras genéricas listadas acima, e na mensagem do commit nenhuma. As duas imagens novas foram conferidas visualmente depois da cobertura.
- Nenhum arquivo de `experimentos/privado/` está versionado (`git ls-files` não lista nenhum).

## Testes
`pytest -q`: 62 passaram (2 avisos de depreciação de bibliotecas de terceiros). São os 56 do início do roteiro e mais 6 novos em `tests/test_metadados_autores.py`. Depois das capturas dos trechos críticos, `pytest -q` foi rodado de novo: 62 passaram, com os mesmos 2 avisos.

## Problemas encontrados
1. **Envio ao Gemini antes deste roteiro.** Numa preparação anterior, feita com outro roteiro que pedia execução com IA quando houvesse chave, trechos de 8 TCCs (os 5 usados e 3 descartados) foram enviados ao Google na sugestão de mapeamento e na identificação dos elementos da Introdução. Nenhum resultado dessa preparação foi usado. O material dela está em `experimentos/privado/` e o envio não pode ser desfeito.
2. **Extração de título e autores (erro no sistema, corrigido).** Em 4 dos 5 TCCs, a extração de metadados por regras locais juntava a linha dos autores ao título e não encontrava nenhum autor. A causa era o número de afiliação colado aos nomes ("Nome 1 , Outro 1"), que fazia a regra descartar o trecho como nome. Com a autorização do autor, a regra foi corrigida em `coerencia_engine.py`, com o teste novo `tests/test_metadados_autores.py`: agora os 5 TCCs saem com o título exato e 2 autores. Título e autores não entram no cálculo, e as medições refeitas depois da correção ficaram idênticas.
3. **Etiqueta "fora do IGC" (interface, corrigido).** A etiqueta quebrava em duas linhas ao lado do nome do par. Com a autorização do autor, foi corrigida em `static/style.css`. As capturas já mostram a versão corrigida.
4. **Nenhum TCC tem seção própria de Problema ou Objetivos.** Por isso, o par Introdução ↔ Objetivos ficou fora do IGC nos cinco, e o IGC de cada TCC é a média de 3 ou 4 pares. O Problema só foi encontrado em 2 TCCs, então Problema ↔ Conclusão foi avaliado só em B e E.
5. **Sem pares fracos nos TCCs originais.** A demonstração de trechos críticos depende da troca da Conclusão. A tela de trechos críticos foi capturada com o TCC B e a Conclusão do TCC A (seção "Capturas"). O cartão de alerta mostra a similaridade do par, mas não a do trecho.
6. **Linha de base alta em Resultados ↔ Conclusão.** Entre TCCs diferentes, a média é 0,6445 e o máximo passa do limite de "forte" no rigor Médio. Os cinco TCCs são da mesma área e escritos no mesmo formato de artigo, o que pode aproximar textos sem relação direta.
7. **Troca que aumentou o IGC.** O TCC D com a Conclusão do TCC A teve IGC maior que o original. Os dois trabalhos tratam de temas próximos.
8. **Aviso do tokenizador.** Durante a análise, a biblioteca `transformers` avisou "Token indices sequence length is longer than the specified maximum sequence length (212 > 128)". O aviso vem da contagem de tokens de uma frase longa, antes de ela ser dividida por palavras, e não de um texto enviado ao modelo. Na verificação da divisão em blocos, nenhum bloco passou de 126 tokens.
9. **Árvore de trabalho.** No início deste roteiro, a branch tinha alterações ainda não commitadas da limpeza do material anterior. O commit de cada etapa ficou a cargo do autor.
