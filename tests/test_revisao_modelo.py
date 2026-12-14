"""Item a: o modelo padrão é carregado sempre na mesma revisão; o customizado não recebe revisão."""
import pytest

import coerencia_engine as engine


@pytest.fixture
def chamadas(monkeypatch):
    registro = []
    monkeypatch.setattr(engine, "SentenceTransformer", lambda *args, **kwargs: registro.append((args, kwargs)))
    engine._load_model.cache_clear()
    yield registro
    engine._load_model.cache_clear()


def test_modelo_padrao_usa_revisao_fixa(chamadas):
    engine._load_model(engine.DEFAULT_MODEL)
    assert chamadas == [((engine.DEFAULT_MODEL,), {"revision": "e8f8c211226b894fcb81acc59f3b34ba3efd5f42"})]


def test_modelo_customizado_nao_recebe_revisao(chamadas):
    engine._load_model("outro/modelo")
    assert chamadas == [(("outro/modelo",), {})]
