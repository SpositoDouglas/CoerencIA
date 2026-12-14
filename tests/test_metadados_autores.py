"""Metadados: autores com número de afiliação ("Nome 1 , Outro 2") não podem ir parar no título."""
import pytest

import coerencia_engine as engine

TITULO = "Sistema de Apoio ao Planejamento de Rotas em Ambientes Urbanos Utilizando Grafos"


def metadados(linha_autores):
    texto = f"# {TITULO}\n\n{linha_autores}\n\n1 Departamento de Computação Universidade X\n\n# 1 Introdução\n\nTexto."
    return engine._metadata_heuristic(texto)


@pytest.mark.parametrize("linha", [
    "Ana Paula Souza 1 , Carlos Henrique Lima 1",
    "Ana Paula Souza 1,2 , Carlos Henrique Lima 2",
    "Ana Paula Souza¹, Carlos Henrique Lima²",
    "Ana Paula Souza*, Carlos Henrique Lima",
    "Ana Paula Souza, Carlos Henrique Lima",
], ids=["numero", "dois-numeros", "sobrescrito", "asterisco", "sem-marca"])
def test_autores_com_afiliacao_sao_separados_do_titulo(linha):
    resultado = metadados(linha)
    assert resultado["titulo"] == TITULO
    assert resultado["autores"] == ["Ana Paula Souza", "Carlos Henrique Lima"]


def test_ano_nao_e_tratado_como_marca_de_afiliacao():
    assert not engine._looks_like_person_name("Palmas Tocantins 2023")
    assert metadados("Ana Paula Souza 1\n\nPalmas Tocantins 2023")["autores"] == ["Ana Paula Souza"]
