"""Base dos scripts dos experimentos: caminhos, cliente da API sem Gemini e leitura dos arquivos privados.

Todas as medições rodam sem IA. O main.py executa load_dotenv() ao ser importado, o que traria a
chave do .env de volta ao processo; por isso a chave é removida depois da importação, e
genai.Client é substituído por uma função que interrompe o experimento se for chamada.
"""
import csv
import json
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

import coerencia_engine as engine  # noqa: E402
import main  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

for _nome in ("GOOGLE_API_KEY", "GEMINI_API_KEY"):
    os.environ.pop(_nome, None)
assert main._get_api_key() is None, "a chave do Gemini continua definida no processo"


def _gemini_bloqueado(*_, **__):
    raise RuntimeError("O Gemini foi chamado durante um experimento sem IA.")


engine.genai.Client = _gemini_bloqueado

EXPERIMENTOS = RAIZ / "experimentos"
PRIVADO = EXPERIMENTOS / "privado"
RESULTADOS = EXPERIMENTOS / "resultados"
cliente = TestClient(main.app)


def tccs() -> list[dict]:
    """Linhas de privado/mapa.csv (codigo, arquivo, autor, orientador, titulo)."""
    with open(PRIVADO / "mapa.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def ler_json(caminho: Path):
    return json.loads(caminho.read_text(encoding="utf-8"))


def salvar_json(caminho: Path, dados) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")


def salvar_csv(caminho: Path, linhas: list[dict]) -> None:
    with open(caminho, "w", newline="", encoding="utf-8") as f:
        escritor = csv.DictWriter(f, fieldnames=list(linhas[0]))
        escritor.writeheader()
        escritor.writerows(linhas)
