"""Correção 1: sem chave passada pela rota, nada é enviado ao Gemini, mesmo com chave no ambiente."""
import copy
import json
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

import coerencia_engine as engine
import main

DOCUMENTO = "Título do Trabalho de Pesquisa\n\nMaria da Silva\n\n# Introdução\n\nTexto."
INTRO = "Este trabalho tem como objetivo avaliar a coerência entre as seções de um TCC."
SEGMENTOS = [{"heading": "Introdução", "content": INTRO, "sugerido": "introducao"}]


@pytest.fixture
def gemini(monkeypatch):
    """Chave no ambiente e genai.Client substituído; devolve o mock da classe."""
    for nome in ("GOOGLE_API_KEY", "GEMINI_API_KEY"):
        monkeypatch.setenv(nome, "chave-do-ambiente")
    client = MagicMock()
    monkeypatch.setattr(engine.genai, "Client", client)
    return client


def _responder(client, dados):
    client.return_value.models.generate_content.return_value = SimpleNamespace(text=json.dumps(dados))


def test_metadados_sem_chave_usam_regras_locais(gemini):
    assert engine.extract_document_metadata(DOCUMENTO, None) == engine._metadata_heuristic(DOCUMENTO)
    gemini.assert_not_called()


def test_introducao_sem_chave_usa_regras_locais(gemini):
    assert engine.analyze_intro_elements(INTRO, None) == engine._intro_elements_heuristic(INTRO)
    gemini.assert_not_called()


def test_mapeamento_sem_chave_devolve_segmentos_intactos(gemini):
    assert engine.propose_section_mapping_with_ai(copy.deepcopy(SEGMENTOS), None) == SEGMENTOS
    gemini.assert_not_called()


def test_rota_intro_elements_sem_ia_nao_chama_gemini(gemini):
    resposta = TestClient(main.app).post(
        "/api/intro-elements", json={"intro_text": INTRO, "use_gemini": False}
    )
    assert resposta.json() == {
        "elementos": engine._intro_elements_heuristic(INTRO), "metodo": "local", "erro": None,
    }
    gemini.assert_not_called()


def test_rota_extract_segments_sem_ia_nao_chama_gemini(gemini, monkeypatch):
    import document_converter

    monkeypatch.setattr(
        document_converter, "convert_document_to_markdown",
        lambda *_: DOCUMENTO.replace("Texto.", INTRO),
    )
    resposta = TestClient(main.app).post(
        "/api/extract-segments",
        files={"file": ("tcc.pdf", b"x")}, data={"propose_mapping": "false"},
    )
    assert resposta.status_code == 200
    assert resposta.json()["intro_elementos"]
    gemini.assert_not_called()


def test_metadados_com_chave_usam_ia(gemini):
    _responder(gemini, {"titulo": "Título da IA", "autores": ["Maria da Silva"]})
    assert engine.extract_document_metadata(DOCUMENTO, "chave")["titulo"] == "Título da IA"
    gemini.assert_called_once_with(api_key="chave")


def test_introducao_com_chave_usa_ia(gemini):
    _responder(gemini, {"elementos": [{"tipo": "problema", "trecho": "Trecho da IA", "confianca": "alta"}]})
    assert [e["trecho"] for e in engine.analyze_intro_elements(INTRO, "chave-explicita")] == ["Trecho da IA"]
    gemini.assert_called_once_with(api_key="chave-explicita")


def test_mapeamento_com_chave_usa_ia(gemini):
    _responder(gemini, {"mapeamento": {"0": "conclusao"}})
    assert engine.propose_section_mapping_with_ai(copy.deepcopy(SEGMENTOS), "chave")[0]["sugerido"] == "conclusao"
    gemini.assert_called_once_with(api_key="chave")
