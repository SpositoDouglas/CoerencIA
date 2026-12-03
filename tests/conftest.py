"""Stubs de sentence_transformers e google.genai: os testes não carregam o modelo nem acessam a rede."""
import sys
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


def _proibido(nome):
    def _falhar(*_, **__):
        raise RuntimeError(f"{nome} não pode ser usado nos testes; substitua por um mock.")
    return _falhar


sentence_transformers = types.ModuleType("sentence_transformers")
sentence_transformers.SentenceTransformer = _proibido("SentenceTransformer")

genai = types.ModuleType("google.genai")
genai.Client = _proibido("genai.Client")
genai.types = types.ModuleType("google.genai.types")
genai.types.GenerateContentConfig = dict

google = types.ModuleType("google")
google.genai = genai

sys.modules.update({
    "sentence_transformers": sentence_transformers,
    "google": google,
    "google.genai": genai,
    "google.genai.types": genai.types,
})
