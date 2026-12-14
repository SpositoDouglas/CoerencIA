"""Caminhos e funções compartilhadas pelos scripts dos experimentos."""
import json
import os
import re
import sys
import unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from dotenv import load_dotenv  # noqa: E402

load_dotenv(RAIZ / ".env")

import coerencia_engine as engine  # noqa: E402

TCCS = RAIZ / "experimentos" / "tccs"
RESULTADOS = RAIZ / "experimentos" / "resultados"
RIGOR = "Médio"
CATEGORIAS = [*engine.MAPPABLE_SECTIONS, "ignorar"]


def api_key() -> str | None:
    return os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")


def slug(nome: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", sem_acento.lower()).strip("_")


def ler_json(caminho: Path):
    return json.loads(caminho.read_text(encoding="utf-8"))


def salvar_json(caminho: Path, dados) -> None:
    caminho.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")


def tccs_confirmados() -> list[str]:
    """TCCs cujo mapeamento já foi conferido pelo Douglas ("confirmado": true)."""
    return sorted(
        p.stem.removeprefix("mapeamento_")
        for p in RESULTADOS.glob("mapeamento_*.json")
        if not p.stem.endswith("_sugerido") and ler_json(p).get("confirmado")
    )


def montar_secoes(tcc: str) -> dict:
    """Monta as seções com o mapeamento confirmado, pela mesma função usada na rota /api/analyze-mapped."""
    cache = ler_json(TCCS / f"{tcc}.segmentos.json")
    mapa = ler_json(RESULTADOS / f"mapeamento_{tcc}.json")
    user_mapping = {str(s["indice"]): s["categoria"] for s in mapa["segmentos"]}
    return engine.assemble_sections_from_mapping(cache["segments"], user_mapping, mapa["intro_elementos"])


def config() -> engine.AnalysisConfig:
    return engine.AnalysisConfig("Análise detalhada", "Sentence-BERT padrão", RIGOR)
