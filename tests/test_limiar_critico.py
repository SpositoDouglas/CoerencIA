"""Correção 3: trechos críticos são buscados exatamente nos pares de alinhamento fraco."""
import numpy as np
import pytest

import coerencia_engine as engine

MODERADA = {"Baixo": 0.44, "Médio": 0.50, "Alto": 0.56}


@pytest.fixture
def analisar(monkeypatch):
    """Analisa só o par Introdução ↔ Objetivos, com a similaridade pedida."""
    def _analisar(score, rigor):
        vetores = np.array([[score, np.sqrt(1 - score**2)]] * len(engine.SECTIONS_ORDER))
        vetores[engine.SECTIONS_ORDER.index("introducao")] = [1.0, 0.0]
        monkeypatch.setattr(engine, "_load_model", lambda _: None)
        monkeypatch.setattr(engine, "_to_embeddings", lambda *_: vetores)
        monkeypatch.setattr(engine, "_critical_excerpt", lambda *_: ("trecho a", "trecho b", 0.1))
        config = engine.AnalysisConfig("Análise detalhada", "Sentence-BERT padrão", rigor)
        resultado = engine.analyze_sections({"introducao": "texto a", "objetivos": "texto b"}, config)
        # "interpretação" é a faixa que _semantic_band deu ao score exato
        return resultado["matriz_similaridade"][0]["interpretação"], len(resultado["trechos_criticos"])
    return _analisar


@pytest.mark.parametrize("rigor, limite", MODERADA.items())
def test_logo_abaixo_da_moderada_e_fraco_e_aciona(analisar, rigor, limite):
    assert analisar(limite - 1e-6, rigor) == ("Alinhamento fraco", 1)


@pytest.mark.parametrize("rigor, limite", MODERADA.items())
def test_igual_a_moderada_e_moderado_e_nao_aciona(analisar, rigor, limite):
    assert analisar(limite, rigor) == ("Alinhamento moderado", 0)
