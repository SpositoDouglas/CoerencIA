"""Opção A: a seção inteira entra no vetor, dividida em blocos que cabem no limite do modelo."""
from types import SimpleNamespace

import numpy as np

import coerencia_engine as engine


class TokenizadorPalavras:
    """Um token por palavra: suficiente para testar a divisão em blocos."""

    def tokenize(self, texto):
        return texto.split()


def modelo_falso(max_seq_length=12):
    return SimpleNamespace(tokenizer=TokenizadorPalavras(), max_seq_length=max_seq_length)


def frase(n, palavra="p"):
    return " ".join([palavra] * (n - 1) + [palavra + "."])


def test_blocos_respeitam_o_limite_e_nao_perdem_texto():
    texto = " ".join(frase(4) for _ in range(7))  # 28 tokens
    blocos = engine._split_into_blocks(texto, TokenizadorPalavras(), 10)
    assert all(n <= 10 for _, n in blocos)
    assert sum(n for _, n in blocos) == 28
    assert " ".join(b for b, _ in blocos) == texto


def test_frase_maior_que_o_limite_e_dividida_por_palavras():
    blocos = engine._split_into_blocks(frase(25), TokenizadorPalavras(), 10)
    assert [n for _, n in blocos] == [10, 10, 5]


def test_vetor_da_secao_usa_todos_os_blocos(monkeypatch):
    # Cada bloco recebe um vetor que depende da palavra que contém.
    def vetores(_, textos):
        return np.array([[1.0, 0.0] if "a" in t.split()[0] else [0.0, 1.0] for t in textos])

    monkeypatch.setattr(engine, "_to_embeddings", vetores)
    inicio = " ".join(frase(5, "a") for _ in range(2))   # 10 tokens: cabem no primeiro bloco
    fim = " ".join(frase(5, "b") for _ in range(2))      # 10 tokens: só entram com blocos
    embeddings, cobertura = engine._section_embeddings(modelo_falso(12), [inicio + " " + fim])

    # Antes da mudança o vetor seria [1, 0]; com os blocos, as duas metades pesam igual.
    np.testing.assert_allclose(embeddings[0], np.array([1.0, 1.0]) / np.sqrt(2))
    assert cobertura[0] == {"tokens": 20, "blocos": 2, "proporcao_sem_blocos": 0.5}


def test_analise_informa_cobertura_por_secao(monkeypatch):
    monkeypatch.setattr(engine, "_load_model", lambda _: modelo_falso(12))
    monkeypatch.setattr(engine, "_to_embeddings", lambda _, textos: np.ones((len(textos), 2)))
    config = engine.AnalysisConfig("Análise detalhada", "Sentence-BERT padrão", "Médio")
    secoes = {k: "" for k in engine.SECTIONS_ORDER}
    secoes["introducao"] = frase(30)
    secoes["objetivos"] = frase(5)
    resultado = engine.analyze_sections(secoes, config)

    assert set(resultado["cobertura_secoes"]) == {"introducao", "objetivos"}
    assert resultado["cobertura_secoes"]["introducao"]["blocos"] == 3
    assert resultado["cobertura_secoes"]["objetivos"]["proporcao_sem_blocos"] == 1.0
