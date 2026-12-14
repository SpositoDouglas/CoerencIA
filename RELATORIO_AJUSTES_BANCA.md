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

## Resultados dos experimentos

## Pendências e problemas
